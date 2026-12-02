"""Renders a talk, talks/<talk>.toml, as one PDF of slides: a cover, each
part's code and images with title-card narration in its notes, and a closing slide for
questions. Next to it, the folder <talk>-<lang>/ has the same slides as a
web page, with a presenter view: the slide, the next one, the time, and
what I say over it. See ../README.md.

    talk.py <talk> <lang> [l|m|h|k]
"""

import html
import json
import shutil
import sys
import tomllib
from dataclasses import replace
from pathlib import Path

from PIL import Image

from episode import EPISODES, Block, content_area, find_episode, parse
from post import DOCS_SITE
from recordings import recording as record_example
from slides import area

QUESTIONS = {"en": "Questions?", "de": "Fragen?"}


def live(blocks: list[Block]) -> list[Block]:
    """Present the visuals with the title cards' narration as speaker notes."""
    visuals = []
    notes = []
    heading = None
    for block in blocks:
        if block.kind == "question":
            continue
        if block.kind in ("title", "heading"):
            notes.extend(block.narration)
            heading = block.content
            continue
        visuals.append(replace(block, narration=notes + block.narration, heading=block.heading or heading))
        notes = []
        heading = None
    if visuals and notes:
        visuals[-1].narration.extend(notes)
    return visuals


def talk_blocks(talk: Path, lang: str, episodes: Path = EPISODES) -> list[Block]:
    """The talk's visuals, with notes and optional live-demo commands."""
    plan = tomllib.loads(talk.read_text())
    blocks = [Block("title", plan["title"][lang], author=plan.get("author"))]
    for part in plan["part"]:
        if "episode" in part:
            visuals = live(parse(find_episode(part["episode"], episodes) / f"{lang}.md"))
            for block in visuals:
                if block.example:
                    block.video = record_example(block.example)
            for recording in part.get("recording", []):
                matches = [block for block in visuals if block.kind == "code" and block.content == recording["code"].strip()]
                if len(matches) != 1:
                    raise ValueError(f"Recording must match exactly one code block: {recording['code']!r}")
                video = (talk.parent / recording["video"]).resolve()
                if not video.is_file():
                    raise FileNotFoundError(video)
                matches[0].video = video
            blocks += visuals
        elif "code" in part:
            title = part["title"]
            if isinstance(title, dict):
                title = title[lang]
            blocks.append(Block("code", part["code"], [part["about"]] if "about" in part else [], heading=title))
    blocks.append(Block("docs", f"{plan['title'][lang]}\n{QUESTIONS[lang]}\n{DOCS_SITE}"))
    return blocks


TEMPLATE = Path(__file__).with_name("talk.html")
REVEAL = Path(__file__).with_name("vendor") / "reveal.js"


def deck(blocks: list[Block], images: list[Path], out: Path, title: str, lang: str) -> Path:
    """The slides as a web page in the folder out, with what I say over each as its notes."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(REVEAL, out / "reveal.js")
    slides = []
    for number, (block, image) in enumerate(zip(blocks, images, strict=True), 1):
        name = f"{number:02}{image.suffix}"
        shutil.copyfile(image, out / name)
        slide = {"image": name, "notes": block.narration}
        if block.video:
            video_name = f"{number:02}{block.video.suffix}"
            shutil.copyfile(block.video, out / video_name)
            slide["video"] = video_name
            # Until it plays, the video shows the still's content area, its last frame.
            with Image.open(image) as still:
                left, top, width, height = area(still.size)
                still.crop((left, top, left + width, top + height)).save(out / f"{number:02}-poster.png")
            slide["poster"] = f"{number:02}-poster.png"
        slides.append(slide)
    # Inside <script>, "</" could end the script early.
    data = json.dumps({"title": title, "area": content_area(), "slides": slides}, ensure_ascii=False).replace("</", "<\\/")
    page = TEMPLATE.read_text().replace("__LANG__", lang).replace("__TITLE__", html.escape(title)).replace("__DECK__", data)
    (out / "index.html").write_text(page)
    return out / "index.html"


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    from slides import pdf, stills

    name, lang = sys.argv[1], sys.argv[2]
    talk = EPISODES / "talks" / f"{name}.toml"
    if not talk.is_file():
        raise SystemExit(f"No talk {name!r}. Talks: {', '.join(path.stem for path in sorted(talk.parent.glob('*.toml')))}")
    blocks = talk_blocks(talk, lang)
    images = stills(blocks, f"talk-{name}-{lang}", *sys.argv[3:])
    out = EPISODES / "media" / "talks" / f"{name}-{lang}"
    print(pdf(images, out.with_suffix(".pdf")))
    print(deck(blocks, images, out, tomllib.loads(talk.read_text())["title"][lang], lang))
