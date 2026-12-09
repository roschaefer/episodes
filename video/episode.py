"""Renders an episode's en.md as a video, block by block.

A block starts at each heading, diagram, or code block, and its narration is
the prose up to the next one. A paragraph ending in a colon introduces the
next block, so it plays over that one. A code block right after a diagram,
with nothing said between them, shares its slide, beside it. A heading with nothing said over it
heads the diagram or code block after it instead. The prose before the first
block plays over a title card. Every block has something said over it. Each language's <lang>.md makes its own video. See ../README.md.

    EPISODE=<id> [EPISODE_LANG=en|de] [VOICE=piper|silence|recorder] manim video/episode.py Episode
"""

import hashlib
import html
import json
import os
import re
import subprocess
import urllib.parse
import sys
from functools import cache
from dataclasses import dataclass, field, replace
from pathlib import Path

from manim import BLACK, DOWN, LEFT, RIGHT, UP, WHITE, Code, FadeIn, FadeOut, Group, ImageMobject, Line, MarkupText, Mobject, Rectangle, RoundedRectangle, SVGMobject, Text, VGroup, config
from manim_voiceover import VoiceoverScene
import manim_voiceover.services.base as voiceover_base
from manim_voiceover.services.base import SpeechService
import qrcode
import qrcode.image.svg
from pydub import AudioSegment

from examples import Example, find_example
import post
from post import ADDRESS, COMMENT_PROMPT, DOCS_SITE, EPISODES, EpisodeError, docs_chapter

WORDS_PER_MINUTE = 150
# Seconds of quiet after a paragraph, and after the last one a block shows.
PARAGRAPH_PAUSE = 0.6
BLOCK_PAUSE = 1.2
# Seconds each block is on screen at least, so a viewer can take it in,
# even one with nothing to say over it.
MIN_BLOCK_SECONDS = 3
PIPER_VOICE = {"en": "en_US-lessac-medium", "de": "de_DE-thorsten-medium"}
# One font size for every code block, whatever its length; the room a block
# may take of the 14.2 by 8 frame before it has to shrink.
CODE_FONT_SIZE = 22
# Pango's default leaves code lines cramped; this is the gap Manim adds.
CODE_LINE_SPACING = 0.8
# The room inside one padding at all four edges of the 14.2 by 8 frame.
PADDING = 0.6
FRAME_WIDTH = 13
FRAME_HEIGHT = 8 - 2 * PADDING
# Slides with a heading share one layout: the heading is one line at the
# top of the room, the content hangs below it, so both stay put from slide
# to slide, whatever their size; code and diagrams without a heading hang
# from the same line. A heading too wide for one line fails the build.
HEADING_HEIGHT = 0.49
HEADING_BOTTOM = FRAME_HEIGHT / 2 - HEADING_HEIGHT
CONTENT_TOP = HEADING_BOTTOM - 0.6
# Code boxes and diagrams start at the content area's left edge.
# Headings align with code and terminal text, CODE_INSET further in.
CONTENT_LEFT = -FRAME_WIDTH / 2
CODE_INSET = 0.3
TEXT_LEFT = CONTENT_LEFT + CODE_INSET


def content_area(beside: bool = False, share: float | None = None) -> tuple[float, float, float, float]:
    """Where code and diagrams hang below a heading, as fractions of the
    frame: left, top, width and height. Terminal recordings fill it, or,
    beside a diagram, its right half."""
    width, height = config.frame_width, config.frame_height
    left, shown = CONTENT_LEFT, FRAME_WIDTH
    if beside:
        shown = (FRAME_WIDTH - BESIDE_GAP) * (1 - (share or DIAGRAM_SHARE))
        left += FRAME_WIDTH - shown
    return ((left + width / 2) / width, (height / 2 - CONTENT_TOP) / height,
            shown / width, (CONTENT_TOP + FRAME_HEIGHT / 2) / height)

config.background_color = WHITE


@dataclass
class Block:
    kind: str  # "title", "heading", "image", "code", "table", "commands", "docs" or "question"
    content: str
    narration: list[str] = field(default_factory=list)
    # The heading shown above a diagram or code block, see with_headings.
    heading: str | None = None
    # A page to read on, shown small by its QR code: on the title slide,
    # the docs chapter the episode goes with.
    address: str | None = None
    author: str | None = None
    # A talk's subtitle, on its title slide under the title.
    subtitle: str | None = None
    video: Path | None = None
    # Where the docs run it, for a console block.
    example: Example | None = None
    # The code fence's language, e.g. "js".
    language: str | None = field(default=None, compare=False)
    # A diagram centred on its slide instead of hanging from the left, as
    # Markdown centres it in <div align="center">.
    centered: bool = False
    # A diagram or code block shown to the right of this one.
    beside: "Block | None" = None
    # Beside a recording, the diagram's part of the width, if not DIAGRAM_SHARE.
    share: float | None = field(default=None, compare=False)
    # The heading of the section a code block is in, which names what it's about.
    section: str | None = field(default=None, compare=False)


