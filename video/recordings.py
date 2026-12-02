"""Render the named documentation examples as light, highlighted VHS recordings."""

import hashlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from episode import CODE_INSET, content_area
from manim import config
from examples import commands, example, example_config
from post import EPISODES

RECORDINGS = EPISODES / "talks" / "recordings"


def size() -> tuple[int, int]:
    """The content area of a full HD slide, in even pixels, as video encoders need."""
    _, _, width, height = content_area()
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
            speed = "@1ms" if hidden else ""
            lines.extend([f"Type{speed} `{line}`", "Enter"])
        lines.append("Wait")
        if not hidden:
            lines.append("Sleep 2s")
    return lines


def tape(name: str, body: str | None = None, shell: str | None = None, options: dict | None = None) -> str:
    options = example_config(name) if options is None else options
    settings = (RECORDINGS / "terminal.tape").read_text().rstrip()
    if "font_size" in options:
        settings = re.sub(r"^Set FontSize .*$", f"Set FontSize {options['font_size']}", settings, flags=re.MULTILINE)
    if shell is None:
        shell = f"docs-shell.sh {example_config(name)['source']}"
    width, height = size()
    lines = [f"Output talks/recordings/{name}.mp4", settings, f"Set Width {width}", f"Set Height {height}", f"Set Padding {padding()}",
             "Hide", f"Type@1ms `bash talks/recordings/{shell}`", "Enter", "Wait"]
    for preparation in options.get("prepare", []):
        lines.extend(type_commands(example(preparation), hidden=True))
    lines.extend(["Type@1ms `clear`", "Enter", "Wait", "Show", "Sleep 1s"])
    lines.extend(type_commands(example(name) if body is None else body))
    lines.append("Sleep 2s")
    return "\n".join(lines) + "\n"


SETUP = re.compile(r'^\$ (source "\$TESTDIR/.*(?:\n> .*)*)', re.MULTILINE)
SOURCED = re.compile(r'"\$TESTDIR/([^"]+)"')


def setup(name: str) -> str:
    """The command that builds the repositories of the example's docs
    page: its first `source "$TESTDIR/…"`, with the lines continuing it."""
    page = EPISODES / example_config(name)["source"]
    found = SETUP.search(page.read_text())
    if not found:
        raise ValueError(f"{page} sources no setup script for example {name}")
    return re.sub(r"^> ", "", found.group(1), flags=re.MULTILINE)


def setup_scripts(name: str) -> list[Path]:
    """The scripts the setup command sources, with a setup.sh beside one."""
    page = EPISODES / example_config(name)["source"]
    scripts = [(page.parent / path).resolve() for path in SOURCED.findall(setup(name))]
    helpers = [script.with_name("setup.sh") for script in scripts if script.with_name("setup.sh").is_file()]
    return scripts + helpers


def recording(name: str) -> Path:
    """A documentation example, run in its docs page's sandbox."""
    return record(name, tape(name), setup(name) + example(name),
                  [RECORDINGS / "docs-shell.sh", RECORDINGS / "terminal.fish", *setup_scripts(name)])


def live_recording(name: str, code: str) -> Path:
    """A talk's live-demo commands, one per line, run in an empty folder
    with the network: their output may change, so a recording keeps the
    output of the day the commands last changed."""
    body = "\n".join(f"$ {line}" for line in code.strip().splitlines())
    return record(name, tape(name, body, "live-shell.sh", {}), body,
                  [RECORDINGS / "live-shell.sh", RECORDINGS / "terminal.fish"])


def record(name: str, content: str, source: str, dependencies: list[Path]) -> Path:
    fingerprint = hashlib.sha256(content.encode() + source.encode() +
                                 b"".join(path.read_bytes() for path in dependencies)).hexdigest()
    video = RECORDINGS / f"{name}.mp4"
    stamp = RECORDINGS / f"{name}.sha256"
    tape_file = RECORDINGS / f"{name}.tape"
    if not tape_file.is_file() or tape_file.read_text() != content:
        tape_file.write_text(content)
    if video.is_file() and stamp.is_file() and stamp.read_text().strip() == fingerprint:
        return video
    print(f"Recording {name}…", flush=True)
    # Keep the last working recording if VHS fails partway through encoding.
    output = EPISODES / "media" / "recordings" / name
    output.mkdir(parents=True, exist_ok=True)
    pending = output / f"{name}.mp4"
    pending_tape = output / f"{name}.tape"
    pending_tape.write_text(content.replace(f"Output talks/recordings/{name}.mp4", f"Output {json.dumps(str(pending))}", 1))
    subprocess.run(["vhs", str(pending_tape)], cwd=EPISODES, check=True)
    if not pending.is_file() or not pending.stat().st_size:
        raise RuntimeError(f"VHS produced no recording for {name}")
    pending.replace(video)
    stamp.write_text(fingerprint + "\n")
    return video


if __name__ == "__main__":
    names = sys.argv[1:] or list(tomllib.loads((EPISODES / "examples.toml").read_text()))
    for name in names:
        print(recording(name))
