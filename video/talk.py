"""Renders a talk, talks/<talk>.toml, as one PDF of slides: a cover, each
part's code and images with title-card narration in its notes, and a closing slide for
questions. Next to it, the folder <talk>-<lang>/ has the same slides as a
web page, with a presenter view: the slide, the next one, the time, and
what I say over it. See ../README.md.

    talk.py <talk> <lang>
"""

import html
import json
import shutil
import subprocess
import sys
import tomllib
from dataclasses import replace
from pathlib import Path

from episode import EPISODES, Block, content_area, find_episode, parse, shown_code
from post import DOCS_SITE
from recordings import LINE_HEIGHT, live_recording as record_live, padding, recording as record_example, share_beside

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


def translated(text: str | dict, lang: str) -> str:
    """A talk's text in lang: one for every language, or one per language."""
    return text[lang] if isinstance(text, dict) else text


def title(part: dict, lang: str) -> str:
    return translated(part["title"], lang)


def notes(part: dict, lang: str) -> list[str]:
    return [translated(part["about"], lang)] if "about" in part else []


def own_slide(part: dict, lang: str, talk: Path) -> Block:
    """A part's slide that is no episode's: a live demo, a drawn block, a
    table, a diagram next to the talk, or a program's commands."""
    if "image" in part:
        image = (talk.parent / translated(part["image"], lang)).resolve()
        if not image.is_file():
            raise FileNotFoundError(image)
        return Block("image", str(image), notes(part, lang), heading=title(part, lang), centered=part.get("center", False))
    if "table" in part:
        return Block("table", translated(part["table"], lang), notes(part, lang), heading=title(part, lang))
    if "commands" in part:
        listed = part["commands"]
        return Block("commands", "\n".join([*listed["like_git"], "", *listed["new"]]), notes(part, lang), heading=title(part, lang))
    code = translated(part["code"], lang)
    block = Block("code", code, notes(part, lang), heading=title(part, lang), section=title(part, lang))
    if "record" in part:
        block.video = record_live(part["record"], code, part.get("setup", ""), title(part, lang), block.narration)
    return block


def diagram_beside_code(visuals: list[Block]) -> list[Block]:
    """Each code block beside the diagram before it, which stays on the
    left while the code after it changes on the right, under the heading of
    the section it's in. A diagram's own slide joins the code right after
    it, under the diagram's heading; code in a later section of its own
    is under that section's."""
    slides: list[Block] = []
    diagram = None
    section = None
    for block in visuals:
        if block.kind == "image":
            section = block.heading or section
            diagram = block = replace(block, heading=section)
        if block.kind != "code" or diagram is None:
            slides.append(block)
            continue
        if slides and slides[-1] is diagram and not diagram.beside:
            slides.pop()
            narration = diagram.narration + block.narration
            section = diagram.heading or block.heading or section
        else:
            # The diagram already has a slide: code that opens a section
            # of its own is headed by it.
            narration = block.narration
            section = block.heading or diagram.heading or section
        slides.append(replace(diagram, narration=narration, heading=section, beside=block))
    return slides


def starting_at(blocks: list[Block], part: dict, lang: str) -> list[Block]:
    """An episode's blocks from the section `from` names on, for a talk
    that says what comes before it on a slide of its own."""
    if "from" not in part:
        return blocks
    heading = translated(part["from"], lang)
    for number, block in enumerate(blocks):
        # A heading with nothing said over it heads the block after it.
        if heading in ((block.content if block.kind == "heading" else None), block.heading):
            return blocks[number:]
    raise ValueError(f"{part['episode']} has no section {heading!r}")