def spoken(markdown: str) -> str:
    """The prose as I'd read it out: no Markdown syntax."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", markdown)
    text = re.sub(r"[`*_]", "", text)
    text = re.sub(r"^\s*[-+] ", "", text, flags=re.MULTILINE)
    return " ".join(text.split())


# Room between a diagram and the code block beside it.
BESIDE_GAP = 0.5
# The part of the frame's width, without the gap, a diagram gets beside a
# recording: half, or, beside one whose lines, wrapped in half the width,
# need more rows than the terminal has, TALL_OUTPUT_SHARE.
DIAGRAM_SHARE = 0.5
TALL_OUTPUT_SHARE = 0.4
# Code in a programming language, not a terminal session, is highlighted
# as such and named above its box, so the viewer knows what they read.
LANGUAGE_NAMES = {"js": "JavaScript"}


def parse(path: Path) -> list[Block]:
    lang = path.stem
    _, frontmatter, body = path.read_text().split("---\n", 2)
    title = re.search(r'^title: *"?(.*?)"?$', frontmatter, re.MULTILINE).group(1)
    blocks = [Block("title", title)]
    docs = re.search(r"^docs: *(\S+)$", frontmatter, re.MULTILINE)
    question = re.search(r'^question: *"?(.*?)"?$', frontmatter, re.MULTILINE)
    paragraph: list[str] = []

    lead_in: list[str] = []
    said = [True]

    def end_paragraph() -> None:
        if paragraph:
            said[0] = True
            blocks[-1].narration.extend(lead_in)
            lead_in.clear()
            text = spoken("\n".join(paragraph))
            (lead_in if text.endswith(":") else blocks[-1].narration).append(text)
            paragraph.clear()

    def start(block: Block) -> None:
        end_paragraph()
        previous = blocks[-1]
        if not said[0] and block.kind == "code" and previous.kind == "image" and previous.beside is None:
            previous.beside = block
            return
        said[0] = False
        block.narration.extend(lead_in)
        lead_in.clear()
        blocks.append(block)

    centered = False
    lines = iter(body.splitlines())
    for line in lines:
        if line.startswith("```"):
            code = []
            for code_line in lines:
                if code_line.startswith("```"):
                    break
                code.append(code_line)
            language = line[3:].split()[0] if line[3:].strip() else None
            content = "\n".join(code)
            example = find_example(content) if line == "```console" else None
            start(Block("code", content, example=example, language=language))
        elif line.startswith("|"):
            rows, after = [line], ""
            for row in lines:
                if not row.startswith("|"):
                    after = row
                    break
                rows.append(row)
            start(Block("table", "\n".join(rows)))
            if after.strip():
                paragraph.append(after)
        elif line.strip() in ('<div align="center">', "</div>"):
            centered = line.strip() != "</div>"
        elif image := re.fullmatch(r"!\[[^\]]*\]\(([^)]+)\)", line.strip()):
            start(Block("image", str((path.parent / image.group(1)).resolve()), centered=centered))
        elif heading := re.fullmatch(r"#+ +(.*)", line):
            start(Block("heading", heading.group(1)))
        elif line.strip():
            paragraph.append(line)
        else:
            end_paragraph()
    end_paragraph()
    blocks[-1].narration.extend(lead_in)
    if docs:
        # The page as I'd type it: no scheme.
        blocks[0].address = f"{DOCS_SITE}/{docs_chapter(path, docs.group(1)).page}".rstrip("/")
    if question:
        prompt = COMMENT_PROMPT[lang]
        blocks.append(Block("question", f"{question.group(1)}\n{prompt}", [f"{question.group(1)} {prompt}"]))
    section = None
    for block in blocks:
        if block.kind == "heading":
            section = spoken(block.content)
        for code in (block, block.beside):
            if code and code.kind == "code":
                code.section = section
    return with_headings(blocks)


def with_headings(blocks: list[Block]) -> list[Block]:
    """A heading followed by a diagram or code block heads that block, and
    what I say over the heading comes first: no slide is just a heading."""
    headed: list[Block] = []
    for block in blocks:
        previous = headed[-1] if headed else None
        if previous and previous.kind == "heading" and block.kind in ("code", "table", "image"):
            headed.pop()
            block.heading = previous.content
            block.narration[:0] = previous.narration
        headed.append(block)
    return headed


def silent(blocks: list[Block]) -> list[Block]:
    """The blocks nothing is said over, which the text has to fix."""
    return [block for block in blocks if not block.narration]


def find_episode(name: str, episodes: Path = EPISODES) -> Path:
    """The episode folder, by its full name (01-git-submodules), id, or number."""
    folders = sorted(path.parent for path in episodes.glob("[0-9]*-*/en.md"))
    for folder in folders:
        number, id = folder.name.split("-", 1)
        if name in (folder.name, id) or name.lstrip("0") == number.lstrip("0"):
            return folder
    raise SystemExit(f"No episode {name!r}. Episodes: {', '.join(folder.name for folder in folders)}")


def append_new_take(json_file, entry) -> None:
    """manim-voiceover lists a voiceover in cache.json on every render, even one it found there."""
    cache = Path(json_file)
    if cache.exists() and any(take["input_data"] == entry["input_data"] for take in json.loads(cache.read_text())):
        return
    append_voiceover_cache_entry(json_file, entry)


append_voiceover_cache_entry = voiceover_base.append_voiceover_cache_entry
voiceover_base.append_voiceover_cache_entry = append_new_take


class GeneratedVoice(SpeechService):
    """A voice made from the text, to preview before recording."""

    service = ""

    def generate_from_text(self, text, cache_dir=None, path=None, **kwargs):
        cache_dir = Path(cache_dir or self.cache_dir)
        input_data = {"input_text": text, "service": self.service}
        cached = self.get_cached_result(input_data, cache_dir)
        if cached is not None:
            return cached
        audio_path = self.get_audio_basename(input_data) + ".wav"
        self.synthesize(text, cache_dir / audio_path)
        return {"input_text": text, "input_data": input_data, "original_audio": audio_path}


class Silence(GeneratedVoice):
    """Silence as long as reading the text would take."""

    service = "silence"

    def synthesize(self, text: str, out: Path) -> None:
        seconds = max(1.5, len(text.split()) / WORDS_PER_MINUTE * 60)
        AudioSegment.silent(duration=int(seconds * 1000)).export(out, format="wav")


class Piper(GeneratedVoice):
    """A computer voice, offline, so drafts stay on this machine."""

    service = "piper"

    def __init__(self, lang: str, **kwargs):
        self.model = Path(os.environ["PIPER_VOICES"]) / f"{PIPER_VOICE[lang]}.onnx"
        super().__init__(**kwargs)

    def synthesize(self, text: str, out: Path) -> None:
        subprocess.run(
            [os.environ["PIPER"], "--model", self.model, "--output-file", out],
            input=text,
            text=True,
            check=True,
            capture_output=True,
        )


def default_stroke_width(svg: str) -> str:
    """Gives each stroked shape without a stroke-width SVG's default, 1.

    draw.io leaves the attribute out of 1px lines, and Manim would draw
    them 0 wide, so the boxes of a folder layout would vanish.
    """
    return re.sub(
        r'<(rect|path|ellipse|circle|line|polyline|polygon)\b(?![^>]*\bstroke-width=)(?=[^>]*\bstroke="(?!none)[^"]*")',
        r'<\1 stroke-width="1"',
        svg,
    )


# The size of a pixel of a splice tree drawing, the same on every slide,
# so a tree's rows and commits keep their size from slide to slide, with
# or without a legend: the widest tree in a talk, 503 pixels, fills the
# room beside a recording, half the width.
TREE_PIXEL = 0.0124
# The size of a pixel of any other draw.io drawing, at most: a drawing
# shrinks to fit its room, but never grows past it, so a small one's
# commits aren't drawn twice as large as a big one's. The drawings of the
# sync model, beside a recording, show their commits at this size.
DRAWING_PIXEL = 0.0135


def drawio_content(path: Path) -> str | None:
    """The draw.io drawing an exported SVG carries, if it's one."""
    content = re.search(r'\bcontent="([^"]*)"', path.read_text())
    return html.unescape(content.group(1)) if content else None


