"""Renders an episode's <lang>.md as presentation slides: a PDF with one
page per block of the video, as the video shows it. See ../README.md.

    slides.py <episode> <lang> [l|m|h|k]
"""

import sys
from pathlib import Path

from episode import EPISODES, Block, find_episode, framed, parse
from manim import DOWN, RIGHT, BackgroundRectangle, Scene, Text, tempconfig
from PIL import Image

QUALITY = {"l": "low_quality", "m": "medium_quality", "h": "high_quality", "k": "fourk_quality"}


def slides(episode: Path, lang: str, quality: str = "h") -> Path:
    name = f"{episode.name}-{lang}"
    return pdf(stills(parse(episode / f"{lang}.md"), name, quality), EPISODES / "media" / "slides" / f"{name}.pdf")


def stills(blocks: list[Block], name: str, quality: str = "h") -> list[Path]:
    """Each block as the video shows it, one image each."""
    images = []
    for number, block in enumerate(blocks, 1):

        class Slide(Scene):
            def construct(self) -> None:
                self.add(framed(block))
                label = Text(str(number), color="#081421", font_size=20).to_corner(DOWN + RIGHT, buff=0.15)
                self.add(BackgroundRectangle(label, color="#ffffff", fill_opacity=1, buff=0.05), label)

        settings = {
            "quality": QUALITY[quality],
            "save_last_frame": True,
            "write_to_movie": False,
            "media_dir": str(EPISODES / "media"),
            "output_file": f"{name}-{number:02}",
            "verbosity": "WARNING",
            "progress_bar": "none",
        }
        with tempconfig(settings):
            scene = Slide()
            scene.render()
            images.append(Path(scene.renderer.file_writer.image_file_path))
    return images


def pdf(images: list[Path], out: Path) -> Path:
    """The images in a PDF at out, one page each."""
    pages = [Image.open(image).convert("RGB") for image in images]
    out.parent.mkdir(parents=True, exist_ok=True)
    # 144 dpi makes a full HD page 13.33 by 7.5 inches, the size of a widescreen slide.
    pages[0].save(out, save_all=True, append_images=pages[1:], resolution=144 * pages[0].width / 1920)
    return out


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    print(slides(find_episode(sys.argv[1]), sys.argv[2], *sys.argv[3:]))
