"""Records the talks' documentation examples and live demos as asciinema
casts: what the terminal printed, as text, and when. The deck plays a
cast as text in real time, and a slide draws its last screen as vectors.

A shell in a pseudo-terminal is typed into at a typist's pace, as the
docs run the example. Its terminal is wide, so nothing wraps there; the
cast then shows its screen in the slide's columns, a line too wide
wrapped between words, at one type size for every recording."""

import codecs
import fnmatch
import fcntl
import hashlib
import json
import math
import os
import pty
import re
import select
import signal
import struct
import sys
import termios
import time
import tomllib
from pathlib import Path

import cairo
import pyte

from episode import CODE_INSET, TALL_OUTPUT_SHARE, content_area, key_commands, wrap
from examples import Example, commands
from manim import config
from post import EPISODES, EpisodeError

RECORDINGS = EPISODES / "talks" / "recordings"

# The terminal's type in pixels of a full HD slide, the same in every
# recording: as small as it reads well from the back of a room.
FONT_SIZE = 26
# DejaVu Sans Mono's advance, ascent and descent, in 2048ths of its size,
# and the line height, 1.25 times its ascent and descent.
CHARACTER_WIDTH = 1233 / 2048
ASCENT, DESCENT = 1901, 483
LINE_HEIGHT = 1.25 * (ASCENT + DESCENT) / 2048
# The recording's terminal: wide enough that no line wraps in it.
WIDE = 400

# How a person types and waits: per character, before the first command,
# after each, and at the end.
TYPING = 0.045
PAUSES = {"start": 1.0, "command": 2.0, "end": 2.0}
WAIT_TIMEOUT = 120

# fish's keyboard modes, CSI > … m, which pyte would take for colors:
# "> 4;1" for underlined and bold.
KEYBOARD_MODES = re.compile(r"\x1b\[>[0-9;]*m")

THEME = {
    "foreground": "#081421", "background": "#ffffff", "cursor": "#0a6b9c",
    "black": "#081421", "red": "#b3261e", "green": "#247044", "yellow": "#805d00",
    "blue": "#0a6b9c", "magenta": "#7950a3", "cyan": "#006d77", "white": "#f0f3f5",
    "brightBlack": "#5d7189", "brightRed": "#b3261e", "brightGreen": "#247044", "brightYellow": "#805d00",
    "brightBlue": "#0a6b9c", "brightMagenta": "#7950a3", "brightCyan": "#006d77", "brightWhite": "#ffffff",
}
PALETTE = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
PALETTE += ["bright" + color.capitalize() for color in PALETTE]
# pyte's names for the palette's first eight colors, in its order.
PYTE_NAMES = ["black", "red", "green", "brown", "blue", "magenta", "cyan", "white"]


def size(beside: bool = False, share: float | None = None) -> tuple[int, int]:
    """The content area of a full HD slide, or its part beside a diagram,
    in pixels."""
    _, _, width, height = content_area(beside, share)
    return round(1920 * width), round(1080 * height)


def padding() -> int:
    """A code block's inset in pixels of a full HD slide, so the terminal's
    text starts where code and headings do."""
    return round(CODE_INSET * 1920 / config.frame_width)


def cell() -> int:
    """A character's width in whole pixels, as a terminal lays them out."""
    return math.ceil(FONT_SIZE * CHARACTER_WIDTH)