def is_tree(path: Path) -> bool:
    """Whether the draw.io drawing is a splice tree: its root text is
    styled tree=1, as git-splice's check-drawing tells them apart."""
    return "tree=1" in (drawio_content(path) or "")


def fitted(diagram: Mobject, width: float, height: float) -> Mobject:
    """The diagram as large as fits width and height; a draw.io drawing
    only smaller, never larger, than its own size."""
    scale = min(width / diagram.width, height / diagram.height)
    return diagram.scale(min(scale, 1) if getattr(diagram, "at_most", False) else scale)


def plain_svg(path: Path) -> Path:
    """The SVG as Manim can draw it.

    draw.io colors shapes with CSS light-dark() and var(), which Manim
    can't parse, over plain fill and stroke attributes for light mode, so
    the CSS goes, and so does the background, which Manim sizes as if
    100% were 100 units. Manim doesn't draw <text>, so Inkscape turns it
    into paths, nor dashed strokes, so Inkscape turns those into their
    dashes, filled.
    """
    svg = path.read_text()
    svg = re.sub(r"<style[^>]*>.*?</style>", "", svg, flags=re.DOTALL)
    svg = re.sub(r' style="[^"]*"', "", svg)
    svg = re.sub(r'<rect [^>]*width="100%"[^>]*/>', "", svg)
    svg = default_stroke_width(svg)
    dashed: list[str] = []

    def name_dashed(element: re.Match) -> str:
        dashed.append(f"dashed-{len(dashed) + 1}")
        return f'<{element.group(1)} id="{dashed[-1]}"{element.group(2)}'

    svg = re.sub(r'<(\w+)((?![^>]*\bid=)[^>]*\bstroke-dasharray=)', name_dashed, svg)
    out_dir = EPISODES / "media" / "svg"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{path.stem}-{hashlib.sha256(svg.encode()).hexdigest()[:8]}.svg"
    if not out.exists():
        stripped = out.with_suffix(".in.svg")
        stripped.write_text(svg)
        subprocess.run(
            ["inkscape", *([f"--actions=select-by-id:{','.join(dashed)};object-stroke-to-path"] if dashed else []),
             "--export-text-to-path", "--export-plain-svg", f"--export-filename={out}", stripped],
            check=True,
            capture_output=True,
        )
        stripped.unlink()
    return out


ADDRESS_LINE = re.compile(rf"^{ADDRESS}$\n?", re.MULTILINE)


def shown_address(block: Block) -> str | None:
    """The address a block shows viewers, as written: its own, the docs card's, or a code block's # line."""
    if block.address:
        return block.address
    if block.kind == "docs":
        return block.content.split("\n")[-1]
    if block.kind == "code" and (line := ADDRESS_LINE.search(block.content)):
        return line.group(1)
    return None


def shown_link(block: Block) -> str | None:
    """The link to a block's address, for its QR code."""
    address = shown_address(block)
    if address is None:
        return None
    return address if "://" in address else f"https://{address}"


def page_title(site: str, path: str) -> str | None:
    """The title of the page at site/path, where the address alone says
    it: a page of the git-splice docs, or a Wikipedia article."""
    if site == DOCS_SITE:
        page = post.GIT_SPLICE
        for name in path.split("/"):
            folder = page
            page = next((child for child in sorted(folder.iterdir()) if re.fullmatch(rf"(\d+-)?{re.escape(name)}(\.md)?", child.name)), None)
            if page is None:
                raise EpisodeError(f"No docs page at {site}/{path}: nothing in {folder.relative_to(post.GIT_SPLICE)} for {name}")
        if page.is_dir():
            page = page / "README.md"
        return re.search(r"^# +(.+)$", page.read_text(), re.MULTILINE).group(1)
    if site.endswith(".wikipedia.org") and path.startswith("wiki/"):
        return urllib.parse.unquote(path.removeprefix("wiki/")).replace("_", " ")
    return None


def shown_page(block: Block) -> list[str]:
    """What a block's QR code leads to, for viewers to find it without
    typing a long address: the site and the page's title, or, without a
    title, the address."""
    address = shown_address(block)
    site, _, path = address.partition("/")
    given = block.kind == "code" and (line := ADDRESS_LINE.search(block.content)) and line.group(2)
    title = given or (page_title(site, path) if path else None)
    return [site, title] if title else [address]


