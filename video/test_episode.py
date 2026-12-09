import html
import numpy as np
import json
from pathlib import Path

import pytest
from manim import VMobject, config
from episode import CONTENT_LEFT, FRAME_WIDTH, PADDING, TEXT_LEFT, heading, written, MIN_BLOCK_SECONDS, Block, append_new_take, drawing, framed, shown_code, shown_link, default_stroke_width, find_episode, parse, silent, spoken, still_to_show

POST = """---
slug: example
title: "What goes wrong"
---

The intro, read over the title card.

## A heading

Read over the heading.

```console untested
$ git status --short
 M app/main.txt
```

First paragraph about the output.
Still the first paragraph.

Second paragraph.

![A diagram](../diagram.svg)

Read over the diagram.
"""


def blocks(tmp_path: Path):
    post = tmp_path / "example" / "en.md"
    post.parent.mkdir()
    post.write_text(POST)
    return parse(post)


def test_every_diagram_and_code_block_starts_a_block_under_the_heading_before_it(tmp_path):
    assert [(block.kind, block.heading) for block in blocks(tmp_path)] == [
        ("title", None), ("code", "A heading"), ("image", None)]


def test_the_intro_plays_over_a_title_card_with_the_post_title(tmp_path):
    title = blocks(tmp_path)[0]
    assert title.content == "What goes wrong"
    assert title.narration == ["The intro, read over the title card."]


def test_each_paragraph_up_to_the_next_block_is_one_voiceover(tmp_path):
    code = blocks(tmp_path)[1]
    assert code.content == "$ git status --short\n M app/main.txt"
    assert code.narration == [
        "Read over the heading.",
        "First paragraph about the output. Still the first paragraph.",
        "Second paragraph.",
    ]


def test_a_paragraph_ending_in_a_colon_plays_over_the_block_it_introduces(tmp_path):
    post = tmp_path / "example" / "en.md"
    post.parent.mkdir()
    post.write_text(POST.replace("Second paragraph.", "Second paragraph.\n\nThe diagram shows:"))
    code, image = parse(post)[1:]
    assert code.narration[-1] == "Second paragraph."
    assert image.narration == ["The diagram shows:", "Read over the diagram."]


def test_a_colon_introduces_only_the_next_block(tmp_path):
    post = tmp_path / "example" / "en.md"
    post.parent.mkdir()
    post.write_text(POST.replace("Read over the heading.", "Read over the heading.\n\nThe output:\n\nIt changed."))
    code, image = parse(post)[1:]
    assert code.narration[:4] == ["Read over the heading.", "The output:", "It changed.", "First paragraph about the output. Still the first paragraph."]
    assert image.narration == ["Read over the diagram."]


def test_a_block_introduced_by_a_colon_keeps_it_when_the_next_block_follows_directly(tmp_path):
    post = tmp_path / "example" / "en.md"
    post.parent.mkdir()
    post.write_text(POST.replace("Read over the heading.", "The output:").replace(
        "First paragraph about the output.\nStill the first paragraph.\n\nSecond paragraph.\n", ""))
    code, image = parse(post)[1:]
    assert code.narration == ["The output:"]
    assert code.heading == "A heading"
    assert image.narration == ["Read over the diagram."]


def test_diagram_paths_are_relative_to_the_post(tmp_path):
    assert blocks(tmp_path)[2].content == str(tmp_path / "diagram.svg")


def test_the_video_ends_asking_the_viewer_its_question(tmp_path):
    post = tmp_path / "example" / "en.md"
    post.parent.mkdir()
    post.write_text(POST.replace('title: "What goes wrong"\n', 'title: "What goes wrong"\nquestion: "Have you?"\n'))
    last = parse(post)[-1]
    assert (last.kind, last.content) == ("question", "Have you?\nWrite it in the comments below.")
    assert last.narration == ["Have you? Write it in the comments below."]


def test_the_german_video_asks_in_german(tmp_path):
    post = tmp_path / "example" / "de.md"
    post.parent.mkdir()
    post.write_text(POST.replace('title: "What goes wrong"\n', 'title: "Was schiefgeht"\nquestion: "Habt ihr?"\n'))
    blocks = parse(post)
    assert blocks[0].content == "Was schiefgeht"
    assert blocks[-1].narration == ["Habt ihr? Schreibt es mir in die Kommentare."]