def geometry(beside: bool = False, share: float | None = None) -> tuple[int, int]:
    """The columns and rows of the terminal in the content area, or beside a diagram."""
    width, height = (side - 2 * padding() for side in size(beside, share))
    return int(width // cell()), int(height // (FONT_SIZE * LINE_HEIGHT))


class Screen(pyte.Screen):
    """A screen that answers the shell's questions, such as where the
    cursor is, as a terminal would."""

    def __init__(self, columns: int, lines: int, answer=None) -> None:
        super().__init__(columns, lines)
        self.answer = answer

    def write_process_input(self, data: str) -> None:
        if self.answer:
            self.answer(data)


def view(screen: pyte.Screen, columns: int, rows: int) -> tuple[list[list], tuple[int, int], list[str]]:
    """The screen in columns and rows: its lines wrapped between words, the
    last rows of them, where the cursor is in them, and the lines that wrapped."""
    def blank(char) -> bool:
        return char.data == " " and char.bg == "default" and not char.reverse

    cursor_y, cursor_x = screen.cursor.y, screen.cursor.x
    shown = [y for y in range(screen.lines) if any(not blank(char) for char in screen.buffer[y].values())]
    lines, cursor, wrapped = [], (0, 0), []
    for y in range(max(shown + [cursor_y]) + 1):
        row = [screen.buffer[y][x] for x in range(screen.columns)]
        length = max((x + 1 for x, char in enumerate(row) if not blank(char)), default=0)
        text = "".join(char.data for char in row[:length])
        pieces = wrap(text, columns)
        if len(pieces) > 1:
            wrapped.append(text)
        for number, (start, end) in enumerate(pieces):
            if y == cursor_y and (start <= cursor_x < end or number == len(pieces) - 1):
                cursor = (len(lines), cursor_x - start)
            lines.append(row[start:end])
    top = max(0, len(lines) - rows)
    return lines[top:], (cursor[0] - top, cursor[1]), wrapped


def sgr(char) -> str:
    """The escape sequence that gives a character its look."""
    codes = ["0"]
    if char.bold:
        codes.append("1")
    if char.reverse:
        codes.append("7")
    for value, normal, bright in ((char.fg, 30, 90), (char.bg, 40, 100)):
        name = value.lower()
        if name == "default":
            continue
        if name in PYTE_NAMES:
            codes.append(str(normal + PYTE_NAMES.index(name)))
        elif name.startswith("bright") and name[6:] in PYTE_NAMES:
            codes.append(str(bright + PYTE_NAMES.index(name[6:])))
        else:
            codes.append(f"{normal + 8};2;{int(name[0:2], 16)};{int(name[2:4], 16)};{int(name[4:6], 16)}")
    return f"\x1b[{';'.join(codes)}m"


def frame(lines: list[list], cursor: tuple[int, int], hidden: bool) -> str:
    """The lines drawn on a cleared screen, and the cursor where it is."""
    out = ["\x1b[?25l\x1b[0m\x1b[H\x1b[2J"]
    for y, row in enumerate(lines):
        out.append(f"\x1b[{y + 1};1H")
        style = None
        for char in row:
            if (look := sgr(char)) != style:
                out.append(look)
                style = look
            out.append(char.data)
        out.append("\x1b[0m")
    out.append(f"\x1b[{cursor[0] + 1};{cursor[1] + 1}H")
    if not hidden:
        out.append("\x1b[?25h")
    return "".join(out)


class Session:
    """A shell in a pseudo-terminal, typed into as a person would, that
    keeps what it prints from when the recording starts."""

    def __init__(self, command: list[str], columns: int, rows: int) -> None:
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))
            os.chdir(EPISODES)
            os.environ.update(TERM="xterm-256color", COLUMNS=str(columns), LINES=str(rows))
            os.execvp(command[0], command)
        self.screen = Screen(columns, rows, lambda data: os.write(self.fd, data.encode()))
        self.stream = pyte.Stream(self.screen)
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self.start: float | None = None
        self.printed = 0
        self.events: list[tuple[float, str]] = []

    def read(self, seconds: float) -> None:
        """What the shell prints in the next seconds."""
        end = time.monotonic() + seconds
        while True:
            ready, _, _ = select.select([self.fd], [], [], max(0.0, end - time.monotonic()))
            if ready:
                try:
                    data = KEYBOARD_MODES.sub("", self.decoder.decode(os.read(self.fd, 65536)))
                except OSError:
                    return
                self.stream.feed(data)
                self.printed += 1
                if self.start is not None and data:
                    self.events.append((time.monotonic() - self.start, data))
            if time.monotonic() >= end:
                return

    def prompted(self) -> bool:
        return re.fullmatch(r"(\S+ )?\$", self.screen.display[self.screen.cursor.y].rstrip()) is not None

    def wait(self, printed: int = -1) -> None:
        """Until the prompt shows, once the shell printed more than it had."""
        deadline = time.monotonic() + WAIT_TIMEOUT
        while self.printed <= printed or not self.prompted():
            if time.monotonic() > deadline:
                raise TimeoutError("\n".join(line.rstrip() for line in self.screen.display))
            self.read(0.02)

    def type(self, text: str, delay: float) -> None:
        for character in text:
            os.write(self.fd, character.encode())
            self.read(delay)

    def run(self, command: str, delay: float = TYPING, bold: bool = False) -> None:
        """Types the command and waits for its prompt. A bold command shows
        in bold until fish resets the look after running it."""
        if bold and self.start is not None:
            self.events.append((time.monotonic() - self.start, "\x1b[1m"))
        printed = self.printed
        for line in command.splitlines():
            self.type(line, delay)
            printed = self.printed
            self.type("\r", 0)
        self.wait(printed)

    def record(self) -> None:
        """Starts the recording with the screen as it is."""
        self.start = time.monotonic()
        lines, cursor, _ = view(self.screen, self.screen.columns, self.screen.lines)
        # asciinema-player skips what happens at 0 when it starts playing.
        self.events.append((0.01, frame(lines, cursor, False)))

    def close(self) -> None:
        os.kill(self.pid, signal.SIGHUP)
        os.waitpid(self.pid, 0)
        os.close(self.fd)


