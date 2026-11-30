from pathlib import Path

import pytest

from episode import parse
from post import EPISODES


@pytest.mark.parametrize("source", sorted(EPISODES.glob("[0-9]*-*/*.md")), ids=lambda path: f"{path.parent.name}/{path.name}")
def test_episode_documentation_and_images_exist(source):
    blocks = parse(source)
    for block in blocks:
        if block.kind == "image":
            assert Path(block.content).is_file(), f"{source}: missing image {block.content}"