def test_narration_is_read_without_markdown_syntax():
    assert spoken("- `git log` is *empty*, see [the docs](https://example.com)") == (
        "git log is empty, see the docs"
    )


@pytest.mark.parametrize("name", ["01-submodule-problems", "submodule-problems", "01", "1"])
def test_an_episode_is_found_by_folder_name_id_or_number(tmp_path, name):
    for folder in ["01-submodule-problems", "02-subtree-problems"]:
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "en.md").write_text(POST)
    assert find_episode(name, tmp_path) == tmp_path / "01-submodule-problems"


def test_an_unknown_episode_lists_the_known_ones(tmp_path):
    (tmp_path / "01-submodule-problems").mkdir()
    (tmp_path / "01-submodule-problems" / "en.md").write_text(POST)
    with pytest.raises(SystemExit, match="Episodes: 01-submodule-problems"):
        find_episode("submodule-preview", tmp_path)


def test_an_episode_with_a_docs_chapter_shows_its_address_on_the_title_slide_not_a_slide_of_its_own(tmp_path, monkeypatch):
    chapter = tmp_path / "git-splice" / "test" / "chapter.md"
    chapter.parent.mkdir(parents=True)
    chapter.write_text("# `git subtree` compared\n")
    monkeypatch.setattr("post.GIT_SPLICE", tmp_path / "git-splice")
    post = tmp_path / "episodes" / "02-example" / "en.md"
    post.parent.mkdir(parents=True)
    post.write_text(POST.replace("title:", 'docs: ../../git-splice/test/chapter.md\nquestion: "Have you?"\ntitle:'))

    blocks = parse(post)
    assert blocks[0].kind == "title"
    assert shown_link(blocks[0]) == "https://git-splice.roschaefer.de/test/chapter"
    assert "docs" not in [block.kind for block in blocks]
    title, corner = framed(blocks[0])
    assert corner.get_top()[1] < title.get_bottom()[1]


def test_an_episode_ends_on_its_question_alone(tmp_path):
    post = tmp_path / "example" / "en.md"
    post.parent.mkdir()
    post.write_text(POST.replace("title:", 'question: "Have you?"\ntitle:'))

    assert parse(post)[-1] == Block("question", "Have you?\nWrite it in the comments below.", ["Have you? Write it in the comments below."])


def test_a_diagrams_1px_lines_stay_visible():
    svg = '<rect x="1" stroke="#000000"/><rect stroke="#000000" stroke-width="2"/><rect stroke="none"/><path d="M 0 0" fill="#000"/>'
    assert default_stroke_width(svg) == (
        '<rect stroke-width="1" x="1" stroke="#000000"/><rect stroke="#000000" stroke-width="2"/><rect stroke="none"/><path d="M 0 0" fill="#000"/>'
    )


def test_a_diagram_in_a_centred_div_is_centred_on_its_slide_and_the_next_hangs_from_the_left(tmp_path):
    post = tmp_path / "example" / "en.md"
    post.parent.mkdir()
    post.write_text('---\ntitle: "T"\n---\n\n<div align="center">\n\n![A](a.svg)\n\n</div>\n\n![B](b.svg)\n')
    assert [block.centered for block in parse(post) if block.kind == "image"] == [True, False]


def test_a_centred_diagram_narrower_than_the_frame_stands_in_its_middle(tmp_path):
    tall = tmp_path / "tall.svg"
    tall.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><rect width="100" height="100" stroke="#000" fill="none"/></svg>')
    assert framed(Block("image", str(tall), centered=True)).get_center()[0] == pytest.approx(0)
    assert framed(Block("image", str(tall))).get_left()[0] == pytest.approx(CONTENT_LEFT)


@pytest.mark.parametrize("mode", ["RGB", "P", "L"])
def test_a_photo_shows_as_it_is_and_fills_the_width_like_a_diagram(tmp_path, mode):
    from manim import Scene
    from PIL import Image

    photo = tmp_path / "photo.png"
    Image.new(mode, (40, 10)).save(photo)
    slide = framed(Block("image", str(photo)))
    assert slide.width == pytest.approx(12)
    Scene().camera.capture_mobject(slide)


