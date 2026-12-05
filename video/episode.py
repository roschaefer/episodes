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
import json
import os
import re
import subprocess
import urllib.parse
import sys
from functools import cache
from itertools import combinations
from dataclasses import dataclass, field, replace
from pathlib import Path

from manim import BLACK, DOWN, LEFT, RIGHT, UP, WHITE, Code, FadeIn, FadeOut, Group, ImageMobject, Mobject, RoundedRectangle, SVGMobject, Text, VGroup, config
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
FRAME_WIDTH = 13
FRAME_HEIGHT = 7
# Slides with a heading share one layout: the heading stands on the bottom
# of its area, the content hangs from the top of its own, so both stay put
# from slide to slide, whatever their size; code and diagrams without a
# heading hang from the same line. A heading too wide for one line wraps,
# keeping its font size; its area has room for HEADING_LINES.
HEADING_LINES = 2
HEADING_LINE_PITCH = 0.65
HEADING_BOTTOM = FRAME_HEIGHT / 2 - 0.8 - (HEADING_LINES - 1) * HEADING_LINE_PITCH
CONTENT_TOP = HEADING_BOTTOM - 0.4
# Headings, code and diagrams start at the content area's left edge; text
# starts CODE_INSET further in, inside a code block's box, and headings
# and terminal recordings start there too.
CONTENT_LEFT = -FRAME_WIDTH / 2
CODE_INSET = 0.3
TEXT_LEFT = CONTENT_LEFT + CODE_INSET


def content_area(beside: bool = False) -> tuple[float, float, float, float]:
    """Where code and diagrams hang below a heading, as fractions of the
    frame: left, top, width and height. Terminal recordings fill it, or,
    beside a diagram, its right half."""
    width, height = config.frame_width, config.frame_height
    left, shown = CONTENT_LEFT, FRAME_WIDTH
    if beside:
        shown = (FRAME_WIDTH - BESIDE_GAP) * (1 - DIAGRAM_SHARE)
        left += FRAME_WIDTH - shown
    return ((left + width / 2) / width, (height / 2 - CONTENT_TOP) / height,
            shown / width, (CONTENT_TOP + FRAME_HEIGHT / 2) / height)

config.background_color = WHITE


@dataclass
class Block:
    kind: str  # "title", "heading", "image", "code", "commands", "docs" or "question"
    content: str
    narration: list[str] = field(default_factory=list)
    # The heading shown above a diagram or code block, see with_headings.
    heading: str | None = None
    # A page to read on, shown small by its QR code: on the title slide,
    # the docs chapter the episode goes with.
    address: str | None = None
    author: str | None = None
    video: Path | None = None
    # Where the docs run it, for a console block.
    example: Example | None = None
    # The code fence's language, e.g. "js".
    language: str | None = field(default=None, compare=False)
    # A diagram or code block shown to the right of this one.
    beside: "Block | None" = None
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
# recording.
DIAGRAM_SHARE = 0.4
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
        elif image := re.fullmatch(r"!\[[^\]]*\]\(([^)]+)\)", line.strip()):
            start(Block("image", str((path.parent / image.group(1)).resolve())))
        elif heading := re.fullmatch(r"#+ +(.*)", line):
            start(Block("heading", spoken(heading.group(1))))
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
            section = block.content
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
        if previous and previous.kind == "heading" and block.kind in ("code", "image"):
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
    title = page_title(site, path) if path else None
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
    return VGroup(*(Text(line.strip(), color="#5d7189", font_size=font_size) for line in lines)).arrange(DOWN, buff=0.12, aligned_edge=LEFT)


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
# the closing card's.
QR_SIZE = 2.0


def qr_code(link: str) -> Mobject:
    """The link as a QR code, so a viewer can open what they see."""
    out = EPISODES / "media" / "qr" / f"{hashlib.sha256(link.encode()).hexdigest()[:8]}.svg"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(qrcode.make(link, image_factory=qrcode.image.svg.SvgPathImage, border=1).to_string())
    return SVGMobject(out).set_fill(BLACK, 1).set_stroke(width=0).scale_to_fit_height(2.5)


