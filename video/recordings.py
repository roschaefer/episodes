"""Render the talks' documentation examples and live demos as light, highlighted VHS recordings."""

import fcntl
import hashlib
import json
import math
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from episode import CODE_INSET, content_area
from manim import config
from examples import Example, commands
from post import EPISODES

RECORDINGS = EPISODES / "talks" / "recordings"


def size(beside: bool = False) -> tuple[int, int]:
    """The content area of a full HD slide, or its half beside a diagram,
    in even pixels, as video encoders need."""
    _, _, width, height = content_area(beside)
    return 2 * round(960 * width), 2 * round(540 * height)


def padding() -> int:
    """A code block's inset in pixels of a full HD slide, so the terminal's
    text starts where code and headings do."""
    return round(CODE_INSET * 1920 / config.frame_width)


def type_commands(body: str, *, hidden: bool = False) -> list[str]:
    lines = []
    for command in commands(body):
        for line in command.splitlines():
            if "`" in line:
                raise ValueError("Backticks in VHS commands are not supported yet")
            lines.extend([f"Type{'@1ms' if hidden else ''} `{line}`", "Enter"])
        lines.extend(["Wait"] if hidden else ["Wait", "Sleep 2s"])
    return lines


# The terminal's font, DejaVu Sans Mono, in 2048ths of its size.
FONT_SIZE = 38
SMALLEST_FONT_SIZE = 30
# Half as wide, the terminal beside a diagram fits few columns: its type may
# shrink further, so a log line still fits on one row.
SMALLEST_FONT_SIZE_BESIDE = 26
CHARACTER_WIDTH = 1233 / 2048
# terminal.tape's line height times the font's ascent and descent.
LINE_HEIGHT = 1.25 * 2384 / 2048