def caption(block: Block, width: float, font_size: int) -> VGroup:
    """The page a QR code leads to, in lines at most width wide, if their
    words allow."""
    lines = []
    for text in shown_page(block):
        lines.append("")
        for word in re.split(r"(?<=[ /])", text):
            if lines[-1] and Text(lines[-1] + word, font_size=font_size).width > width:
                lines.append("")
            lines[-1] += word
    return VGroup(*(Text(line.strip(), color="#5d7189", font_size=font_size) for line in lines)).arrange(DOWN, buff=0.12, aligned_edge=RIGHT)


def shown_code(block: Block) -> str:
    """A code block's code: its # address line is no code, the video shows it beside the QR code."""
    return ADDRESS_LINE.sub("", block.content, count=1)


def wrap(text: str, columns: int) -> list[tuple[int, int]]:
    """Where a line too wide breaks: after the last space that fits, or
    where it's full, for a word wider than a line."""
    pieces, start = [], 0
    while len(text) - start > columns:
        space = text.rfind(" ", start + 1, start + columns + 1)
        end = space + 1 if space > start else start + columns
        pieces.append((start, end))
        start = end
    return pieces + [(start, len(text))]


DRAWN_TEXT = "#081421"
MARKS = {"✓": "#1a7f37", "✗": "#cf222e"}


# The colours of the talk's terminal recordings, as terminal.fish sets them
# for fish, so drawn code and recorded code look alike.
TERMINAL = {name: f"#{value.lower()}" for name, value in re.findall(
    r"^set -g fish_color_(\w+) ([0-9a-fA-F]{6})$",
    (EPISODES / "talks" / "recordings" / "terminal.fish").read_text(), re.MULTILINE)}
COMMENT = "#5d7189"

# A shell command's words, roughly as fish tells them apart: quoted strings,
# what starts a new command (&&, ||, |, ;, a command substitution), and words.
SHELL_TOKENS = re.compile(r"""(?P<quote>"(?:[^"\\]|\\.)*"?|'[^']*'?)|(?P<start>&&|\|\||\$\(|[|;(])|(?P<word>(?:[^\s"'|;&()$]|\$(?!\())+|[&)])|(?P<space>\s+)""")


def shell_colours(command: str, expect: bool) -> tuple[list[str], bool]:
    """Each character's colour in a command line, and whether a command
    name comes next, as on the next line after &&."""
    colours = []
    for match in SHELL_TOKENS.finditer(command):
        kind, token = match.lastgroup, match.group()
        if kind == "quote":
            colour, expect = TERMINAL["quote"], False
        elif kind == "start":
            colour, expect = TERMINAL["normal"], True
        elif kind == "word" and expect and token not in "&)" and not re.match(r"\w+=", token):
            colour, expect = TERMINAL["command"], False
        elif kind == "word" and token.startswith("-"):
            colour = TERMINAL["option"]
        else:
            colour = TERMINAL["param"] if kind == "word" else TERMINAL["normal"]
        colours += [colour] * len(token)
    return colours, expect


def session_colours(text: str) -> list[list[str]]:
    """A terminal session's colours: its commands after "$ ", with the
    "> " or backslash lines that continue them, as fish colours them;
    the prompts and what the commands print stay plain."""
    lines, in_command, expect, continued = [], False, False, False
    for line in text.split("\n"):
        if line.startswith("$ "):
            prompt, rest, expect = line[:2], line[2:], True
        elif in_command and line.startswith("> "):
            prompt, rest = line[:2], line[2:]
        elif in_command and continued:
            prompt, rest = "", line
        else:
            lines.append([TERMINAL["normal"]] * len(line))
            in_command = False
            continue
        colours, expect = shell_colours(rest, expect)
        lines.append([TERMINAL["normal"]] * len(prompt) + colours)
        in_command, continued = True, line.rstrip().endswith("\\")
    return lines


def ini_colours(text: str) -> list[list[str]]:
    """A config file's colours, Git's or an INI file's: section names as
    commands, keys as options, quoted strings as strings, comments muted."""
    lines = []
    for line in text.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith(("#", ";")):
            lines.append([COMMENT] * len(line))
            continue
        colours, quoted = [], False
        key_end = line.index("=") if "=" in line and not stripped.startswith("[") else -1
        for index, char in enumerate(line):
            if char == '"':
                quoted = not quoted
                colours.append(TERMINAL["quote"])
            elif quoted:
                colours.append(TERMINAL["quote"])
            elif stripped.startswith("["):
                colours.append(TERMINAL["normal"] if char in "[] " else TERMINAL["command"])
            else:
                colours.append(TERMINAL["option"] if index < key_end and not char.isspace() else TERMINAL["normal"])
        lines.append(colours)
    return lines


def language_colours(text: str, language: str) -> list[list[str]]:
    """Code in a programming language, as Pygments reads it, in the
    terminal's colours: keywords and functions as commands, strings as
    strings, comments muted."""
    from pygments import lex
    from pygments.lexers import get_lexer_by_name
    from pygments.token import Comment, Keyword, Name, String

    flat = []
    for token, value in lex(text, get_lexer_by_name(language)):
        colour = (COMMENT if token in Comment
                  else TERMINAL["command"] if token in Keyword or token in Name.Builtin or token in Name.Function
                  else TERMINAL["quote"] if token in String
                  else TERMINAL["normal"])
        flat += [colour] * len(value)
    lines, start = [], 0
    for line in text.split("\n"):
        lines.append(flat[start:start + len(line)])
        start += len(line) + 1
    return lines


def text_colours(text: str) -> list[list[str]]:
    """A drawn block, a table or a folder layout rather than code: the
    deck's dark text, its ticks green and its crosses red."""
    return [[MARKS.get(char, DRAWN_TEXT) for char in line] for line in text.split("\n")]