def test_a_take_is_listed_in_the_cache_once_however_often_the_video_renders(tmp_path):
    cache = tmp_path / "cache.json"
    take = {"input_text": "Hi.", "input_data": {"input_text": "Hi.", "service": "recorder"}, "original_audio": "hi.mp3"}
    append_new_take(cache, take)
    append_new_take(cache, take)
    assert [entry["original_audio"] for entry in json.loads(cache.read_text())] == ["hi.mp3"]


def test_the_docs_card_and_a_code_blocks_address_line_link_to_what_they_show():
    assert shown_link(Block("docs", "More\nChapter\ngit-splice.roschaefer.de/x")) == "https://git-splice.roschaefer.de/x"
    assert shown_link(Block("code", "# example.org/docs\ngit clone x")) == "https://example.org/docs"


def test_a_qr_code_names_the_site_and_the_pages_title_for_viewers_to_find_it_there():
    from episode import shown_page
    assert shown_page(Block("code", "# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull/step-by-step\ngit status")) == [
        "git-splice.roschaefer.de", "Scenario: a recursive pull, step by step"]
    assert shown_page(Block("code", "# en.wikipedia.org/wiki/Specification_by_example\nx")) == ["en.wikipedia.org", "Specification by example"]
    assert shown_page(Block("code", "# example.org/docs\nx")) == ["example.org/docs"]


def test_a_title_after_the_address_replaces_the_pages_own_for_a_translated_episode():
    from episode import shown_link, shown_page
    block = Block("code", "# git-splice.roschaefer.de/docs/getting-started/sandbox In einer Sandbox ausprobieren\ngit status")
    assert shown_page(block) == ["git-splice.roschaefer.de", "In einer Sandbox ausprobieren"]
    assert shown_link(block) == "https://git-splice.roschaefer.de/docs/getting-started/sandbox"


def test_a_docs_address_without_a_page_fails_the_build():
    from episode import shown_page
    from post import EpisodeError
    with pytest.raises(EpisodeError, match="nothing in docs/03-concepts for no-such-page"):
        shown_page(Block("code", "# git-splice.roschaefer.de/docs/concepts/no-such-page\nx"))


def test_blocks_without_an_address_for_viewers_have_no_link():
    assert shown_link(Block("code", "git clone https://git.example.com/lib.git")) is None
    assert shown_link(Block("code", "$ git status --short\n# M app/main.txt")) is None
    assert shown_link(Block("heading", "A heading")) is None


@pytest.mark.parametrize("line", ["$ git status", "$ git log --oneline -- vendor/lib/src/parse.txt"])
def test_a_code_block_keeps_its_font_size_short_or_long(line):
    block = Block("code", line)
    assert framed(block).width == pytest.approx(drawing(block).width)


def test_a_code_block_too_wide_for_the_frame_keeps_its_size_and_wraps_between_words(capsys):
    from episode import code_columns
    line = "ok   vendor/pkg-a: recorded f3dbe32 as the synced commit -- the folder already has its files " * 2
    framed(Block("code", line.strip()))
    assert "wrap between words" in capsys.readouterr().err
    short = framed(Block("code", "$ git status"))
    wrapped = framed(Block("code", line.strip()))
    assert wrapped.width <= FRAME_WIDTH
    assert wrapped.height > short.height
    assert code_columns() > 60


def test_a_code_blocks_address_line_is_no_code_but_goes_below_it_by_the_qr_code():
    block = Block("code", "# git-splice.roschaefer.de/docs/getting-started/sandbox\nnix develop -c just sandbox")
    assert shown_code(block) == "nix develop -c just sandbox"
    code, corner = framed(block)
    assert corner.get_top()[1] < code.get_bottom()[1]
    assert corner.get_right()[0] > code.get_right()[0]


def test_a_block_with_nothing_said_over_it_stays_on_screen_for_the_minimum():
    assert still_to_show(1) == MIN_BLOCK_SECONDS - 1
    assert MIN_BLOCK_SECONDS >= 3


def test_a_block_shown_long_enough_already_moves_on_at_once():
    assert still_to_show(MIN_BLOCK_SECONDS + 5) == 0


def test_a_heading_with_nothing_said_over_it_heads_the_block_its_next_paragraph_introduces(tmp_path):
    post = tmp_path / "example" / "en.md"
    post.parent.mkdir()
    post.write_text('---\ntitle: "T"\n---\n\nIntro.\n\n## Just the files\n\nWe copy them:\n\n```text\nmonorepo/\n```\n\nAfter it.\n')
    *_, code = parse(post)
    assert code == Block("code", "monorepo/", ["We copy them:", "After it."], heading="Just the files")
    heading, drawn = framed(code)
    assert heading.get_bottom()[1] > drawn.get_top()[1]