def talk_blocks(talk: Path, lang: str, episodes: Path = EPISODES) -> list[Block]:
    """The talk's visuals, with notes, optional live-demo commands, and
    a program's commands."""
    plan = tomllib.loads(talk.read_text())
    blocks = [Block("title", plan["title"][lang], author=plan.get("author"), subtitle=plan.get("subtitle", {}).get(lang))]
    for part in plan["part"]:
        if "episode" in part:
            visuals = live(starting_at(parse(find_episode(part["episode"], episodes) / f"{lang}.md"), part, lang))
            if part.get("diagram_beside_code"):
                visuals = diagram_beside_code(visuals)
            for block in visuals:
                if block.example:
                    block.video = record_example(block.example, section=block.section, said=block.narration)
                elif block.beside and block.beside.example:
                    block.share = share_beside(shown_code(block.beside))
                    block.video = record_example(block.beside.example, beside=True, section=block.beside.section, said=block.narration,
                                                 share=block.share)
            for recording in part.get("recording", []):
                matches = [block for block in visuals if block.kind == "code" and block.content == recording["code"].strip()]
                if len(matches) != 1:
                    raise ValueError(f"Recording must match exactly one code block: {recording['code']!r}")
                video = (talk.parent / recording["video"]).resolve()
                if not video.is_file():
                    raise FileNotFoundError(video)
                matches[0].video = video
            blocks += visuals
        elif "commands" in part or "code" in part or "image" in part or "table" in part:
            blocks.append(own_slide(part, lang, talk))
    blocks.append(Block("docs", f"{plan['title'][lang]}\n{QUESTIONS[lang]}\n{DOCS_SITE}"))
    return blocks


TEMPLATE = Path(__file__).with_name("talk.html")
REVEAL = Path(__file__).with_name("vendor") / "reveal.js"
PLAYER = Path(__file__).with_name("vendor") / "asciinema-player"


def deck(blocks: list[Block], images: list[Path], out: Path, title: str, lang: str) -> Path:
    """The slides as a web page in the folder out, with what I say over each as its notes."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(REVEAL, out / "reveal.js")
    shutil.copytree(PLAYER, out / "asciinema-player")
    font = subprocess.run(["fc-match", "-f", "%{file}", "DejaVu Sans Mono"], capture_output=True, text=True, check=True).stdout
    shutil.copyfile(font, out / "asciinema-player" / "DejaVuSansMono.ttf")
    slides = []
    for number, (block, image) in enumerate(zip(blocks, images, strict=True), 1):
        name = f"{number:02}{image.suffix}"
        shutil.copyfile(image, out / name)
        slide = {"image": name, "notes": block.narration}
        if block.video and block.video.suffix == ".cast":
            # In the page, not beside it: opened as a file, the page may
            # play a video file but not fetch a cast's.
            slide["cast"] = block.video.read_text()
            slide["area"] = content_area(bool(block.beside), block.share)
            slide["padding"] = padding() / 1920
            slide["line_height"] = LINE_HEIGHT
            slide["font_size"] = json.loads(slide["cast"].split("\n", 1)[0])["font_size"] / 1920
        elif block.video:
            video_name = f"{number:02}{block.video.suffix}"
            shutil.copyfile(block.video, out / video_name)
            slide["video"] = video_name
            slide["area"] = content_area(bool(block.beside), block.share)
        slides.append(slide)
    # Inside <script>, "</" could end the script early.
    data = json.dumps({"title": title, "slides": slides}, ensure_ascii=False).replace("</", "<\\/")
    page = TEMPLATE.read_text().replace("__LANG__", lang).replace("__TITLE__", html.escape(title)).replace("__DECK__", data)
    (out / "index.html").write_text(page)
    return out / "index.html"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    from slides import render

    name, lang = sys.argv[1], sys.argv[2]
    talk = EPISODES / "talks" / f"{name}.toml"
    if not talk.is_file():
        raise SystemExit(f"No talk {name!r}. Talks: {', '.join(path.stem for path in sorted(talk.parent.glob('*.toml')))}")
    blocks = talk_blocks(talk, lang)
    out = EPISODES / "media" / "talks" / f"{name}-{lang}"
    pdf, images = render(blocks, f"talk-{name}-{lang}", out.with_suffix(".pdf"))
    print(pdf)
    print(deck(blocks, images, out, tomllib.loads(talk.read_text())["title"][lang], lang))