def with_link(block: Block, mobject: Mobject) -> Mobject:
    """The docs card with its QR code beside it; any other block with its
    address small at the bottom right, by the QR code, out of its way."""
    link = shown_link(block)
    if not link:
        return mobject
    if block.kind == "docs":
        card = VGroup(mobject, qr_code(link)).arrange(RIGHT, buff=0.6)
        return card.scale_to_fit_width(FRAME_WIDTH) if card.width > FRAME_WIDTH else card
    corner = VGroup(
        caption(block, FRAME_WIDTH / 3, 18),
        qr_code(link).scale_to_fit_height(QR_SIZE),
    ).arrange(RIGHT, buff=0.3, aligned_edge=DOWN)
    corner.to_corner(DOWN + RIGHT, buff=0.6)
    top, bottom = config.frame_height / 2 - 0.3, corner.get_top()[1] + 0.3
    content = mobject[1] if block.heading else mobject
    hangs = block.kind in ("code", "image", "commands")
    if hangs:
        top = CONTENT_TOP
    if content.height > top - bottom:
        content.scale_to_fit_height(top - bottom)
    if hangs:
        content.align_to([CONTENT_LEFT, 0, 0], LEFT).set_y(top - content.height / 2)
    else:
        content.move_to([0, (top + bottom) / 2, 0])
    return Group(mobject, corner)


def drawing(block: Block) -> Mobject:
    if block.kind == "title":
        title = Text(block.content, color="#081421", font_size=56)
        if block.author:
            return VGroup(title, Text(block.author, color="#5d7189", font_size=28)).arrange(DOWN, buff=0.6)
        return title
    if block.kind == "heading":
        return Text(block.content, color="#0a6b9c", font_size=44)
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
        return SVGMobject(plain_svg(Path(block.content)))
    if block.kind == "commands":
        return commands(block.content)
    named = LANGUAGE_NAMES.get(block.language)
    text, _, origin = wrapped_code(shown_code(block))
    language = block.language if named else "console"
    shown = code(text, language)
    if not named:
        key = key_lines(shown_code(block), block.section, block.narration)
        bold_lines = [number for number, line in enumerate(origin) if line in key]
        if bold_lines:
            # The same code in bold: its lines take the place of the key command's.
            bold = code(text, language, "BOLD")
            for number in bold_lines:
                regular, heavy = shown.code_lines[number], bold.code_lines[number]
                if len(regular) and len(heavy) == len(regular):
                    heavy.shift(regular[0].get_left() - heavy[0].get_left())
                    shown.code_lines.submobjects[number] = heavy
        return shown
    label = Text(named, color="#5d7189", font_size=18)
    return VGroup(label, shown).arrange(DOWN, buff=0.12, aligned_edge=RIGHT)


# A command list's names, in columns of up to COMMAND_ROWS.
COMMAND_FONT_SIZE = 44
COMMAND_ROWS = 4
# The command list's two kinds of command: a box each, in matching styles.
LIKE_GIT = {"fill": "#F3F5F8", "stroke": "#C9D1DB", "text": "#081421"}
OWN = {"fill": "#dcecf6", "stroke": "#0a6b9c", "text": "#0a6b9c"}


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
        return shown.arrange_in_grid(rows=min(rows, len(group)), cols=columns, flow_order="dr", col_alignments="l" * columns, buff=(0.8, 0.35))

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


def wrapped(text: str) -> list[str]:
    """The heading in as few lines as fit the frame's width, balanced so
    they are as even as can be: the heading fills a rectangle."""
    words = text.split()
    for count in range(1, len(words) + 1):
        candidates = []
        for breaks in combinations(range(1, len(words)), count - 1):
            bounds = zip((0, *breaks), (*breaks, len(words)))
            lines = [" ".join(words[start:end]) for start, end in bounds]
            widths = [heading_width(line) for line in lines]
            if max(widths) <= FRAME_WIDTH:
                candidates.append((max(widths), max(widths) - min(widths), lines))
        if candidates:
            return min(candidates)[2]
    return words


