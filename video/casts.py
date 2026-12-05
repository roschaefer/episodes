"""Records the talks' documentation examples as asciinema casts: what the
terminal printed, as text, and when. A web player plays a cast as text
in real time, and a slide draws its last screen as vectors."""

import codecs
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
import termios
import time
from pathlib import Path

import cairo
import pyte

from examples import Example, commands
from post import EPISODES
from recordings import CHARACTER_WIDTH, LINE_HEIGHT, RECORDINGS, docs_shell, font_size, padding, size, terminal_columns

# As terminal.tape has VHS type and wait.
TYPING = 0.045
WAIT_TIMEOUT = 120
THEME = json.loads(re.search(r"^Set Theme (.*)$", (RECORDINGS / "terminal.tape").read_text(), re.MULTILINE).group(1))
PALETTE = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
PALETTE += ["bright" + color.capitalize() for color in PALETTE]
# DejaVu Sans Mono's ascent and descent, in 2048ths of its size.
ASCENT, DESCENT = 1901, 483


def geometry(body: str, beside: bool = False) -> tuple[int, int, int]:
    """The font size, columns and rows of the terminal VHS would record
    the example in."""
    font = font_size(body, beside)
    width, height = (side - 2 * padding() for side in size(beside))
    return font, terminal_columns(width, font), int(height // (font * LINE_HEIGHT))


class Screen(pyte.Screen):
    """A screen that answers the shell's questions, such as where the
    cursor is, as a terminal would."""

    def __init__(self, columns: int, lines: int, answer=None) -> None:
        super().__init__(columns, lines)
        self.answer = answer

    def write_process_input(self, data: str) -> None:
        if self.answer:
            self.answer(data)


class Session:
    """A shell in a pseudo-terminal, typed into like VHS does, that keeps
    what it prints from when the recording starts."""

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
        while (left := end - time.monotonic()) > 0:
            ready, _, _ = select.select([self.fd], [], [], left)
            if not ready:
                continue
            try:
                data = self.decoder.decode(os.read(self.fd, 65536))
            except OSError:
                return
            self.stream.feed(data)
            self.printed += 1
            if self.start is not None and data:
                self.events.append((time.monotonic() - self.start, data))

    def prompted(self) -> bool:
        return self.screen.display[self.screen.cursor.y].rstrip() == "$"

    def wait(self, printed: int = -1) -> None:
        """Until the prompt shows, as VHS's Wait, once the shell printed
        more than it had."""
        deadline = time.monotonic() + WAIT_TIMEOUT
        while self.printed <= printed or not self.prompted():
            if time.monotonic() > deadline:
                raise TimeoutError("\n".join(self.screen.display))
            self.read(0.02)

    def type(self, text: str, delay: float = TYPING) -> None:
        for character in text:
            os.write(self.fd, character.encode())
            self.read(delay)

    def run(self, command: str, delay: float = TYPING) -> None:
        for line in command.splitlines():
            self.type(line, delay)
            printed = self.printed
            self.type("\r", 0)
        self.wait(printed)

    def record(self) -> None:
        """Starts the recording with the screen as it is."""
        self.start = time.monotonic()
        shown = "".join(f"\x1b[{y + 1};1H{line.rstrip()}" for y, line in enumerate(self.screen.display) if line.strip())
        # asciinema-player skips what happens at 0 when it starts playing.
        self.events.append((0.01, f"\x1b[H\x1b[2J{shown}\x1b[{self.screen.cursor.y + 1};{self.screen.cursor.x + 1}H"))

    def close(self) -> None:
        os.kill(self.pid, signal.SIGHUP)
        os.waitpid(self.pid, 0)
        os.close(self.fd)


def asciicast(body: str, shell: str, beside: bool = False) -> str:
    """The commands of body typed into the shell, as tape types them."""
    font, columns, rows = geometry(body, beside)
    session = Session(["bash", *f"talks/recordings/{shell}".split()], columns, rows)
    try:
        session.wait()
        session.run("clear", 0)
        session.record()
        session.read(1)
        for command in commands(body):
            session.run(command)
            session.read(2)
        session.read(2)
    finally:
        session.close()
    theme = {"fg": THEME["foreground"], "bg": THEME["background"], "palette": ":".join(THEME[color] for color in PALETTE)}
    header = {"version": 2, "width": columns, "height": rows, "font_size": font, "theme": theme}
    return "\n".join(json.dumps(line, ensure_ascii=False) for line in
                     [header, *([round(at, 6), "o", data] for at, data in session.events)]) + "\n"


def cast(example: Example, beside: bool = False) -> Path:
    """A documentation example as a cast, recorded again when it or its
    shell changed."""
    name = f"{example.name}-beside" if beside else example.name
    shell, dependencies = docs_shell(example)
    fingerprint = hashlib.sha256(f"{shell}\n{beside}\n{example.body}".encode() + (RECORDINGS / "terminal.tape").read_bytes() +
                                 Path(__file__).read_bytes() + b"".join(path.read_bytes() for path in dependencies)).hexdigest()
    out = RECORDINGS / f"{name}.cast"
    stamp = RECORDINGS / f"{name}.cast.sha256"
    if out.is_file() and stamp.is_file() and stamp.read_text().strip() == fingerprint:
        return out
    print(f"Recording {name}.cast…", flush=True)
    pending = out.with_suffix(".cast.pending")
    pending.write_text(asciicast(example.body, shell, beside))
    pending.replace(out)
    stamp.write_text(fingerprint + "\n")
    return out


def last_screen(path: Path) -> tuple[dict, pyte.Screen]:
    """The cast's header and its screen at the end."""
    header, *events = (json.loads(line) for line in path.read_text().splitlines())
    screen = Screen(header["width"], header["height"])
    stream = pyte.Stream(screen)
    for _, _, data in events:
        stream.feed(data)
    return header, screen


def color(name: str, header: dict, default: str) -> tuple[float, ...]:
    """A pyte color as RGB: a name of the theme's palette, or hex."""
    palette = header["theme"]["palette"].split(":")
    names = {"brown": "yellow", "brightbrown": "brightYellow"}
    if name == "default":
        value = default
    elif re.fullmatch(r"[0-9a-fA-F]{6}", name):
        value = "#" + name
    else:
        key = names.get(name, name)
        key = key if key in PALETTE else next(p for p in PALETTE if p.lower() == key.lower())
        value = palette[PALETTE.index(key)]
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def draw(ctx: cairo.Context, path: Path, box: tuple[float, float, float, float]) -> None:
    """The cast's last screen in the box, in page units of a slide half
    as wide as full HD, laid out as VHS lays out its terminal."""
    header, screen = last_screen(path)
    theme = header["theme"]
    scale = 0.5
    left, top = box[0] + padding() * scale, box[1] + padding() * scale
    font = header["font_size"] * scale
    cell = math.ceil(header["font_size"] * CHARACTER_WIDTH) * scale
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
                ctx.rectangle(left + x * cell, top + y * row, cell, row)
                ctx.fill()
            if char.data.strip():
                ctx.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL,
                                     cairo.FONT_WEIGHT_BOLD if char.bold else cairo.FONT_WEIGHT_NORMAL)
                ctx.set_source_rgb(*fg)
                ctx.move_to(left + x * cell, top + y * row + baseline)
                ctx.show_text(char.data)
    if not screen.cursor.hidden:
        ctx.set_source_rgb(*color("default", header, THEME["cursor"]))
        ctx.rectangle(left + screen.cursor.x * cell, top + screen.cursor.y * row, cell, row)
        ctx.fill()
    ctx.restore()