def painted(shown: Code, source: str, colours: list[list[str]]) -> Code:
    """The code's glyphs in the colours of its source's characters, wrapped
    as wrapped_code wraps it. Manim gives each glyph but whitespace a
    mobject of its own."""
    shown_lines = []
    for line, line_colours in zip(source.split("\n"), colours):
        for start, end in wrap(line, code_columns()):
            piece = line[start:end].rstrip()
            shown_lines.append([colour for char, colour in zip(piece, line_colours[start:]) if not char.isspace()])
    for glyphs, line_colours in zip(shown.code_lines, shown_lines):
        if len(glyphs) == len(line_colours):
            for glyph, colour in zip(glyphs, line_colours):
                glyph.set_color(colour)
    return shown


def code(text: str, language: str = "console", weight: str = "NORMAL") -> Code:
    return Code(
        code_string=text,
        language=language,
        formatter_style="default",
        background="rectangle",
        background_config={"fill_color": "#F3F5F8", "fill_opacity": 1, "stroke_color": "#C9D1DB", "stroke_width": 1.5, "buff": CODE_INSET},
        add_line_numbers=False,
        paragraph_config={"font_size": CODE_FONT_SIZE, "line_spacing": CODE_LINE_SPACING, "weight": weight},
    )


def command_lines(code: str) -> list[list[int]]:
    """The lines of each command in a console block: its "$ " line, and
    the "> " lines or backslash continuations right after it."""
    lines = code.split("\n")
    groups: list[list[int]] = []
    for number, line in enumerate(lines):
        if line.startswith("$ "):
            groups.append([number])
        elif groups and groups[-1][-1] == number - 1 and (line.startswith("> ") or lines[number - 1].endswith("\\")):
            groups[-1].append(number)
    return groups


def command_names(command: str) -> set[str]:
    """What a heading may call a command by: git's and git-splice's
    subcommands, another program's name, and the options it's given."""
    names = set()
    for part in re.split(r"\$\(|\)|`|&&|\|\||[|;]", command):
        words = part.split()
        if not words:
            continue
        count = 3 if words[:2] == ["git", "splice"] and len(words) > 2 else 2 if words[0] == "git" and len(words) > 1 else 1
        names.add(" ".join(words[:count]))
        names.update(word.split("=")[0] for word in words if word.startswith("--"))
    return names


def key_commands(commands: list[str], section: str | None, said: list[str] = ()) -> list[int]:
    """The commands a slide is about, to show in bold: those its section's
    heading names; or else those I name over the slide; or else the last,
    whose output the slide ends on."""
    def naming(text: str) -> list[int]:
        return [number for number, command in enumerate(commands)
                if any(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text, re.IGNORECASE) for name in command_names(command))]

    return naming(section or "") or naming(" ".join(said)) or ([len(commands) - 1] if commands else [])


def key_lines(code: str, section: str | None, said: list[str] = ()) -> set[int]:
    """The lines of a console block's commands that a slide is about."""
    groups = command_lines(code)
    texts = [" ".join(code.split("\n")[number][2:] for number in group) for group in groups]
    return {number for index in key_commands(texts, section, said) for number in groups[index]}


@cache
def code_columns() -> int:
    """How many characters of code fit the frame's width, at the one size code has."""
    probe = 100
    character = (code("x" * probe).width - 2 * CODE_INSET) / probe
    return int((FRAME_WIDTH - 2 * CODE_INSET) / character)


def wrapped_code(text: str) -> tuple[str, list[str], list[int]]:
    """Code at its one size: a line too wide for the frame wraps between
    words; the lines that wrapped; and the line each shown line comes from."""
    lines, wrapped, origin = [], [], []
    for number, line in enumerate(text.split("\n")):
        pieces = wrap(line, code_columns())
        if len(pieces) > 1:
            wrapped.append(line)
        lines += [line[start:end].rstrip() for start, end in pieces]
        origin += [number] * len(pieces)
    return "\n".join(lines), wrapped, origin


def written(code: str) -> list[str]:
    """The lines of a code block I wrote and can shorten: in a console
    session, the commands, not what Git prints, which is shown verbatim."""
    lines = code.splitlines()
    if not any(line.startswith("$ ") for line in lines):
        return lines
    mine, continued = [], False
    for line in lines:
        if line.startswith("$ ") or continued:
            mine.append(line)
        continued = (line.startswith("$ ") or continued) and line.endswith("\\")
    return mine


# A QR code to scan from the audience, the same size on every slide but
# the closing card's, in the frame's bottom right corner.
QR_SIZE = 2.0
CORNER_BUFF = PADDING
CAPTION_FONT_SIZE = 20


def qr_code(link: str) -> Mobject:
    """The link as a QR code, so a viewer can open what they see."""
    out = EPISODES / "media" / "qr" / f"{hashlib.sha256(link.encode()).hexdigest()[:8]}.svg"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(qrcode.make(link, image_factory=qrcode.image.svg.SvgPathImage, border=1).to_string())
    return SVGMobject(out).set_fill(BLACK, 1).set_stroke(width=0).scale_to_fit_height(2.5)


def linked(block: Block) -> Block | None:
    """The block whose address a slide's QR code leads to: its own, or,
    beside a diagram, the code's, unless a recording of it plays there."""
    if shown_link(block):
        return block
    if block.beside and not block.video and shown_link(block.beside):
        return block.beside
    return None


def qr_corner(block: Block, width: float) -> Mobject:
    """The QR code in the frame's bottom right corner, the page it leads
    to below it in lines at most width wide, flush right with it."""
    qr = qr_code(shown_link(block)).scale_to_fit_height(QR_SIZE)
    corner = VGroup(qr, caption(block, max(width, qr.width), CAPTION_FONT_SIZE)).arrange(DOWN, buff=0.2, aligned_edge=RIGHT)
    return corner.to_corner(DOWN + RIGHT, buff=CORNER_BUFF)


