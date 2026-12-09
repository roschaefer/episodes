#!/usr/bin/env python3
"""Writes the talk episodes' copies of the sync model's drawings with
their labels spelled out: HEAD, boundary, rebuild and tracked instead of
the docs' H, B, R and T. Viewers of a talk can't look the letters up, so
the slides say what they stand for; the docs keep their short labels.

Each name gets a label of its own, with its own arrow, instead of the
docs' "T = R", whose "=" viewers took for an operation; the labels of one
commit stand one below the other, as wide as each other, left-aligned,
with room from their neighbours and from the splice's frame.

Run it after the docs' drawings change, in git-splice's drawings shell,
which has draw.io:

    cd ../git-splice && nix develop .#drawings --command python3 ../talks/spell-out-labels.py
"""

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EPISODES = Path(__file__).resolve().parent.parent
TALK_EPISODES = ["03-lessons-learned", "18-the-sync-model"]
DOCS = EPISODES / "git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model"
NAMES = {"H": "HEAD", "B": "boundary", "R": "rebuild", "T": "tracked"}
# Roboto Mono at the labels' 22 px: a character's width and a line's height.
CHARACTER, LINE = 13.2, 27
# Room inside a label around its text, between a label and the splice's
# frame, below the frame's own name, and between neighbours.
PADDING, MARGIN, BELOW_NAME, APART = 12, 24, 36, 14
# The shortest arrow from a label to its commit, and how much longer for
# each further label of a stack, whose arrows then fan out less steeply.
ARROW, FANNED = 30, 30
# Between the labels of one commit.
STACKED = 8


def spelled(label: str) -> str:
    return re.sub(r"\b[HBRT]\b", lambda letter: NAMES[letter.group()], label)


def geometry(cell: str) -> dict[str, float]:
    return {key: float(value) for key, value in re.findall(r'\b(x|y|width|height)="(-?[\d.]+)"', cell.split("<mxGeometry", 1)[1])}


def inside(box: dict[str, float], frame: dict[str, float]) -> bool:
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    return frame["x"] < x < frame["x"] + frame["width"] and frame["y"] < y < frame["y"] + frame["height"]


def overlaps(a: dict[str, float], b: dict[str, float], apart: float) -> bool:
    return (a["x"] < b["x"] + b["width"] + apart and b["x"] < a["x"] + a["width"] + apart
            and a["y"] < b["y"] + b["height"] + apart and b["y"] < a["y"] + a["height"] + apart)