def test_what_is_said_over_a_heading_plays_first_over_the_block_it_heads(tmp_path):
    _, code, _ = blocks(tmp_path)
    assert (code.heading, code.narration[0]) == ("A heading", "Read over the heading.")


def test_a_heading_without_a_diagram_or_code_block_after_it_stands_where_headings_stand(tmp_path):
    alone = framed(Block("heading", "Exp", ["Said over it."]))
    headed, _ = framed(Block("code", "git status", heading="Exp"))
    assert alone.get_top()[1] == pytest.approx(headed.get_top()[1])


@pytest.mark.parametrize("kind, content", [("code", "git status"), ("image", "../diagram.svg")])
def test_code_and_diagrams_without_a_heading_hang_from_the_same_line_as_with_one(tmp_path, kind, content):
    if kind == "image":
        content = str(tmp_path / "diagram.svg")
        (tmp_path / "diagram.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="10"><rect width="40" height="10"/></svg>')
    _, headed = framed(Block("code", "git status", heading="Example"))
    assert framed(Block(kind, content)).get_top()[1] == pytest.approx(headed.get_top()[1])


def test_no_block_of_an_episode_is_silent_but_a_code_block_whose_next_paragraph_introduces_another_is(tmp_path):
    assert silent(blocks(tmp_path)) == []
    post = tmp_path / "silent" / "en.md"
    post.parent.mkdir()
    post.write_text('---\ntitle: "T"\n---\n\nIntro.\n\n```console untested\n$ one\n```\n\nNext:\n\n```console untested\n$ two\n```\n\nDone.\n')
    assert [block.content for block in silent(parse(post))] == ["$ one"]


def test_what_git_prints_is_verbatim_so_only_the_commands_must_be_short():
    code = "$ git clone \\\n    ../origin.git\nfatal: a long message from Git\n$ git status"
    assert written(code) == ["$ git clone \\", "    ../origin.git", "$ git status"]


def test_a_block_that_is_no_console_session_is_all_mine():
    assert written("monorepo/\n└── app/") == ["monorepo/", "└── app/"]


def test_a_docs_card_with_a_long_address_still_fits_the_frame_with_its_qr_code():
    url = "git-splice.roschaefer.de/docs/going-forward/package-managers"
    assert framed(Block("docs", f"More in the git-splice docs\nPackage managers\n{url}")).width <= FRAME_WIDTH


@pytest.mark.parametrize("content", ["git status", "git status\n" * 12, "x" * 200])
def test_content_hangs_from_the_same_line_below_the_heading_whatever_its_size(content):
    _, reference = framed(Block("code", "git status", heading="Example"))
    heading, code = framed(Block("code", content, heading="Example"))
    assert code.get_top()[1] == pytest.approx(reference.get_top()[1])
    assert code.get_top()[1] < heading.get_bottom()[1]
    assert code.get_bottom()[1] >= -3.5


def test_headings_stand_on_the_same_baseline_with_or_without_descenders():
    without, _ = framed(Block("code", "git status", heading="Ex"))
    with_descender, _ = framed(Block("code", "git status", heading="Exp"))
    assert without.get_top()[1] == pytest.approx(with_descender.get_top()[1])


def test_a_heading_is_one_line_its_padding_below_the_frames_top_edge():
    title, code = framed(Block("code", "git status", heading="Exp"))
    assert len(title) == 1
    assert title.get_top()[1] == pytest.approx(4 - PADDING, abs=0.05)
    assert code.get_top()[1] < title.get_bottom()[1]


def test_a_heading_reaching_into_the_right_padding_fails_the_build():
    from post import EpisodeError
    with pytest.raises(EpisodeError, match="shorten it"):
        heading("Exp " * 12, left=CONTENT_LEFT)


def test_a_left_aligned_heading_starts_at_the_given_edge_on_the_centred_baseline():
    centred = heading("Exp")
    title = heading("Exp", left=-6)
    assert title.get_left()[0] == pytest.approx(-6)
    assert title.get_bottom()[1] == pytest.approx(centred.get_bottom()[1])


def test_headings_align_with_the_code_text_below_them():
    title, code = framed(Block("code", "git status", heading="Exp"))
    assert code.get_left()[0] == pytest.approx(CONTENT_LEFT)
    assert title.get_left()[0] == pytest.approx(TEXT_LEFT, abs=0.05)
    assert code[1].get_left()[0] == pytest.approx(TEXT_LEFT, abs=0.05)


def test_a_reference_below_the_content_keeps_the_heading_in_its_fixed_area():
    heading, _ = framed(Block("code", "git status", heading="Example"))
    visual, corner = framed(Block("code", "# git-splice.roschaefer.de/docs/getting-started/sandbox\ngit status", heading="Example"))
    linked_heading, code = visual
    assert linked_heading.get_center()[1] == pytest.approx(heading.get_center()[1])
    assert code.get_top()[1] == pytest.approx(framed(Block("code", "git status", heading="Example"))[1].get_top()[1])
    assert corner.get_top()[1] < code.get_bottom()[1]


def test_code_right_after_a_diagram_with_nothing_said_between_shares_its_slide(tmp_path):
    from PIL import Image

    Image.new("RGB", (40, 30)).save(tmp_path / "rope.png")
    episode = tmp_path / "en.md"
    episode.write_text('---\ntitle: "Splicing"\n---\n\nA splice joins two things:\n\n![Rope](rope.png)\n\n```js\nfiles.splice(1, 1)\n```\n\nThat is what we do.\n\n```text\nlater\n```\n')
    blocks = parse(episode)
    assert [block.kind for block in blocks] == ["title", "image", "code"]
    assert blocks[1].beside.content == "files.splice(1, 1)"
    assert blocks[1].narration == ["A splice joins two things:", "That is what we do."]
    assert blocks[2].beside is None


def test_a_diagram_beside_code_fills_the_width_the_code_leaves_with_tops_aligned(tmp_path):
    from PIL import Image

    Image.new("RGB", (40, 30)).save(tmp_path / "rope.png")
    code = Block("code", 'const files = ["app", "lib", "docs"];')
    slide = framed(Block("image", str(tmp_path / "rope.png"), beside=code))
    image, shown = slide
    assert shown.width == pytest.approx(drawing(code).width)
    assert slide.width <= FRAME_WIDTH + 1e-6
    assert image.get_top()[1] == pytest.approx(shown.get_top()[1])
    assert image.get_left()[0] == pytest.approx(CONTENT_LEFT)


def test_a_sandbox_beside_a_diagram_shows_the_qr_code_of_its_page_instead_of_its_commands(tmp_path):
    from PIL import Image
    from episode import QR_SIZE

    Image.new("RGB", (40, 30)).save(tmp_path / "rope.png")
    sandbox = Block("code", "# git-splice.roschaefer.de/docs/concepts/sync-model\ngit clone https://github.com/roschaefer/git-splice.git\ncd git-splice\nnix develop -c just sandbox 03-concepts/02-sync-model")
    image, (qr, title) = framed(Block("image", str(tmp_path / "rope.png"), beside=sandbox))
    assert qr.height == pytest.approx(QR_SIZE)
    assert [line.original_text for line in title] == ["git-splice.roschaefer.de", "Sync model"]
    assert image.get_right()[0] < title.get_left()[0]


@pytest.mark.parametrize("beside", [True, False])
def test_a_qr_code_sits_in_the_bottom_right_corner_with_its_page_below_in_one_line_where_there_is_room(tmp_path, beside):
    from PIL import Image

    Image.new("RGB", (30, 40)).save(tmp_path / "tree.png")
    address = "# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull/step-by-step"
    code = Block("code", f"{address}\ngit status")
    block = Block("image", str(tmp_path / "tree.png"), beside=code) if beside else code
    _, (qr, title) = framed(block)
    assert [line.original_text for line in title] == ["git-splice.roschaefer.de", "Scenario: a recursive pull, step by step"]
    assert title.get_top()[1] < qr.get_bottom()[1]
    assert title.get_right()[0] == pytest.approx(qr.get_right()[0])
    assert qr.get_right()[0] == pytest.approx(config.frame_width / 2 - 0.6)
    assert title.get_bottom()[1] == pytest.approx(-config.frame_height / 2 + 0.6)


def test_code_too_wide_to_leave_its_diagram_room_fails_the_build_instead_of_flipping_the_diagram(tmp_path):
    from PIL import Image
    from post import EpisodeError

    Image.new("RGB", (40, 30)).save(tmp_path / "rope.png")
    sandbox = Block("code", "nix develop -c just sandbox 09-scenarios/05-nested-splices/05-recursion/01-recursive-pull")
    with pytest.raises(EpisodeError, match="too little room"):
        framed(Block("image", str(tmp_path / "rope.png"), beside=sandbox))


def test_qr_codes_beside_a_diagram_and_in_a_code_slides_corner_have_the_same_size(tmp_path):
    from PIL import Image
    from episode import QR_SIZE

    Image.new("RGB", (40, 30)).save(tmp_path / "rope.png")
    address = "# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull/step-by-step"
    sandbox = Block("code", f"{address}\nnix develop -c just sandbox x")
    _, card = framed(Block("image", str(tmp_path / "rope.png"), beside=sandbox))
    _, corner = framed(Block("code", f"{address}\ngit status"))
    assert card[0].height == pytest.approx(QR_SIZE)
    assert corner[0].height == pytest.approx(QR_SIZE)


def tree_drawing(path, height, legend):
    """A draw.io drawing styled as a splice tree: a row of commits 400
    pixels wide, and below it, if legend, a legend."""
    content = html.escape('<mxCell style="text;tree=1;" />', quote=True)
    shapes = '<rect width="400" height="200" stroke="black" fill="none"/>'
    if legend:
        shapes += f'<rect y="{height - 60}" width="400" height="60" stroke="black" fill="none"/>'
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="400px" height="{height}px" viewBox="0 0 400 {height}" content="{content}">{shapes}</svg>')
    return str(path)


def test_splice_trees_keep_one_size_from_slide_to_slide_with_or_without_a_legend(tmp_path):
    from episode import TREE_PIXEL

    plain = tree_drawing(tmp_path / "plain.svg", 200, legend=False)
    with_legend = tree_drawing(tmp_path / "legend.svg", 300, legend=True)
    code = Block("code", "$ git splice status")
    shown = [framed(Block("image", plain)), framed(Block("image", with_legend)), framed(Block("image", plain, beside=code))[0]]
    assert [diagram.width for diagram in shown] == pytest.approx([400 * TREE_PIXEL] * 3)


def test_a_small_drawing_isnt_blown_up_while_a_large_one_shrinks_to_fit(tmp_path):
    from episode import DRAWING_PIXEL

    def drawing_of(path, width):
        content = html.escape('<mxfile><mxCell style="ellipse;" /></mxfile>', quote=True)
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}px" height="100px" viewBox="0 0 {width} 100" content="{content}"><rect width="{width}" height="100" stroke="black" fill="none"/></svg>')
        return str(path)

    small = framed(Block("image", drawing_of(tmp_path / "small.svg", 300)))
    large = framed(Block("image", drawing_of(tmp_path / "large.svg", 3000)))
    assert small.width == pytest.approx(300 * DRAWING_PIXEL)
    assert large.width <= FRAME_WIDTH