def with_link(block: Block, mobject: Mobject) -> Mobject:
    """The docs card with its QR code beside it; any other block with its
    QR code in the bottom right corner, out of its way."""
    source = linked(block)
    if source is None:
        return mobject
    if block.kind == "docs":
        card = VGroup(mobject, qr_code(shown_link(block))).arrange(RIGHT, buff=0.6)
        return card.scale_to_fit_width(FRAME_WIDTH) if card.width > FRAME_WIDTH else card
    content = mobject[1] if block.heading else mobject
    # Beside a diagram, the caption has the room right of it; else the
    # frame's right half.
    width = config.frame_width / 2 - CORNER_BUFF - (content.get_right()[0] + BESIDE_GAP if block.beside else 0)
    corner = qr_corner(source, width)
    top, bottom = config.frame_height / 2 - 0.3, corner.get_top()[1] + 0.3
    hangs = block.kind in ("code", "table", "image", "commands")
    if hangs:
        # Content that hangs from the left keeps its size unless it
        # reaches into the corner.
        top = CONTENT_TOP
        if content.get_bottom()[1] >= bottom or content.get_right()[0] <= corner.get_left()[0] - 0.3:
            return Group(mobject, corner)
    if content.height > top - bottom:
        content.scale_to_fit_height(top - bottom)
    if hangs:
        content.align_to([CONTENT_LEFT, 0, 0], LEFT).set_y(top - content.height / 2)
        if block.centered:
            content.set_x(0)
    else:
        content.move_to([0, (top + bottom) / 2, 0])
    return Group(mobject, corner)


def drawing(block: Block) -> Mobject:
    if block.kind == "title":
        title = Text(block.content, color="#081421", font_size=56)
        lines = [title]
        if block.subtitle:
            lines.append(Text(block.subtitle, color="#081421", font_size=32))
        if block.author:
            lines.append(Text(block.author, color="#5d7189", font_size=28))
        return VGroup(*lines).arrange(DOWN, buff=0.6) if len(lines) > 1 else title
    if block.kind == "heading":
        parts = re.split(r"`([^`]+)`", block.content)
        text, fonts = "", {}
        for number, part in enumerate(parts):
            if number % 2:
                fonts[f"[{len(text)}:{len(text) + len(part)}]"] = "Monospace"
            text += part
        return Text(text, t2f=fonts, color="#0a6b9c", font_size=44)
    if block.kind == "docs":
        label, chapter_title, url = block.content.split("\n")
        return VGroup(
            Text(label, color="#5d7189", font_size=32),
            Text(chapter_title, color="#081421", font_size=48),
            Text(url, color="#0a6b9c", font_size=24),
        ).arrange(DOWN, buff=0.4)
    if block.kind == "question":
        question, prompt = block.content.split("\n")
        # One sentence per line, so a question of two sentences stays readable.
        sentences = re.split(r"(?<=[?.!]) +", question)
        return VGroup(
            VGroup(*(Text(sentence, color="#081421", font_size=44) for sentence in sentences)).arrange(DOWN, buff=0.2),
            Text(prompt, color="#5d7189", font_size=32),
        ).arrange(DOWN, buff=0.6)
    if block.kind == "image" and Path(block.content).suffix != ".svg":
        return ImageMobject(block.content)
    if block.kind == "image":
        path = Path(block.content)
        diagram = SVGMobject(plain_svg(path))
        if drawio_content(path) is not None:
            width = float(re.search(r'viewBox="\S+ \S+ (\S+)', path.read_text()).group(1))
            diagram.scale(width * (TREE_PIXEL if is_tree(path) else DRAWING_PIXEL) / diagram.width)
            diagram.at_most = True
        return diagram
    if block.kind == "commands":
        return commands(block.content)
    if block.kind == "table":
        return table(block.content)
    named = LANGUAGE_NAMES.get(block.language)
    source = shown_code(block)
    text, _, origin = wrapped_code(source)
    session = any(line.startswith("$ ") for line in text.split("\n"))
    colours = (ini_colours(source) if block.language == "ini"
               else language_colours(source, block.language) if named
               else session_colours(source) if session
               else text_colours(source))
    shown = code(text, "text")
    if not named:
        key = key_lines(source, block.section, block.narration)
        bold_lines = [number for number, line in enumerate(origin) if line in key]
        if bold_lines:
            # The same code in bold: its lines take the place of the key command's.
            bold = code(text, "text", "BOLD")
            for number in bold_lines:
                regular, heavy = shown.code_lines[number], bold.code_lines[number]
                if len(regular) and len(heavy) == len(regular):
                    heavy.shift(regular[0].get_left() - heavy[0].get_left())
                    shown.code_lines.submobjects[number] = heavy
    shown = painted(shown, source, colours)
    if not named:
        return shown
    label = Text(named, color="#5d7189", font_size=18)
    return VGroup(label, shown).arrange(DOWN, buff=0.12, aligned_edge=RIGHT)


# A command list's names, in columns of up to COMMAND_ROWS, as large as code.
COMMAND_FONT_SIZE = CODE_FONT_SIZE
COMMAND_ROWS = 4
# The command list's two kinds of command: a box each, in matching styles.
LIKE_GIT = {"fill": "#F3F5F8", "stroke": "#C9D1DB", "text": "#081421"}
OWN = {"fill": "#dcecf6", "stroke": "#0a6b9c", "text": "#0a6b9c"}


def table_rows(content: str) -> list[list[str]]:
    """A Markdown table's cells, row by row, without its separator line."""
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in content.split("\n")]
    return [row for row in rows if not is_separator(row)]


def is_separator(row: list[str]) -> bool:
    return all(re.fullmatch(r":?-+:?", cell) for cell in row)


