"""An episode's console blocks are examples the git-splice docs run as scrut
tests: each must appear in a docs page, as one or more scrut blocks right
after one another, so the commands and output shown are the tested ones.
A console block that no docs page runs says so: ```console untested."""

import hashlib
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from post import EPISODES, EpisodeError

UNTESTED = "console untested"
FENCE = re.compile(r"^```scrut[^\n]*\n(.*?)\n?^```$", re.MULTILINE | re.DOTALL)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
# The code fence of a console block: console, or console untested.
CONSOLE = re.compile(r"^```console( untested)?\n(.*?)\n?^```$", re.MULTILINE | re.DOTALL)


@dataclass(frozen=True)
class Scrut:
    body: str
    # Shown on the page, not inside an HTML comment.
    visible: bool
    # Only blank lines between it and the visible block before it.
    follows: bool


@dataclass(frozen=True)
class Example:
    """Where a console block runs in the docs."""

    # The docs page, relative to the episodes.
    page: str
    body: str
    # The commands of the page's scrut blocks before the example, hidden or
    # not, which bring a sandbox to the example's state, as scrut does.
    before: str

    @property
    def name(self) -> str:
        """Its recordings' name: the page and a hash of what it shows."""
        page = Path(self.page)
        stem = page.parent.name if page.stem == "README" else page.stem
        return f"{stem}-{hashlib.sha256(self.body.encode()).hexdigest()[:8]}"


def shown(body: str) -> str:
    """A scrut block as a console shows it: scrut's expected exit codes,
    like [128], are for the test, not the reader."""
    # split, not splitlines: a block can end on a blank line of output.
    return "\n".join(line for line in body.split("\n") if not re.fullmatch(r"\[\d+\]", line))


def scrut_blocks(text: str) -> list[Scrut]:
    hidden = [match.span() for match in COMMENT.finditer(text)]
    blocks = []
    end = None
    for match in FENCE.finditer(text):
        visible = not any(start <= match.start() < stop for start, stop in hidden)
        follows = visible and bool(blocks) and blocks[-1].visible and not text[end:match.start()].strip()
        blocks.append(Scrut(match.group(1), visible, follows))
        end = match.end()
    return blocks


@cache
def docs_pages(root: Path) -> tuple[tuple[str, tuple[Scrut, ...]], ...]:
    docs = root / "git-splice"
    pages = [docs / "README.md", *sorted((docs / "docs").rglob("*.md"))]
    return tuple((str(page.relative_to(root)), tuple(scrut_blocks(page.read_text()))) for page in pages if page.is_file())


def find_example(body: str, root: Path = EPISODES) -> Example:
    """The first place in the docs that runs body: blocks right after one
    another whose shown text, joined, is body."""
    found = []
    for page, blocks in docs_pages(root):
        for first, block in enumerate(blocks):
            if not block.visible:
                continue
            joined = []
            for last in range(first, len(blocks)):
                if last > first and not blocks[last].follows:
                    break
                joined.append(shown(blocks[last].body))
                if "\n".join(joined) == body:
                    before = "\n".join(command for earlier in blocks[:first] for command in commands(earlier.body, empty=True))
                    found.append(Example(page, body, before))
    if not found:
        raise EpisodeError(f"no docs page runs this console block; mark it ```{UNTESTED} if none should:\n{body}")
    # Where several places run it, any of them tests it; the first records it.
    return found[0]


def check_console(text: str, root: Path = EPISODES) -> str:
    """The text with each console block checked against the docs, and no
    untested marks, which are for the build, not the reader."""
    for match in CONSOLE.finditer(text):
        if not match.group(1):
            find_example(match.group(2), root)
    return text.replace(f"```{UNTESTED}\n", "```console\n")


def commands(body: str, *, empty: bool = False) -> list[str]:
    """The commands to type: each "$ " line with the "> " lines right
    after it. A "> " line after output is output, as in scrut."""
    result = []
    continues = False
    for line in body.splitlines():
        if line.startswith("$ "):
            result.append(line[2:])
            continues = True
        elif line.startswith("> ") and continues:
            result[-1] += "\n" + line[2:]
        elif line.startswith("> ") and not result:
            raise EpisodeError("example continuation without a command")
        else:
            continues = False
    if not result and not empty:
        raise EpisodeError("example has no commands")
    return result