def test_a_markdown_table_is_a_block_of_its_own_and_the_prose_after_it_is_said_over_it(tmp_path):
    episode = tmp_path / "en.md"
    episode.write_text('---\ntitle: "T"\n---\n\n## Both worlds\n\n| | files |\n|---|:---:|\n| wanted | ✓ |\nWhat we want.\n')
    _, table = parse(episode)
    assert (table.kind, table.heading) == ("table", "Both worlds")
    assert table.content == "| | files |\n|---|:---:|\n| wanted | ✓ |"
    assert table.narration == ["What we want."]


def test_a_table_is_drawn_with_its_header_and_rows_ticks_green_and_crosses_red():
    from episode import MARKS, OWN, cell_markup, table_rows

    assert table_rows("| | files |\n|---|:---:|\n| `git subtree` | ✗ |") == [["", "files"], ["`git subtree`", "✗"]]
    assert cell_markup("`a.git` as it *is* now") == '<span font_family="Monospace">a.git</span> as it is now'
    shown = framed(Block("table", "| | files |\n|---|:---:|\n| wanted | ✓ |\n| `git subtree` | ✗ |"))
    colors = {glyph.get_fill_color().to_hex().lower() for glyph in shown.family_members_with_points() if isinstance(glyph, VMobject)}
    assert {MARKS["✓"], MARKS["✗"], OWN["text"]} <= colors
    assert shown.width <= FRAME_WIDTH