# A line the shell shows a prompt on: a bare "$", or one with a command.
PROMPT_LINE = re.compile(r"(\S+ )?\$( .*)?")
EXIT_CODE = re.compile(r"\[\d+\]")


def printed(events: list[tuple[float, str]], rows: int) -> list[str]:
    """Every line the terminal showed, those scrolled off the top too."""
    screen = pyte.HistoryScreen(WIDE, rows, history=100_000, ratio=0.5)
    stream = pyte.Stream(screen)
    for _, data in events:
        stream.feed(data)
    top = ["".join(line[x].data for x in range(WIDE)).rstrip() for line in screen.history.top]
    return top + [line.rstrip() for line in screen.display]


def outputs(lines: list[str], typed: list[str]) -> list[list[str]]:
    """What each typed command printed: the lines after its prompt line and
    the lines it continued on, up to the next prompt."""
    result, index = [], 0
    for command in typed:
        while index < len(lines) and not PROMPT_LINE.fullmatch(lines[index]):
            index += 1
        index += command.count("\n") + 1
        shown = []
        while index < len(lines) and not PROMPT_LINE.fullmatch(lines[index]):
            shown.append(lines[index])
            index += 1
        while shown and not shown[-1]:
            shown.pop()
        result.append(shown)
    return result


def expected_outputs(body: str) -> list[list[str]]:
    """What the docs expect each command of body to print, as scrut reads
    it: the lines after a command and its "> " lines, without exit codes."""
    result, continues = [], False
    for line in body.splitlines():
        if line.startswith("$ "):
            result.append([])
            continues = True
        elif line.startswith("> ") and continues:
            continue
        else:
            continues = False
            if result and not EXIT_CODE.fullmatch(line):
                result[-1].append(line.expandtabs())
    for shown in result:
        while shown and not shown[-1]:
            shown.pop()
    return result


def matches(shown: str, expected: str) -> bool:
    if expected.endswith(" (glob)"):
        return fnmatch.fnmatchcase(shown, expected.removesuffix(" (glob)"))
    return shown == expected.rstrip()


def check_printed(events: list[tuple[float, str]], rows: int, body: str) -> None:
    """Fails unless each command printed what the docs expect of it, so a
    slide never shows an error the docs don't, e.g. from a tool missing
    where it was recorded."""
    typed = commands(body)
    for command, shown, expected in zip(typed, outputs(printed(events, rows), typed), expected_outputs(body)):
        if len(shown) != len(expected) or not all(map(matches, shown, expected)):
            raise EpisodeError(f"the recording of $ {command} printed what the docs don't expect:\n"
                               + "\n".join(shown) + "\ninstead of:\n" + "\n".join(expected))