def heading(text: str, left: float | None = None) -> Mobject:
    """The heading of a slide, its last line standing on HEADING_BOTTOM by
    its baseline, the lines before it stacked above at the same font size.
    Centred, or with its lines starting at x = left."""
    lines = wrapped(text)
    if len(lines) > HEADING_LINES:
        print(f"A heading takes more than {HEADING_LINES} lines and shrinks; shorten it:\n{text}", file=sys.stderr)
    shown = VGroup()
    for above, line in enumerate(reversed(lines)):
        strut = heading_line(line)
        strut.move_to([0, HEADING_BOTTOM + above * HEADING_LINE_PITCH + strut.height / 2, 0])
        line_shown = VGroup(*strut[:-1])
        shown.add(line_shown.set_x(0) if left is None else line_shown.align_to([left, 0, 0], LEFT))
    if shown.width > FRAME_WIDTH or shown.get_top()[1] > FRAME_HEIGHT / 2:
        shown.scale(min(FRAME_WIDTH / shown.width, (FRAME_HEIGHT / 2 - HEADING_BOTTOM) / (shown.get_top()[1] - HEADING_BOTTOM)), about_point=[left or 0, HEADING_BOTTOM, 0])
    return shown


def page_card(block: Block) -> Mobject:
    """A code block that leads to a page, shown beside a diagram: half the
    width holds no command to copy, so its QR code and the page's title lead there."""
    qr = qr_code(shown_link(block)).scale_to_fit_height(QR_SIZE)
    return VGroup(qr, caption(block, qr.width, 20)).arrange(DOWN, buff=0.3, aligned_edge=LEFT)


def side_by_side(left: Block, right: Block) -> Mobject:
    """Two visuals in a row, tops aligned: code keeps its font size, and a
    diagram fills the width the code leaves. A recording of the code
    plays in the right half, so the diagram keeps to the left one."""
    content_height = CONTENT_TOP + FRAME_HEIGHT / 2
    if left.video:
        diagram = drawing(left)
        return Group(diagram.scale(min((FRAME_WIDTH - BESIDE_GAP) * DIAGRAM_SHARE / diagram.width, content_height / diagram.height)))
    # What I say over the slide is said over the diagram's block.
    parts = [drawing(left), page_card(right) if shown_link(right) else drawing(replace(right, narration=left.narration + right.narration))]
    fixed = sum(part.width for block, part in zip((left, right), parts) if block.kind in ("code", "commands"))
    images = [part for block, part in zip((left, right), parts) if block.kind == "image"]
    room = FRAME_WIDTH - BESIDE_GAP - fixed
    if images and room < FRAME_WIDTH / 4:
        code = next(block for block in (left, right) if block.kind in ("code", "commands"))
        raise EpisodeError(f"A code block leaves its diagram too little room beside it; shorten its lines, or give it a # address line:\n{code.content}")
    for part in images:
        part.scale(min(room / len(images) / part.width, content_height / part.height))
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
        mobject.scale_to_fit_width(12)
    if block.kind == "code" and (wrapped := wrapped_code(shown_code(block))[1]):
        print(f"A code block's lines are too wide for the frame and wrap between words; shorten them:\n" + "\n".join(wrapped), file=sys.stderr)
    hangs = block.kind in ("code", "image", "commands")
    content_height = CONTENT_TOP + FRAME_HEIGHT / 2 if hangs else FRAME_HEIGHT
    if mobject.width > FRAME_WIDTH or mobject.height > content_height:
        mobject.scale(min(FRAME_WIDTH / mobject.width, content_height / mobject.height))
    if hangs:
        mobject.align_to([CONTENT_LEFT, 0, 0], LEFT).set_y(CONTENT_TOP - mobject.height / 2)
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

