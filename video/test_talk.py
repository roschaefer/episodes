from pathlib import Path

from post import GIT_SPLICE
import json

from episode import Block
from talk import deck, talk_blocks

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


def deck_data(index: Path) -> dict:
    page = index.read_text()
    return json.loads(page.split("const DECK = ", 1)[1].split(";\n", 1)[0])


def test_the_deck_has_each_slide_with_what_i_say_over_it_as_notes(tmp_path):
    blocks = talk_blocks(talk(tmp_path), "en", tmp_path)
    images = []
    for number in range(len(blocks)):
        images.append(tmp_path / f"still-{number}.png")
        images[-1].write_bytes(b"png")
    index = deck(blocks, images, tmp_path / "deck", "git-splice", "en")
    slides = deck_data(index)["slides"]
    assert [slide["image"] for slide in slides] == ["01.png", "02.png", "03.png", "04.png", "05.png"]
    assert (tmp_path / "deck" / "05.png").read_bytes() == b"png"
    assert slides[1]["notes"] == ["The intro."]
    assert slides[3]["notes"] == ["reference versus containment"]


def test_notes_cannot_end_the_decks_script_early(tmp_path):
    image = tmp_path / "still.png"
    image.write_bytes(b"png")
    index = deck([Block("title", "x", ["a </script> in the notes"])], [image], tmp_path / "deck", "a <b> title", "en")
    page = index.read_text()
    assert page.count("</script>") == 1
    assert "<title>a &lt;b&gt; title</title>" in page
    assert deck_data(index)["slides"][0]["notes"] == ["a </script> in the notes"]
