"""Named, tested documentation examples shared by posts, slides and recordings."""

import re
import tomllib
from pathlib import Path

from post import EPISODES, EpisodeError

REFERENCE = re.compile(r"^<!-- example: ([a-z0-9-]+) -->$", re.MULTILINE)


def example_config(name: str, root: Path = EPISODES) -> dict:
    entries = tomllib.loads((root / "examples.toml").read_text())
    if name not in entries:
        raise EpisodeError(f"unknown example: {name}")
    return entries[name]


def scrut_example(name: str, root: Path = EPISODES) -> str:
    source = (root / example_config(name, root)["source"]).resolve()
    if not source.is_relative_to((root / "git-splice" / "docs").resolve()):
        raise EpisodeError(f"example {name} must come from git-splice/docs")
    regions = re.findall(rf"^<!-- example: {re.escape(name)} -->\n(.*?)^<!-- /example -->$",
                         source.read_text(), re.MULTILINE | re.DOTALL)
    if len(regions) != 1:
        raise EpisodeError(f"example {name} needs exactly one marked region in {source}")
    region = regions[0].strip()
    fences = re.compile(r"```scrut\n(.*?)\n```", re.DOTALL)
    if not fences.findall(region) or fences.sub("", region).strip():
        raise EpisodeError(f"example {name} must contain only scrut blocks")
    return region


def example(name: str, root: Path = EPISODES) -> str:
    """The example as a console shows it: scrut's expected exit codes, like
    [128], are for the test, not the reader."""
    body = "\n".join(re.findall(r"```scrut\n(.*?)\n```", scrut_example(name, root), re.DOTALL))
    return "\n".join(line for line in body.splitlines() if not re.fullmatch(r"\[\d+\]", line))


def expand_examples(text: str, *, metadata: bool = False, root: Path = EPISODES) -> str:
    def expand(match: re.Match) -> str:
        name = match.group(1)
        language = f"console example={name}" if metadata else "console"
        return f"```{language}\n{example(name, root)}\n```"

    return REFERENCE.sub(expand, text)


def commands(body: str) -> list[str]:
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
    if not result:
        raise EpisodeError("example has no commands")
    return result
