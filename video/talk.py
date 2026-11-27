"""Renders a talk, talks/<talk>.toml, as one PDF of slides: a cover, each
part's episode as `just slides` shows it, and a closing slide for
questions. What I say over each slide goes into <talk>-<lang>.pdfpc next
to it, the speaker notes pdfpc shows on the presenter screen. See
../README.md.

    talk.py <talk> <lang> [l|m|h|k]
"""

import json
import sys
import tomllib
from pathlib import Path

from episode import EPISODES, Block, find_episode, parse
from post import DOCS_SITE

QUESTIONS = {"en": "Questions?", "de": "Fragen?"}


def live(blocks: list[Block]) -> list[Block]:
    """An episode's blocks for a room, not a video: no question for the
    comments below, but still the docs to read on."""
    shown = []
    for block in blocks:
        if block.kind == "question":
            continue
        if block.kind == "closing":
            block = Block("docs", "\n".join(block.content.split("\n")[2:]), block.narration)
        shown.append(block)
    return shown


def talk_blocks(talk: Path, lang: str, episodes: Path = EPISODES) -> list[Block]:
    """The talk's slides: a part without an episode yet shows its title."""
    plan = tomllib.loads(talk.read_text())
    blocks = [Block("title", plan["title"][lang])]
    for part in plan["part"]:
        if "episode" in part:
            blocks += live(parse(find_episode(part["episode"], episodes) / f"{lang}.md"))
        else:
            blocks.append(Block("title", part["title"], [part["about"]] if "about" in part else []))
    blocks.append(Block("docs", f"{plan['title'][lang]}\n{QUESTIONS[lang]}\n{DOCS_SITE}"))
    return blocks


def pdfpc(blocks: list[Block]) -> str:
    """The speaker notes for pdfpc: each slide's narration, a paragraph each."""
    pages = [{"idx": index, "label": str(index + 1), "overlay": 0, "note": "\n\n".join(block.narration)} for index, block in enumerate(blocks)]
    return json.dumps({"pdfpcFormat": 2, "disableMarkdown": False, "pages": pages}, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    from slides import pdf

    name, lang = sys.argv[1], sys.argv[2]
    talk = EPISODES / "talks" / f"{name}.toml"
    if not talk.is_file():
        raise SystemExit(f"No talk {name!r}. Talks: {', '.join(path.stem for path in sorted(talk.parent.glob('*.toml')))}")
    blocks = talk_blocks(talk, lang)
    out = pdf(blocks, EPISODES / "media" / "talks" / f"{name}-{lang}.pdf", f"talk-{name}-{lang}", *sys.argv[3:])
    out.with_suffix(".pdfpc").write_text(pdfpc(blocks))
    print(out)