def test_a_drawn_block_reads_dark_with_green_ticks_and_red_crosses():
    from episode import DRAWN_TEXT, MARKS

    table = drawing(Block("code", "wanted  ✓  ✗"))
    colors = [glyph.get_fill_color().to_hex().lower() for glyph in table.code_lines[0]]
    assert colors == [DRAWN_TEXT] * 6 + [MARKS["✓"], MARKS["✗"]]


def glyph_colours(shown, line: int, text: str) -> list[tuple[str, str]]:
    """Each non-space character of a drawn line with its colour."""
    chars = [char for char in text if not char.isspace()]
    return list(zip(chars, (glyph.get_fill_color().to_hex().lower() for glyph in shown.code_lines[line])))


def coloured_words(shown, line: int, text: str) -> dict[str, str]:
    """The colour of each word of a drawn line, as long as all its characters share it."""
    pairs, words, start = glyph_colours(shown, line, text), {}, 0
    for word in text.split():
        colours = {colour for _, colour in pairs[start:start + len(word)]}
        if len(colours) == 1:
            words[word] = colours.pop()
        start += len(word)
    return words


def test_a_drawn_session_has_the_colours_of_the_talks_recordings_and_its_output_stays_plain():
    from episode import DRAWN_TEXT, TERMINAL

    text = '$ git commit -q -m "fix" && cd ../x\n[main 5fc3d06] fix'
    shown = drawing(Block("code", text))
    words = coloured_words(shown, 0, text.split("\n")[0])
    assert words == {"$": TERMINAL["normal"], "git": TERMINAL["command"], "commit": TERMINAL["param"],
                     "-q": TERMINAL["option"], "-m": TERMINAL["option"], '"fix"': TERMINAL["quote"],
                     "&&": TERMINAL["normal"], "cd": TERMINAL["command"], "../x": TERMINAL["param"]}
    assert {colour for _, colour in glyph_colours(shown, 1, "[main 5fc3d06] fix")} == {DRAWN_TEXT}


