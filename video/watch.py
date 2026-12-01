"""Rebuild a talk or episode's slides when presentation sources change."""

import argparse
import subprocess
import sys
import time
from pathlib import Path


EPISODES = Path(__file__).resolve().parent.parent
SUFFIXES = {".md", ".toml", ".py", ".html", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm", ".tape", ".fish", ".sh"}


def snapshot(roots: list[Path]) -> dict[Path, tuple[int, int]]:
    files = {}
    for root in roots:
        for path in ([root] if root.is_file() else root.rglob("*")):
            if path.suffix.lower() not in SUFFIXES or not path.is_file():
                continue
            try:
                stat = path.stat()
            except FileNotFoundError:
                continue
            files[path] = (stat.st_mtime_ns, stat.st_size)
    return files


def watch(command: list[str], roots: list[Path], interval: float = 0.5) -> None:
    previous = snapshot(roots)
    while True:
        print("Rebuilding…", flush=True)
        result = subprocess.run(command, cwd=EPISODES)
        if result.returncode:
            print("Build failed; waiting for source changes to retry.", flush=True)
        else:
            print("Built; waiting for source changes. Ctrl-C to stop.", flush=True)
        while True:
            time.sleep(interval)
            current = snapshot(roots)
            if current != previous:
                time.sleep(interval)
                previous = snapshot(roots)
                break


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("talk", "slides"))
    parser.add_argument("name")
    parser.add_argument("lang", nargs="?", default="en", choices=("en", "de"))
    parser.add_argument("quality", nargs="?", default="l", choices=("l", "m", "h", "k"))
    args = parser.parse_args()
    roots = [EPISODES / "examples.toml", EPISODES / "video", EPISODES / "talks", EPISODES / "git-splice" / "docs", EPISODES / "git-splice" / "test"]
    roots += [path for path in EPISODES.glob("[0-9]*-*") if path.is_dir()]
    command = [sys.executable, str(EPISODES / "video" / f"{args.target}.py"), args.name, args.lang, args.quality]
    try:
        watch(command, roots)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