def respelled(diagram: str, name: str) -> str:
    """The diagram with each reference label spelled out, one name per
    line, its box grown on the side away from the commit it points at."""
    cells = {match.group(1): match.group(0) for match in re.finditer(r'<mxCell id="([^"]+)"(?:[^>]*/>|.*?</mxCell>)', diagram, re.S)}
    targets = dict(re.findall(r'<mxCell id="[^"]+" edge="1" parent="1" source="(ref\w+)"[^>]*target="(\w+)"', diagram))
    frame = geometry(cells["lane"]) if "lane" in cells else None
    placed = {key: geometry(cell) for key, cell in cells.items()
              if 'vertex="1"' in cell and 'parent="1"' in cell and key != "lane" and not key.startswith("legend")}
    for key, cell in cells.items():
        if key.startswith("legend") and "value=" in cell:
            diagram = diagram.replace(cell, re.sub(r'value="([^"]*)"', lambda value: f'value="{spelled(value.group(1))}"', cell, count=1))
            continue
        if not key.startswith("ref"):
            continue
        names = spelled(html.unescape(re.search(r'value="([^"]*)"', cell).group(1))).split(" = ")
        box = geometry(cell)
        width = max(map(len, names)) * CHARACTER + 2 * PADDING
        height = box["height"]
        total = len(names) * height + (len(names) - 1) * STACKED
        target = geometry(cells[targets[key]]) if key in targets else box
        arrow = ARROW + FANNED * (len(names) - 1)
        if box["x"] + box["width"] / 2 < target["x"] + target["width"] / 2:
            x = min(box["x"] + box["width"] - (len(names) > 1) * arrow, target["x"] - arrow) - width
        else:
            x = max(box["x"] + (len(names) > 1) * arrow, target["x"] + target["width"] + arrow)
        y = box["y"] + (box["height"] - total) / 2
        if frame and inside(box, frame):
            # The frame grows rather than the labels moving: their arrows keep their length.
            y = max(y, frame["y"] + BELOW_NAME)
            right = x + width + MARGIN - (frame["x"] + frame["width"])
            left = frame["x"] + MARGIN - x
            below = y + total + MARGIN - (frame["y"] + frame["height"])
            frame["width"] += max(right, 0) + max(left, 0)
            frame["x"] -= max(left, 0)
            frame["height"] += max(below, 0)
        side = 1 if x < target["x"] else 0
        found = [match.group(0) for match in re.finditer(rf'<mxCell id="[^"]+" edge="1" parent="1" source="{key}".*?</mxCell>', diagram, re.S)]
        # Each arrow leaves its label from the middle of the side facing the
        # commit, so the arrows of a stack don't graze the labels above.
        edges = [re.sub(r'style="', f'style="exitX={side};exitY=0.5;exitDx=0;exitDy=0;', edge, count=1) for edge in found]
        for old_edge, new_edge in zip(found, edges):
            diagram = diagram.replace(old_edge, new_edge)
        labels, arrows = [], []
        del placed[key]
        for number, name in enumerate(names):
            label_id = key if number == 0 else f"{key}_{number}"
            top = y + number * (height + STACKED)
            placed[label_id] = {"x": x, "y": top, "width": width, "height": height}
            new = re.sub(r'id="[^"]+"', f'id="{label_id}"', cell, count=1)
            new = re.sub(r'value="[^"]*"', f'value="{html.escape(name, quote=True)}"', new, count=1)
            new = re.sub(r'<mxGeometry height="[^"]*" width="[^"]*" x="[^"]*" y="[^"]*"',
                         f'<mxGeometry height="{height:g}" width="{width:g}" x="{x:g}" y="{top:g}"', new, count=1)
            labels.append(new.replace("fontFamily=", f"align=left;spacingLeft={PADDING - 2};fontFamily=", 1))
            arrows += [re.sub(r'id="([^"]+)"', lambda edge: f'id="{edge.group(1)}_{number}"', edge, count=1).replace(f'source="{key}"', f'source="{label_id}"')
                       for edge in edges] if number else []
        diagram = diagram.replace(cell, "\n".join(labels))
        if arrows:
            diagram = diagram.replace(edges[-1], edges[-1] + "\n" + "\n".join(arrows))
    if frame:
        lane = cells["lane"]
        diagram = diagram.replace(lane, re.sub(r'<mxGeometry height="[^"]*" width="[^"]*" x="[^"]*" y="[^"]*"',
                                               f'<mxGeometry height="{frame["height"]:g}" width="{frame["width"]:g}" x="{frame["x"]:g}" y="{frame["y"]:g}"', lane, count=1))
        placed["lane"] = frame
    for key, box in placed.items():
        if key.startswith("ref"):
            for other, neighbour in placed.items():
                if other.split("_")[0] != key.split("_")[0] and other not in (targets.get(key.split("_")[0]), "lane") and overlaps(box, neighbour, APART):
                    print(f"!! {name}: {key} is too close to {other}", file=sys.stderr)
    return diagram


def main() -> None:
    for episode in TALK_EPISODES:
        folder = EPISODES / episode
        used = dict.fromkeys(re.findall(r"\]\(([^/)]+\.drawio\.svg)\)", (folder / "en.md").read_text()))
        sources = [found for name in used if (found := next(DOCS.rglob(name), None))]
        with tempfile.TemporaryDirectory() as tmp:
            given, out = Path(tmp, "in"), Path(tmp, "out")
            given.mkdir()
            out.mkdir()
            for source in sources:
                svg = source.read_text()
                content = re.search(r'content="([^"]*)"', svg).group(1)
                diagram = respelled(html.unescape(content), source.name)
                (given / source.name).write_text(svg.replace(content, html.escape(diagram, quote=True)))
            result = subprocess.run(["drawio", "-x", "-f", "svg", "-e", "-u", "--theme", "auto", "-b", "10", "-o", str(out), str(given)],
                                    check=False, capture_output=True, text=True)
            if result.returncode:
                sys.exit(result.stdout + result.stderr)
            for drawing in sorted(out.glob("*.drawio.svg")):
                shutil.copy(drawing, folder / drawing.name)
                print(f"wrote {episode}/{drawing.name}", file=sys.stderr)


if __name__ == "__main__":
    main()