def test_the_drawn_colours_are_the_ones_the_recordings_set_in_fish():
    from episode import TERMINAL

    assert TERMINAL["command"] == "#0a6b9c"
    assert TERMINAL["quote"] == "#247044"


def test_a_continued_command_and_a_command_substitution_are_coloured_as_one_command():
    from episode import TERMINAL

    text = "$ export R=$(git splice rebuild lib) &&\n>   git subtree add \\\n>   --prefix=lib"
    shown = drawing(Block("code", text))
    lines = text.split("\n")
    assert coloured_words(shown, 0, lines[0])["export"] == TERMINAL["command"]
    assert [colour for char, colour in glyph_colours(shown, 0, lines[0]) if char == "g"][0] == TERMINAL["command"]
    assert coloured_words(shown, 1, lines[1])["git"] == TERMINAL["command"]
    assert coloured_words(shown, 1, lines[1])["add"] == TERMINAL["param"]
    assert coloured_words(shown, 2, lines[2])["--prefix=lib"] == TERMINAL["option"]


def test_a_config_file_shows_its_sections_keys_strings_and_comments_apart_without_a_language_label(tmp_path):
    from episode import COMMENT, TERMINAL

    text = '# stays in the monorepo\n[upstream "origin"]\n\turl = git@github.com:x/a.git'
    shown = drawing(Block("code", text, language="ini"))
    assert hasattr(shown, "code_lines")
    assert {colour for _, colour in glyph_colours(shown, 0, "# stays in the monorepo")} == {COMMENT}
    pairs = glyph_colours(shown, 1, '[upstream "origin"]')
    assert pairs[1] == ("u", TERMINAL["command"])
    assert pairs[10] == ("o", TERMINAL["quote"])
    assert coloured_words(shown, 2, "url = git@github.com:x/a.git") == {
        "url": TERMINAL["option"], "=": TERMINAL["normal"], "git@github.com:x/a.git": TERMINAL["normal"]}


def test_code_in_a_programming_language_is_named_above_its_box(tmp_path):
    episode = tmp_path / "en.md"
    episode.write_text('---\ntitle: "Splicing"\n---\n\nIn JavaScript:\n\n```js\nfiles.splice(1, 1)\n```\n\nIn a terminal:\n\n```console untested\n$ git status\n```\n')
    js, console = parse(episode)[1:]
    label, box = drawing(js)
    assert label.text == "JavaScript"
    assert label.get_bottom()[1] > box.get_top()[1]
    assert label.get_right()[0] == pytest.approx(box.get_right()[0])
    assert not isinstance(drawing(console)[0], type(label))