def asciicast(command: list[str], body: str, beside: bool = False, hidden: str = "", bold: tuple[int, ...] = (), share: float | None = None,
              checked: bool = True) -> str:
    """The commands of body typed into the shell command starts, after the
    hidden ones, as a cast in the content area's columns and rows; the
    commands numbered in bold, in bold. Checked, each command must print
    what body expects of it."""
    columns, rows = geometry(beside, share)
    session = Session(command, WIDE, rows)
    try:
        session.wait()
        for line in commands(hidden) if hidden else []:
            session.run(line, 0)
        session.run("clear", 0)
        session.record()
        session.read(PAUSES["start"])
        for number, line in enumerate(commands(body)):
            session.run(line, bold=number in bold)
            session.read(PAUSES["command"])
        session.read(PAUSES["end"])
    finally:
        session.close()
    if checked:
        check_printed(session.events, rows, body)
    # Each change, drawn again in the slide's columns.
    screen = Screen(WIDE, rows)
    stream = pyte.Stream(screen)
    events, shown, wrapped = [], None, []
    for at, data in session.events:
        stream.feed(data)
        lines, cursor, wrapped = view(screen, columns, rows)
        drawn = frame(lines, cursor, screen.cursor.hidden)
        if drawn != shown:
            events.append([round(at, 6), "o", drawn])
            shown = drawn
    theme = {"fg": THEME["foreground"], "bg": THEME["background"], "palette": ":".join(THEME[color] for color in PALETTE)}
    header = {"version": 2, "width": columns, "height": rows, "font_size": FONT_SIZE, "theme": theme, "wrapped": wrapped}
    return "\n".join(json.dumps(line, ensure_ascii=False) for line in [header, *events]) + "\n"


