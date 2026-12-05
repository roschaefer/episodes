from pathlib import Path

import pytest

from post import GIT_SPLICE
import json

from PIL import Image

from episode import Block, content_area
from talk import deck, live, talk_blocks

EPISODE = f"""---
title: "Splicing"
question: "A better name?"
docs: {GIT_SPLICE}/docs/07-design/01-name.md
---

The intro.

## Example

An explanation.

```text
git splice
```

The command.
"""

TALK = """
author = "Robert Schäfer"

[title]
en = "git-splice"

[[part]]
episode = "04-splicing"
minutes = 2

[[part]]
title = { en = "Package managers", de = "Paketmanager" }
code = "npm install"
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
    assert blocks[0].author == "Robert Schäfer"
    assert (blocks[-1].kind, blocks[-1].content) == ("docs", "git-splice\nQuestions?\ngit-splice.roschaefer.de")


def test_an_episode_in_a_talk_shows_code_with_its_intro_as_notes(tmp_path):
    blocks = talk_blocks(talk(tmp_path), "en", tmp_path)
    assert (blocks[1].kind, blocks[1].content, blocks[1].heading) == ("code", "git splice", "Example")
    assert [block.kind for block in blocks] == ["title", "code", "code", "docs"]
    assert not any("comments" in block.content for block in blocks)


def test_a_live_demo_shows_commands_under_its_title(tmp_path):
    blocks = talk_blocks(talk(tmp_path), "en", tmp_path)
    assert (blocks[2].kind, blocks[2].content, blocks[2].heading) == ("code", "npm install", "Package managers")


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
    assert [slide["image"] for slide in slides] == ["01.png", "02.png", "03.png", "04.png"]
    assert (tmp_path / "deck" / "04.png").read_bytes() == b"png"
    assert slides[1]["notes"] == ["The intro.", "An explanation.", "The command."]
    assert slides[2]["notes"] == ["reference versus containment"]
    for asset in ["LICENSE", "dist/reset.css", "dist/reveal.css", "dist/reveal.js", "dist/plugin/notes.js"]:
        assert (index.parent / "reveal.js" / asset).is_file()


def test_notes_cannot_end_the_decks_script_early(tmp_path):
    image = tmp_path / "still.png"
    image.write_bytes(b"png")
    index = deck([Block("title", "x", ["a </script> in the notes"])], [image], tmp_path / "deck", "a <b> title", "en")
    page = index.read_text()
    assert page.count("</script>") == 4
    assert "<title>a &lt;b&gt; title</title>" in page
    assert deck_data(index)["slides"][0]["notes"] == ["a </script> in the notes"]


def test_trailing_notes_stay_with_the_last_visual_without_changing_video_blocks():
    blocks = [Block("title", "Intro", ["Introduction"]),
              Block("image", "diagram.svg", ["Diagram"], heading="Existing"),
              Block("heading", "Conclusion", ["Conclusion"]),
              Block("question", "Comments?", ["Leave a comment"])]
    slides = live(blocks)
    assert len(slides) == 1
    assert slides[0].heading == "Existing"
    assert slides[0].narration == ["Introduction", "Diagram", "Conclusion"]
    assert blocks[1].narration == ["Diagram"]


def test_headings_between_visuals_introduce_the_next_visual():
    slides = live([Block("code", "first", ["First"]),
                   Block("heading", "Next example", ["Transition"]),
                   Block("image", "second.svg", ["Second"])])
    assert slides[0].narration == ["First"]
    assert slides[1].heading == "Next example"
    assert slides[1].narration == ["Transition", "Second"]


def test_a_part_without_visual_content_adds_no_title_only_slide(tmp_path):
    path = talk(tmp_path)
    path.write_text(path.read_text().replace('code = "npm install"', ''))
    assert [block.kind for block in talk_blocks(path, "en", tmp_path)] == ["title", "code", "docs"]


def test_a_recording_replaces_only_the_matching_code_slide_and_is_bundled(tmp_path):
    path = talk(tmp_path)
    video = tmp_path / "example.mp4"
    video.write_bytes(b"video")
    path.write_text(path.read_text().replace('minutes = 2',
        'minutes = 2\n[[part.recording]]\ncode = "git splice"\nvideo = "example.mp4"', 1))
    blocks = talk_blocks(path, "en", tmp_path)
    assert blocks[1].video == video
    assert blocks[2].video is None
    images = [tmp_path / f"still-{i}.png" for i in range(len(blocks))]
    for image in images:
        Image.new("RGB", (1920, 1080), "white").save(image)
    index = deck(blocks, images, tmp_path / "deck", "git-splice", "en")
    data = deck_data(index)
    slides = data["slides"]
    assert slides[1]["video"] == "02.mp4"
    assert slides[1]["image"] == "02.png"
    assert (index.parent / "02.mp4").read_bytes() == b"video"
    assert "video" not in slides[2]
    assert slides[1]["area"] == list(content_area())


def test_a_recording_with_outdated_commands_fails_instead_of_showing_the_wrong_video(tmp_path):
    import pytest

    path = talk(tmp_path)
    path.write_text(path.read_text().replace('minutes = 2',
        'minutes = 2\n[[part.recording]]\ncode = "old command"\nvideo = "example.mp4"', 1))
    with pytest.raises(ValueError, match="exactly one code block"):
        talk_blocks(path, "en", tmp_path)


def test_a_recorded_live_demo_plays_its_commands_on_the_slide(tmp_path, monkeypatch):
    import talk as talk_module

    path = talk(tmp_path)
    path.write_text(path.read_text() + 'record = "npm-demo"\n')
    calls = []
    monkeypatch.setattr(talk_module, "record_live", lambda name, code, setup, section, said: calls.append((name, code, setup)) or tmp_path / "npm-demo.mp4")
    blocks = talk_blocks(path, "en", tmp_path)
    assert calls == [("npm-demo", "npm install", "")]
    assert blocks[2].video == tmp_path / "npm-demo.mp4"



def test_a_programs_commands_show_those_named_after_gits_and_its_own_in_matching_boxes(tmp_path):
    from episode import LIKE_GIT, OWN, framed

    path = talk(tmp_path)
    path.write_text(path.read_text() + '''
[[part]]
title = "git splice <command>"
about = "how they move the commits"

[part.commands]
like_git = ["status", "log", "diff", "fetch", "pull"]
new = ["rebuild"]
''')
    block = talk_blocks(path, "en", tmp_path)[3]
    assert (block.kind, block.content, block.heading) == ("commands", "status\nlog\ndiff\nfetch\npull\n\nrebuild", "git splice <command>")
    assert block.narration == ["how they move the commits"]
    _, (git, own) = framed(block)
    assert (git[0].get_fill_color().to_hex().lower(), own[0].get_fill_color().to_hex().lower()) == (LIKE_GIT["fill"].lower(), OWN["fill"].lower())
    assert git[0].height == pytest.approx(own[0].height)
    assert git[1][0].get_top()[1] == pytest.approx(own[1][0].get_top()[1])
    assert len(git[1]) == 5 and len(own[1]) == 1


SYNC = """---
title: "Sync"
---

