import json
from pathlib import Path

import pytest
from blog import build
from post import EpisodeError

POST = """---
title: "Example"
---

The intro.
"""


SERIES = """id = "example-series"

[title]
en = "Examples"
de = "Beispiele"

[description]
en = "All of them."
de = "Alle."
"""


@pytest.fixture
def site(tmp_path):
    (tmp_path / "episodes").mkdir()
    (tmp_path / "episodes" / "series.toml").write_text(SERIES)
    return tmp_path / "site"


def episode(tmp_path: Path, name: str, text: str = POST, lang: str = "en") -> Path:
    source = tmp_path / "episodes" / name / f"{lang}.md"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(text)
    return source


def built(tmp_path: Path, site: Path):
    outputs, stray = build(tmp_path / "episodes", site / "posts", site / "images", "/blog/episodes", site / "series.json")
    return {path.relative_to(site).as_posix(): content for path, content in outputs.items()}, stray


def test_a_post_takes_its_id_from_the_folder_and_its_place_in_the_series_from_the_folders_order(tmp_path, site):
    episode(tmp_path, "00-first", POST.replace("Example", "First"))
    episode(tmp_path, "02-example")
    outputs, _ = built(tmp_path, site)
    assert outputs["posts/en/example.svx"].decode() == (
        '---\nid: example\nseries: example-series\nseriesOrder: 2\ntitle: "Example"\n---\n\nThe intro.\n'
    )


def test_the_series_is_written_for_the_website(tmp_path, site):
    outputs, _ = built(tmp_path, site)
    assert json.loads(outputs["series.json"]) == {
        "example-series": {
            "id": "example-series",
            "title": {"en": "Examples", "de": "Beispiele"},
            "description": {"en": "All of them.", "de": "Alle."},
        }
    }


@pytest.mark.parametrize("field", ["series: other", "seriesOrder: 3"])
def test_a_series_in_the_frontmatter_is_refused(tmp_path, site, field):
    episode(tmp_path, "02-example", POST.replace("title:", f"{field}\ntitle:"))
    with pytest.raises(EpisodeError, match="drop the series"):
        built(tmp_path, site)


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("Separate histories, shared files", "separate-histories-shared-files"),
        ("Warum es git-splice heißt", "warum-es-git-splice-heisst"),
        ("Die Identität eines Splices", "die-identitaet-eines-splices"),
        ("Jujutsu (jj)", "jujutsu-jj"),
    ],
)
def test_the_slug_is_the_title_written_for_a_url(tmp_path, site, title, slug):
    episode(tmp_path, "02-example", POST.replace('"Example"', f'"{title}"'))
    outputs, _ = built(tmp_path, site)
    assert f"posts/en/{slug}.svx" in outputs


def test_a_pinned_slug_wins_over_the_title(tmp_path, site):
    episode(tmp_path, "02-example", POST.replace("title:", "slug: pinned\ntitle:"))
    outputs, _ = built(tmp_path, site)
    assert "slug" not in outputs["posts/en/pinned.svx"].decode()


def test_an_id_in_the_frontmatter_is_refused(tmp_path, site):
    episode(tmp_path, "02-example", POST.replace("title:", "id: example\ntitle:"))
    with pytest.raises(EpisodeError, match="02-example/en.md: drop the id"):
        built(tmp_path, site)


def test_a_published_episode_without_a_pinned_slug_is_refused(tmp_path, site):
    episode(tmp_path, "02-example", POST.replace("title:", 'publishedAt: 2026-10-01\nquestion: "Have you?"\ntitle:'))
    with pytest.raises(EpisodeError, match="pins its slug"):
        built(tmp_path, site)


def test_a_published_episode_without_a_question_is_refused(tmp_path, site):
    episode(tmp_path, "02-example", POST.replace("title:", "publishedAt: 2026-10-01\nslug: example\ntitle:"))
    with pytest.raises(EpisodeError, match="ends with a question"):
        built(tmp_path, site)


def test_the_post_ends_asking_the_reader_its_question(tmp_path, site):
    episode(tmp_path, "02-example", POST.replace("title:", 'question: "Have you?"\ntitle:'), lang="de")
    outputs, _ = built(tmp_path, site)
    assert outputs["posts/de/example.svx"].decode().endswith("The intro.\n\n**Have you?** Schreibt es mir in die Kommentare.\n")