def record(name: str, command: list[str], body: str, beside: bool, hidden: str, dependencies: list[Path],
           section: str | None = None, said: list[str] = (), share: float | None = None, checked: bool = True) -> Path:
    """The cast of name, recorded again when what it shows or runs changed,
    with the commands the slide is about in bold."""
    bold = tuple(key_commands(commands(body), section, said))
    fingerprint = hashlib.sha256(json.dumps([command, body, beside, hidden, bold, share]).encode() + Path(__file__).read_bytes() +
                                 b"".join(path.read_bytes() for path in dependencies)).hexdigest()
    cast = RECORDINGS / f"{name}.cast"
    stamp = RECORDINGS / f"{name}.cast.sha256"
    output = EPISODES / "media" / "recordings" / name
    output.mkdir(parents=True, exist_ok=True)
    # A talk watcher and terminal-record may record the same example at
    # once: the second waits for the first, then finds its cast current.
    with (output / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (cast.is_file() and stamp.is_file() and stamp.read_text().strip() == fingerprint):
            print(f"Recording {name}…", flush=True)
            pending = output / f"{name}.cast"
            pending.write_text(asciicast(command, body, beside, hidden, bold, share, checked=checked))
            pending.replace(cast)
            stamp.write_text(fingerprint + "\n")
    if wrapped := json.loads(cast.read_text().split("\n", 1)[0])["wrapped"]:
        print(f"{name}: lines too wide for the slide wrap between words; shorten them:\n" + "\n".join(wrapped), file=sys.stderr)
    return cast


SOURCED = re.compile(r'"\$TESTDIR/([^"$]+)"')


def setup_scripts(example: Example) -> list[Path]:
    """The scripts the commands before the example source, with a
    setup.sh beside one."""
    page = EPISODES / example.page
    scripts = [(page.parent / path).resolve() for path in SOURCED.findall(example.before)]
    scripts = [script for script in scripts if script.is_file()]
    helpers = [script.with_name("setup.sh") for script in scripts if script.with_name("setup.sh").is_file()]
    return scripts + helpers


def docs_shell(example: Example) -> tuple[list[str], list[Path]]:
    """The shell an example runs in, where its docs page runs it: in a
    sandbox, after the page's commands before it; and the files it
    depends on."""
    prepare = EPISODES / "media" / "recordings" / example.name / "prepare.sh"
    prepare.parent.mkdir(parents=True, exist_ok=True)
    script = example.before + "\n"
    if not prepare.is_file() or prepare.read_text() != script:
        prepare.write_text(script)
    command = ["bash", "talks/recordings/docs-shell.sh", str(example.page), str(prepare.relative_to(EPISODES))]
    return command, [prepare, RECORDINGS / "docs-shell.sh", RECORDINGS / "terminal.fish", *setup_scripts(example)]


def recording(example: Example, beside: bool = False, section: str | None = None, said: list[str] = (),
              share: float | None = None) -> Path:
    """A documentation example in its docs shell. Beside a diagram, it
    has fewer columns, and a name of its own."""
    command, dependencies = docs_shell(example)
    return record(f"{example.name}-beside" if beside else example.name, command, example.body, beside, "", dependencies, section, said, share)


def share_beside(code: str) -> float | None:
    """The diagram's part of the width beside a recording of code: half,
    unless the code's lines, wrapped in the half left, need more rows than
    the terminal has; then TALL_OUTPUT_SHARE, so they fit."""
    columns, rows = geometry(beside=True)
    needed = sum(max(1, len(wrap(line, columns))) for line in (code + "\n$ ").split("\n"))
    return None if needed <= rows else TALL_OUTPUT_SHARE


def live_recording(name: str, code: str, setup: str = "", section: str | None = None, said: list[str] = ()) -> Path:
    """A talk's live-demo commands, one per line, run in an empty folder
    with the network, after the setup's, which the recording doesn't show:
    their output may change, so a recording keeps the output of the day
    the commands last changed."""
    body = "\n".join(f"$ {line}" for line in code.strip().splitlines())
    hidden = "\n".join(f"$ {line}" for line in setup.strip().splitlines())
    return record(name, ["bash", "talks/recordings/live-shell.sh"], body, False, hidden,
                  [RECORDINGS / "live-shell.sh", RECORDINGS / "terminal.fish"], section, said, checked=False)


def last_screen(path: Path) -> tuple[dict, pyte.Screen]:
    """The cast's header and its screen at the end."""
    header, *events = (json.loads(line) for line in path.read_text().splitlines())
    screen = Screen(header["width"], header["height"])
    stream = pyte.Stream(screen)
    for _, _, data in events:
        stream.feed(data)
    return header, screen


def color(name: str, header: dict, default: str) -> tuple[float, ...]:
    """A pyte color as RGB: one of the theme's palette, or hex."""
    palette = header["theme"]["palette"].split(":")
    name = name.lower()
    if name == "default":
        value = default
    elif name in PYTE_NAMES:
        value = palette[PYTE_NAMES.index(name)]
    elif name.startswith("bright") and name[6:] in PYTE_NAMES:
        value = palette[8 + PYTE_NAMES.index(name[6:])]
    else:
        value = "#" + name
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def draw(ctx: cairo.Context, path: Path, box: tuple[float, float, float, float]) -> None:
    """The cast's last screen in the box, in page units of a slide half
    as wide as full HD."""
    header, screen = last_screen(path)
    theme = header["theme"]
    scale = 0.5
    left, top = box[0] + padding() * scale, box[1] + padding() * scale
    font = header["font_size"] * scale
    width = math.ceil(header["font_size"] * CHARACTER_WIDTH) * scale
    row = header["font_size"] * LINE_HEIGHT * scale
    baseline = (row - font * (ASCENT + DESCENT) / 2048) / 2 + font * ASCENT / 2048
    ctx.save()
    ctx.set_font_size(font)
    for y in range(screen.lines):
        line = screen.buffer[y]
        for x in range(screen.columns):
            char = line[x]
            fg, bg = color(char.fg, header, theme["fg"]), color(char.bg, header, theme["bg"])
            if char.reverse:
                fg, bg = bg, fg
            if char.bg != "default" or char.reverse:
                ctx.set_source_rgb(*bg)
                ctx.rectangle(left + x * width, top + y * row, width, row)
                ctx.fill()
            if char.data.strip():
                ctx.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL,
                                     cairo.FONT_WEIGHT_BOLD if char.bold else cairo.FONT_WEIGHT_NORMAL)
                ctx.set_source_rgb(*fg)
                ctx.move_to(left + x * width, top + y * row + baseline)
                ctx.show_text(char.data)
    if not screen.cursor.hidden:
        ctx.set_source_rgb(*color("default", header, THEME["cursor"]))
        ctx.rectangle(left + screen.cursor.x * width, top + screen.cursor.y * row, width, row)
        ctx.fill()
    ctx.restore()


def talk_recordings() -> list[Path]:
    """Records every talk's examples and live demos, and removes the
    recordings no talk shows any more."""
    from talk import talk_blocks

    casts = []
    for plan in sorted((EPISODES / "talks").glob("*.toml")):
        for lang in tomllib.loads(plan.read_text())["title"]:
            casts += [block.video for block in talk_blocks(plan, lang) if block.video]
    kept = {cast.name for cast in casts} | {f"{cast.name}.sha256" for cast in casts}
    for path in RECORDINGS.iterdir():
        if path.suffix in (".mp4", ".cast", ".sha256", ".tape") and path.name not in kept:
            path.unlink()
    return sorted(set(casts))


if __name__ == "__main__":
    for cast in talk_recordings():
        print(cast)