def table_alignments(content: str) -> list[str]:
    """Each column's alignment, as the separator line gives it: "center"
    for :---:, "left" otherwise."""
    for line in content.split("\n"):
        row = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if is_separator(row):
            return ["center" if cell.startswith(":") and cell.endswith(":") else "left" for cell in row]
    return ["left"] * len(table_rows(content)[0])


def cell_markup(text: str) -> str:
    """A table cell as Pango markup: inline code in a monospace font, the
    rest of its Markdown left out, as in spoken prose."""
    parts = re.split(r"`([^`]+)`", text)
    shown = []
    for number, part in enumerate(parts):
        part = part.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if number % 2:
            shown.append(f'<span font_family="Monospace">{part}</span>')
        else:
            stripped = part.strip()
            shown.append(part[:len(part) - len(part.lstrip())] + spoken(stripped) + part[len(part.rstrip()):] if stripped else part)
    return "".join(shown)


def table(content: str) -> Mobject:
    """A Markdown table, drawn as one: its header on a coloured band, a
    rule between rows, the first column flush left, the others centred;
    ticks green and crosses red, as in drawn code."""
    rows = table_rows(content)
    alignments = table_alignments(content)

    def cell(text: str, header: bool) -> Mobject:
        color = OWN["text"] if header else MARKS.get(text, DRAWN_TEXT)
        return MarkupText(f"{cell_markup(text)}|", font="Sans", font_size=CODE_FONT_SIZE, color=color, weight="BOLD" if header else "NORMAL")

    cells = [[cell(text, number == 0) for text in row] for number, row in enumerate(rows)]
    for row in cells:
        for shown in row:
            shown[-1].set_opacity(0)
    columns = len(rows[0])
    widths = [max(row[column].width for row in cells) for column in range(columns)]
    height = max(shown.height for row in cells for shown in row) + 0.3
    gap = 0.5
    width = sum(widths) + gap * (columns - 1) + 2 * CODE_INSET
    drawn = VGroup()
    for number, row in enumerate(cells):
        y = -number * height
        if number == 0:
            drawn.add(Rectangle(width=width, height=height, fill_color=OWN["fill"], fill_opacity=1, stroke_width=0).move_to([width / 2, y, 0]))
        elif number > 1:
            drawn.add(Line([0, y + height / 2, 0], [width, y + height / 2, 0], stroke_color=LIKE_GIT["stroke"], stroke_width=1.5))
        x = CODE_INSET
        for column, shown in enumerate(row):
            if alignments[column] == "left":
                shown.move_to([x, y, 0], aligned_edge=LEFT)
            else:
                shown.move_to([x + widths[column] / 2, y, 0])
            drawn.add(shown)
            x += widths[column] + gap
    frame = RoundedRectangle(corner_radius=0.15, width=width, height=height * len(cells), stroke_color=LIKE_GIT["stroke"], stroke_width=1.5)
    frame.move_to([width / 2, -(len(cells) - 1) * height / 2, 0])
    background = frame.copy().set_fill(LIKE_GIT["fill"], 1).set_stroke(width=0)
    return VGroup(background, *drawn, frame)