def terminal_columns(width: int, font: int) -> int:
    """The terminal's columns: its cells are whole pixels wide, and it
    wraps a line one column before the width is full."""
    return int(width // math.ceil(font * CHARACTER_WIDTH)) - 1


def font_size(body: str, beside: bool = False) -> int:
    """The largest font size, up to the slides' code size, at which the
    example and the prompt after it fit the terminal. A line too long even
    at the smallest size wraps at any size."""
    width, height = (side - 2 * padding() for side in size(beside))
    # A line needs a column more than it has: a typed one for the cursor
    # after it, and output, too, wraps at the last column.
    lines = [line + " " for line in body.split("\n")] + ["$ "]
    smallest = SMALLEST_FONT_SIZE_BESIDE if beside else SMALLEST_FONT_SIZE
    narrowest = terminal_columns(width, smallest)
    for font in range(FONT_SIZE, smallest - 1, -1):
        columns = terminal_columns(width, font)
        rows = int(height // (font * LINE_HEIGHT))
        if all(len(line) <= columns for line in lines if len(line) <= narrowest) and \
                sum(max(1, -(-len(line) // columns)) for line in lines) <= rows:
            return font
    return smallest


def tape(name: str, body: str, shell: str, hidden: str = "", beside: bool = False) -> str:
    """Types the commands of body in the shell's terminal, after the
    hidden ones, filling the content area or its half beside a diagram."""
    settings = (RECORDINGS / "terminal.tape").read_text().rstrip()
    settings = re.sub(r"^Set FontSize .*$", f"Set FontSize {font_size(body, beside)}", settings, flags=re.MULTILINE)
    width, height = size(beside)
    lines = [f"Output talks/recordings/{name}.mp4", settings, f"Set Width {width}", f"Set Height {height}", f"Set Padding {padding()}",
             "Hide", f"Type@1ms `bash talks/recordings/{shell}`", "Enter", "Wait"]
    if hidden:
        lines.extend(type_commands(hidden, hidden=True))
    lines.extend(["Type@1ms `clear`", "Enter", "Wait", "Show", "Sleep 1s"])
    lines.extend(type_commands(body))
    lines.append("Sleep 2s")
    return "\n".join(lines) + "\n"


SOURCED = re.compile(r'"\$TESTDIR/([^"$]+)"')


def setup_scripts(example: Example) -> list[Path]:
    """The scripts the commands before the example source, with a
    setup.sh beside one."""
    page = EPISODES / example.page
    scripts = [(page.parent / path).resolve() for path in SOURCED.findall(example.before)]
    scripts = [script for script in scripts if script.is_file()]
    helpers = [script.with_name("setup.sh") for script in scripts if script.with_name("setup.sh").is_file()]
    return scripts + helpers


def docs_shell(example: Example) -> tuple[str, list[Path]]:
    """The shell an example runs in, where its docs page runs it: in a
    sandbox, after the page's commands before it; and the files it
    depends on."""
    # Generated like the pending tape: the docs hold the commands.
    prepare = EPISODES / "media" / "recordings" / example.name / "prepare.sh"
    prepare.parent.mkdir(parents=True, exist_ok=True)
    script = example.before + "\n"
    if not prepare.is_file() or prepare.read_text() != script:
        prepare.write_text(script)
    shell = f"docs-shell.sh {example.page} {prepare.relative_to(EPISODES)}"
    return shell, [prepare, RECORDINGS / "docs-shell.sh", RECORDINGS / "terminal.fish", *setup_scripts(example)]


def recording(example: Example, beside: bool = False) -> Path:
    """A documentation example in its docs shell. Beside a diagram, it
    has half the width, and a name of its own."""
    name = f"{example.name}-beside" if beside else example.name
    shell, dependencies = docs_shell(example)
    return record(name, tape(name, example.body, shell, beside=beside), example.body, dependencies)


def live_recording(name: str, code: str, setup: str = "") -> Path:
    """A talk's live-demo commands, one per line, run in an empty folder
    with the network, after the setup's, which the recording doesn't show:
    their output may change, so a recording keeps the output of the day
    the commands last changed."""
    body = "\n".join(f"$ {line}" for line in code.strip().splitlines())
    hidden = "\n".join(f"$ {line}" for line in setup.strip().splitlines())
    return record(name, tape(name, body, "live-shell.sh", hidden), hidden + body,
                  [RECORDINGS / "live-shell.sh", RECORDINGS / "terminal.fish"])


def record(name: str, content: str, source: str, dependencies: list[Path]) -> Path:
    fingerprint = hashlib.sha256(content.encode() + source.encode() +
                                 b"".join(path.read_bytes() for path in dependencies)).hexdigest()
    video = RECORDINGS / f"{name}.mp4"
    stamp = RECORDINGS / f"{name}.sha256"
    tape_file = RECORDINGS / f"{name}.tape"
    if not tape_file.is_file() or tape_file.read_text() != content:
        tape_file.write_text(content)
    output = EPISODES / "media" / "recordings" / name
    output.mkdir(parents=True, exist_ok=True)
    # A talk watcher and terminal-record may record the same example at
    # once: the second waits for the first, then finds its video current.
    with (output / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if video.is_file() and stamp.is_file() and stamp.read_text().strip() == fingerprint:
            return video
        return render(name, content, fingerprint, output)


def render(name: str, content: str, fingerprint: str, output: Path) -> Path:
    video = RECORDINGS / f"{name}.mp4"
    print(f"Recording {name}…", flush=True)
    # Keep the last working recording if VHS fails partway through encoding.
    pending = output / f"{name}.mp4"
    pending_tape = output / f"{name}.tape"
    pending_tape.write_text(content.replace(f"Output talks/recordings/{name}.mp4", f"Output {json.dumps(str(pending))}", 1))
    subprocess.run(["vhs", str(pending_tape)], cwd=EPISODES, check=True)
    if not pending.is_file() or not pending.stat().st_size:
        raise RuntimeError(f"VHS produced no recording for {name}")
    pending.replace(video)
    (RECORDINGS / f"{name}.sha256").write_text(fingerprint + "\n")
    return video


def talk_recordings() -> list[Path]:
    """Records every talk's examples and live demos, and removes the
    recordings no talk shows any more."""
    from talk import talk_blocks

    videos = []
    for plan in sorted((EPISODES / "talks").glob("*.toml")):
        languages = tomllib.loads(plan.read_text())["title"]
        for lang in languages:
            videos += [block.video for block in talk_blocks(plan, lang) if block.video]
    kept = {video.stem for video in videos} | {"terminal"}
    for path in RECORDINGS.iterdir():
        stem = path.name.split(".", 1)[0]
        if path.suffix in (".mp4", ".cast", ".sha256", ".tape") and stem not in kept:
            path.unlink()
    return sorted(set(videos))


if __name__ == "__main__":
    for video in talk_recordings():
        print(video)