def test_the_post_links_to_its_docs_chapter_and_says_whether_its_commands_are_tested(tmp_path, site, monkeypatch):
    chapters = tmp_path / "episodes" / "git-splice" / "test"
    chapters.mkdir(parents=True)
    (chapters / "README.md").write_text("# Tests\n\n```scrut\n$ true\n```\n")
    (chapters / "plain.md").write_text("# Plain\n")
    monkeypatch.setattr("post.GIT_SPLICE", tmp_path / "episodes" / "git-splice")
    episode(tmp_path, "02-tested", POST.replace("Example", "Tested").replace("title:", "docs: ../git-splice/test/README.md\ntitle:"))
    episode(tmp_path, "03-plain", POST.replace("Example", "Plain").replace("title:", "docs: ../git-splice/test/plain.md\ntitle:"))
    outputs, _ = built(tmp_path, site)
    assert outputs["posts/en/tested.svx"].decode().endswith(
        "\nMore in the git-splice docs, where every command is tested: [Tests](https://git-splice.roschaefer.de/test/).\n"
    )
    assert outputs["posts/en/plain.svx"].decode().endswith(
        "\nMore in the git-splice docs: [Plain](https://git-splice.roschaefer.de/test/plain/).\n"
    )


def test_the_docs_link_drops_the_numbers_that_order_the_docs_files_as_the_docs_site_does(tmp_path, site, monkeypatch):
    chapter = tmp_path / "episodes" / "git-splice" / "docs" / "05-comparisons" / "01-git" / "01-git-submodule.md"
    chapter.parent.mkdir(parents=True)
    chapter.write_text("# Submodules\n")
    monkeypatch.setattr("post.GIT_SPLICE", tmp_path / "episodes" / "git-splice")
    episode(tmp_path, "02-example", POST.replace("title:", "docs: ../git-splice/docs/05-comparisons/01-git/01-git-submodule.md\ntitle:"))
    outputs, _ = built(tmp_path, site)
    assert "(https://git-splice.roschaefer.de/docs/comparisons/git/git-submodule/)" in outputs["posts/en/example.svx"].decode()


def test_docs_outside_git_splice_are_refused(tmp_path, site):
    episode(tmp_path, "02-example", POST.replace("title:", "docs: ../README.md\ntitle:"))
    (tmp_path / "episodes" / "README.md").write_text("# Episodes\n")
    with pytest.raises(EpisodeError, match="docs must be a chapter in git-splice/"):
        built(tmp_path, site)


def test_a_code_blocks_address_line_is_left_out_of_the_post(tmp_path, site):
    episode(tmp_path, "02-example", POST + "\n```console untested\n# example.org/docs\n$ git status\n```\n")
    outputs, _ = built(tmp_path, site)
    assert outputs["posts/en/example.svx"].decode().endswith("\n```console\n$ git status\n```\n")


def test_an_address_line_with_a_title_is_left_out_of_the_post_too(tmp_path, site):
    episode(tmp_path, "02-example", POST + "\n```console untested\n# example.org/docs Die Doku\n$ git status\n```\n")
    outputs, _ = built(tmp_path, site)
    assert outputs["posts/en/example.svx"].decode().endswith("\n```console\n$ git status\n```\n")


def test_images_are_copied_and_their_paths_point_at_the_copies(tmp_path, site):
    source = episode(tmp_path, "02-example", POST + "\n![A diagram](diagram.svg)\n![Elsewhere](https://example.org/x.svg)\n")
    (source.parent / "diagram.svg").write_text("<svg/>")
    outputs, _ = built(tmp_path, site)
    assert outputs["images/diagram.svg"] == b"<svg/>"
    assert "\n![A diagram](/blog/episodes/diagram.svg)\n![Elsewhere](https://example.org/x.svg)\n" in outputs["posts/en/example.svx"].decode()


def test_two_images_with_one_name_are_refused(tmp_path, site):
    for name in ("02-one", "03-two"):
        source = episode(tmp_path, name, POST.replace("Example", name) + "\n![A diagram](diagram.svg)\n")
        (source.parent / "diagram.svg").write_text(name)
    with pytest.raises(EpisodeError, match="share the name diagram.svg"):
        built(tmp_path, site)


def test_stale_images_and_posts_of_renamed_or_removed_episodes_go_but_posts_outside_the_series_stay(tmp_path, site):
    episode(tmp_path, "02-example")
    (site / "images").mkdir(parents=True)
    (site / "images" / "gone.svg").write_text("<svg/>")
    (site / "posts" / "en").mkdir(parents=True)
    (site / "posts" / "en" / "old-title.svx").write_text("---\nid: example\nseries: example-series\n---\n")
    (site / "posts" / "en" / "removed.svx").write_text("---\nid: removed\nseries: example-series\n---\n")
    (site / "posts" / "en" / "by-hand.svx").write_text("---\nid: by-hand\nseries: other\n---\n")
    _, stray = built(tmp_path, site)
    assert sorted(path.name for path in stray) == ["gone.svg", "old-title.svx", "removed.svx"]