def commands(content: str) -> Mobject:
    """A program's commands: first those it names after Git's, then,
    after a blank line, its own, each kind in a box of its own colour.
    Both boxes are as tall, and their rows line up."""
    groups = [group.split("\n") for group in content.split("\n\n")]
    rows = min(COMMAND_ROWS, max(len(group) for group in groups))

    def names(group: list[str], colour: str) -> VGroup:
        shown = VGroup(*(Text(f"{name}|", font="Monospace", font_size=COMMAND_FONT_SIZE, color=colour) for name in group))
        # An invisible bar makes every name as tall, so the rows share their baselines.
        for name in shown:
            name[-1].set_opacity(0)
        columns = -(-len(group) // rows)
        return shown.arrange_in_grid(rows=min(rows, len(group)), cols=columns, flow_order="dr", col_alignments="l" * columns, buff=(0.4, 0.18))

    shown = [names(group, style["text"]) for group, style in zip(groups, (LIKE_GIT, OWN))]
    height = max(group.height for group in shown) + 2 * CODE_INSET
    boxes = VGroup()
    for group, style in zip(shown, (LIKE_GIT, OWN)):
        box = RoundedRectangle(corner_radius=0.15, width=group.width + 2 * CODE_INSET, height=height,
                               fill_color=style["fill"], fill_opacity=1, stroke_color=style["stroke"], stroke_width=2)
        box.align_to(group, UP + LEFT).shift(CODE_INSET * (UP + LEFT))
        boxes.add(VGroup(box, group))
    return boxes.arrange(RIGHT, buff=BESIDE_GAP, aligned_edge=UP)


def still_to_show(shown_for: float) -> float:
    """How much longer a block that has been on screen for shown_for seconds stays."""
    return max(0, MIN_BLOCK_SECONDS - shown_for)


@cache
def heading_width(text: str) -> float:
    return heading_line(text).width


def heading_line(text: str) -> Mobject:
    """One line of a heading, with a trailing bar as deep as any descender,
    so every line measures the same below its baseline."""
    return drawing(Block("heading", f"{text}|")).scale(0.8)


def heading(text: str, left: float | None = None) -> Mobject:
    """The heading of a slide, one line at the top of the room, standing on
    HEADING_BOTTOM. Centred, or starting at x = left. One too wide to end
    inside the right padding fails the build: shorten it."""
    strut = heading_line(text)
    strut.move_to([0, HEADING_BOTTOM + strut.height / 2, 0])
    line = VGroup(*strut[:-1])
    if left is not None:
        line.align_to([left, 0, 0], LEFT)
    else:
        line.set_x(0)
    room = FRAME_WIDTH - 2 * CODE_INSET if left is None else FRAME_WIDTH / 2 - CODE_INSET - left
    if line.width > room:
        raise EpisodeError(f"A heading is wider than a slide; shorten it:\n{text}")
    return VGroup(line)


def side_by_side(left: Block, right: Block) -> Mobject:
    """Two visuals in a row, tops aligned: code keeps its font size, and a
    diagram fills the width the code leaves. A recording of the code
    plays in the right half, so the diagram keeps to the left one."""
    content_height = CONTENT_TOP + FRAME_HEIGHT / 2
    if left.video:
        diagram = drawing(left)
        return Group(fitted(diagram, (FRAME_WIDTH - BESIDE_GAP) * (left.share or DIAGRAM_SHARE), content_height))
    if shown_link(right):
        # A code block that leads to a page holds no command to copy: its
        # QR code goes in the corner, see with_link, and the diagram
        # fills the width left of it and its page's title in one line.
        diagram = drawing(left)
        room = qr_corner(right, FRAME_WIDTH).get_left()[0] - BESIDE_GAP - CONTENT_LEFT
        return Group(fitted(diagram, room, content_height))
    # What I say over the slide is said over the diagram's block.
    parts = [drawing(left), drawing(replace(right, narration=left.narration + right.narration))]
    fixed = sum(part.width for block, part in zip((left, right), parts) if block.kind in ("code", "commands"))
    images = [part for block, part in zip((left, right), parts) if block.kind == "image"]
    room = FRAME_WIDTH - BESIDE_GAP - fixed
    if images and room < FRAME_WIDTH / 4:
        code = next(block for block in (left, right) if block.kind in ("code", "commands"))
        raise EpisodeError(f"A code block leaves its diagram too little room beside it; shorten its lines, or give it a # address line:\n{code.content}")
    for part in images:
        fitted(part, room / len(images), content_height)
    row = Group(*parts).arrange(RIGHT, buff=BESIDE_GAP, aligned_edge=UP)
    if row.width > FRAME_WIDTH:
        row.scale(FRAME_WIDTH / row.width)
    return row


def framed(block: Block) -> Mobject:
    """The block's visual, sized to fit the frame. Code keeps its font size,
    so every block reads the same, unless it doesn't fit. Headings, code and
    diagrams keep to their areas; title and closing cards are centred."""
    if block.kind == "heading":
        return heading(block.content, left=TEXT_LEFT)
    if block.beside:
        mobject = side_by_side(block, block.beside)
    else:
        mobject = drawing(block)
    if block.kind == "image" and not block.beside:
        fitted(mobject, 12, mobject.height * 12 / mobject.width)
    if block.kind == "code" and (wrapped := wrapped_code(shown_code(block))[1]):
        print(f"A code block's lines are too wide for the frame and wrap between words; shorten them:\n" + "\n".join(wrapped), file=sys.stderr)
    hangs = block.kind in ("code", "table", "image", "commands")
    content_height = CONTENT_TOP + FRAME_HEIGHT / 2 if hangs else FRAME_HEIGHT
    if mobject.width > FRAME_WIDTH or mobject.height > content_height:
        mobject.scale(min(FRAME_WIDTH / mobject.width, content_height / mobject.height))
    if hangs:
        mobject.align_to([CONTENT_LEFT, 0, 0], LEFT).set_y(CONTENT_TOP - mobject.height / 2)
        if block.centered:
            mobject.set_x(0)
    if block.heading:
        mobject = Group(heading(block.heading, left=TEXT_LEFT), mobject)
    return with_link(block, mobject)


if "EPISODE" in os.environ:
    # Only my own voice makes the video; a preview says which voice it has.
    voice = os.environ.get("VOICE", "piper")
    suffix = "" if voice == "recorder" else f"-{voice}"
    config.output_file = f"{find_episode(os.environ['EPISODE']).name}-{os.environ.get('EPISODE_LANG', 'en')}{suffix}"


class Episode(VoiceoverScene):
    def construct(self) -> None:
        episode = find_episode(os.environ["EPISODE"])
        lang = os.environ.get("EPISODE_LANG", "en")
        voiceovers = episode / "voiceovers" / lang
        voiceovers.mkdir(parents=True, exist_ok=True)
        voice = os.environ.get("VOICE", "piper")
        if voice == "recorder":
            from recorder import PipeWireRecorder

            self.set_speech_service(PipeWireRecorder(cache_dir=voiceovers, transcription_model=None))
        else:
            if voice == "piper":
                self.set_speech_service(Piper(lang, cache_dir=voiceovers / voice))
            else:
                self.set_speech_service(Silence(cache_dir=voiceovers / voice))

        blocks = parse(episode / f"{lang}.md")
        if quiet := silent(blocks):
            raise SystemExit(f"Nothing is said over these blocks, give each a paragraph of its own: {[block.content.splitlines()[0] for block in quiet]}")
        shown: Mobject | None = None
        for block in blocks:
            mobject = framed(block)
            start = self.renderer.time
            link = None
            if shown:
                transition = [FadeIn(mobject), FadeOut(shown)]
            else:
                # The title is there from the first frame on, so the thumbnail
                # shows it; its link comes a second later, to keep it clean.
                if block.address:
                    mobject, link = mobject
                self.add(mobject)
                transition = []
            for index, paragraph in enumerate(block.narration):
                with self.voiceover(text=paragraph) as tracker:
                    if index == 0 and transition:
                        self.play(*transition, run_time=min(1, tracker.duration))
                    if index == 0 and link:
                        self.wait(1)
                        self.play(FadeIn(link), run_time=0.5)
                        mobject = Group(mobject, link)
                self.wait(BLOCK_PAUSE if index == len(block.narration) - 1 else PARAGRAPH_PAUSE)
            if wait := still_to_show(self.renderer.time - start):
                self.wait(wait)
            shown = mobject
        self.play(FadeOut(shown))

