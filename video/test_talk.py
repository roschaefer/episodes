from pathlib import Path

from post import GIT_SPLICE
import json

from talk import pdfpc, talk_blocks

EPISODE = f"""---
title: "Splicing"
question: "A better name?"
docs: {GIT_SPLICE}/docs/design/name.md
---

The intro.
"""

TALK = """
[title]
en = "git-splice"

[[part]]
episode = "04-splicing"
minutes = 2

[[part]]
title = "Package managers"
about = "reference versus containment"
minutes = 2
"""


def talk(tmp_path: Path) -> Path:
    (tmp_path / "04-splicing").mkdir()
    (tmp_path / "04-splicing" / "en.md").write_text(EPISODE)
    (tmp_path / "talk.toml").write_text(TALK)
    return tmp_path / "talk.toml"


def test_a_talk_opens_on_its_title_and_closes_on_questions_with_the_docs_site(tmp_path):
    blocks = talk_blocks(talk(tmp_path), "en", tmp_path)
    assert (blocks[0].kind, blocks[0].content) == ("title", "git-splice")
    assert (blocks[-1].kind, blocks[-1].content) == ("docs", "git-splice\nQuestions?\nroschaefer.github.io/git-splice")


def test_an_episode_in_a_talk_keeps_its_docs_but_asks_nothing_for_the_comments(tmp_path):
    blocks = talk_blocks(talk(tmp_path), "en", tmp_path)
    assert [block.kind for block in blocks[1:3]] == ["title", "docs"]
    assert blocks[2].content.endswith("roschaefer.github.io/git-splice/docs/design/name")
    assert not any("comments" in block.content for block in blocks)


def test_a_part_without_an_episode_yet_shows_its_title(tmp_path):
    blocks = talk_blocks(talk(tmp_path), "en", tmp_path)
    assert (blocks[3].kind, blocks[3].content) == ("title", "Package managers")


def test_the_speaker_notes_are_what_i_say_over_each_slide(tmp_path):
    pages = json.loads(pdfpc(talk_blocks(talk(tmp_path), "en", tmp_path)))["pages"]
    assert [page["idx"] for page in pages] == list(range(5))
    assert pages[1]["note"] == "The intro."
    assert pages[3]["note"] == "reference versus containment"