## Before

![Before](before.png)

The names.

## Status

What status says:

```text
git splice status
```

## After

A pull:

![After](after.png)

```text
git splice pull
```

Then:

```text
git splice log
```

A push:

![Pushed](pushed.png)

```text
git splice push
```

Then a bump:

![Bumped](bumped.png)

```text
git splice pull --bump
```
"""


def test_an_episode_can_show_each_code_block_beside_the_diagram_before_it_under_its_sections_heading(tmp_path):
    (tmp_path / "04-splicing").mkdir()
    (tmp_path / "04-splicing" / "en.md").write_text(SYNC)
    for name in ["before.png", "after.png", "pushed.png", "bumped.png"]:
        Image.new("RGB", (40, 30), "white").save(tmp_path / "04-splicing" / name)
    (tmp_path / "talk.toml").write_text('[title]\nen = "t"\n[[part]]\nepisode = "04-splicing"\ndiagram_beside_code = true\n')
    slides = talk_blocks(tmp_path / "talk.toml", "en", tmp_path)[1:-1]
    assert [(Path(slide.content).name, slide.beside.content, slide.heading) for slide in slides] == [
        ("before.png", "git splice status", "Before"),
        ("after.png", "git splice pull", "After"),
        ("after.png", "git splice log", "After"),
        ("pushed.png", "git splice push", "After"),
        ("bumped.png", "git splice pull --bump", "After"),
    ]
    assert slides[0].narration == ["The names.", "What status says:"]
    assert slides[2].narration == ["Then:"]


def test_a_recording_beside_a_diagram_plays_right_of_it_and_gets_more_of_the_width(tmp_path):
    from episode import BESIDE_GAP, DIAGRAM_SHARE, FRAME_WIDTH, config, content_area

    left, top, width, height = content_area()
    right, right_top, part, right_height = content_area(beside=True)
    assert (right_top, right_height) == (top, height)
    assert right + part == pytest.approx(left + width)
    assert part * config.frame_width == pytest.approx((FRAME_WIDTH - BESIDE_GAP) * (1 - DIAGRAM_SHARE))
    assert DIAGRAM_SHARE < 0.5


def test_a_cast_plays_in_the_deck_opened_as_a_file_at_its_recorded_type_size(tmp_path):
    path = talk(tmp_path)
    cast = tmp_path / "example.cast"
    cast.write_text('{"version": 2, "width": 46, "height": 16, "font_size": 26}\n[0.01, "o", "$ "]\n')
    path.write_text(path.read_text().replace('minutes = 2',
        'minutes = 2\n[[part.recording]]\ncode = "git splice"\nvideo = "example.cast"', 1))
    blocks = talk_blocks(path, "en", tmp_path)
    images = [tmp_path / f"still-{i}.svg" for i in range(len(blocks))]
    for image in images:
        image.write_text("<svg/>")
    index = deck(blocks, images, tmp_path / "deck", "git-splice", "en")
    slide = deck_data(index)["slides"][1]
    assert slide["image"] == "02.svg"
    # Opened as a file, the page can't fetch the cast: it carries it.
    assert slide["cast"] == cast.read_text()
    assert slide["font_size"] == 26 / 1920
    for asset in ["asciinema-player.min.js", "asciinema-player.css", "LICENSE", "DejaVuSansMono.ttf"]:
        assert (index.parent / "asciinema-player" / asset).is_file()