def test_a_dashed_circle_in_a_diagram_stays_dashed_where_manim_draws_only_solid_strokes(tmp_path):
    from manim import SVGMobject
    from episode import plain_svg

    def circle(dashes: str) -> int:
        svg = tmp_path / f"circle{len(dashes)}.svg"
        svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40"><ellipse cx="20" cy="20" rx="18" ry="18" fill="#ffffff" stroke="#000000" stroke-width="2"{dashes}/></svg>')
        return len(SVGMobject(plain_svg(svg)).family_members_with_points()[-1].get_subpaths())

    assert circle(' stroke-dasharray="6 6"') > 5 * circle("")


@pytest.mark.parametrize('section, key', [
    ('git splice push: bottom-up', [1]),
    ('--exec: stopping the recursion', [2]),
    ('Two commits, two pushes', [2]),
    (None, [2]),
])
def test_a_slide_is_about_the_commands_its_heading_names_or_else_the_last(section, key):
    from episode import key_commands
    commands = ['git splice status', 'git splice push --all', "git splice push --all --exec 'test x'"]
    assert key_commands(commands, section) == ([1, 2] if section and section.startswith('git splice push') else key)


def test_without_a_command_in_its_heading_a_slide_is_about_the_one_i_name_over_it():
    from episode import key_commands
    commands = ['git submodule add https://x vendor/lib', 'git commit -m "add lib"']
    assert key_commands(commands, 'Adding a submodule', ['git submodule add puts the other repository in a folder.']) == [0]
    assert key_commands(commands, 'git commit', ['git submodule add puts it there.']) == [1]


def test_a_command_with_its_continuation_lines_is_one_command():
    from episode import key_lines
    code = '$ echo a \\\n>   >file &&\n>   git commit -q\n$ git splice pull --recursive vendor/a\nok   pulled'
    assert key_lines(code, 'Setting up') == {3}
    assert key_lines(code, 'git commit') == {0, 1, 2}


def test_the_key_command_of_a_drawn_block_is_bold_and_the_rest_is_not():
    from episode import code
    content = '$ git splice status\n$ git splice push --all\nok   pushed'
    drawn = framed(Block('code', content, section='git splice push')).code_lines
    regular = code(content).code_lines

    def shape(char):
        return char.points - char.get_center()

    def same(a, b):
        return a.shape == b.shape and np.allclose(a, b)

    assert same(shape(drawn[0][2]), shape(regular[0][2]))
    assert not same(shape(drawn[1][2]), shape(regular[1][2]))
    assert drawn[1].get_left()[0] - drawn[0].get_left()[0] == pytest.approx(regular[1].get_left()[0] - regular[0].get_left()[0], abs=0.05)


def test_a_code_block_beside_a_diagram_knows_its_section_too(tmp_path):
    from episode import parse
    page = tmp_path / 'en.md'
    page.write_text('---\ntitle: "T"\nquestion: "Q?"\n---\n\nSay.\n\n## `git splice push`\n\n![a](a.svg)\n\n```text\n$ git splice push\n```\n')
    image = next(block for block in parse(page) if block.kind == 'image')
    assert image.beside.section == 'git splice push'


def test_heading_preserves_inline_code_for_monospace_rendering(tmp_path):
    post = tmp_path / "en.md"
    post.write_text(POST.replace("## A heading", "## From `e` with `git log`"))
    block = parse(post)[1]
    assert block.heading == "From `e` with `git log`"
    rendered = drawing(Block("heading", block.heading))
    assert rendered.t2f["[5:6]"] == "Monospace"
    assert rendered.t2f["[12:19]"] == "Monospace"


@pytest.mark.parametrize("text", ["`--rejoin` merkt sich zwei Referenzen", "`git log` zeigt Commits", "Prosa"])
def test_monospace_and_prose_headings_share_the_code_text_edge(text):
    title = heading(text, left=TEXT_LEFT)
    assert title.get_left()[0] == pytest.approx(TEXT_LEFT)
    assert title.get_right()[0] <= FRAME_WIDTH / 2 - (TEXT_LEFT - CONTENT_LEFT)

