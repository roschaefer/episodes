"""Renders an episode's <lang>.md as presentation slides: a PDF with one
page per block of the video, as the video shows it. See ../README.md.

    slides.py <episode> <lang> [l|m|h|k]
"""

import subprocess
import sys
from pathlib import Path

from episode import EPISODES, FRAME_WIDTH, Block, content_area, find_episode, framed, heading, parse
from manim import DOWN, RIGHT, BackgroundRectangle, Scene, Text, config, tempconfig
from PIL import Image, ImageOps

# Set Padding in talks/recordings/terminal.tape, in pixels of a full HD slide.
TERMINAL_PADDING = 20
QUALITY = {"l": "low_quality", "m": "medium_quality", "h": "high_quality", "k": "fourk_quality"}


def slides(episode: Path, lang: str, quality: str = "h") -> Path:
    name = f"{episode.name}-{lang}"
    return pdf(stills(parse(episode / f"{lang}.md"), name, quality), EPISODES / "media" / "slides" / f"{name}.pdf")


def stills(blocks: list[Block], name: str, quality: str = "h") -> list[Path]:
    """Each block as the video shows it, one image each. A recorded block
    shows its heading and the recording's last frame in the content area."""
    images = []
    for number, block in enumerate(blocks, 1):

        class Slide(Scene):
            def construct(self) -> None:
                if not block.video:
                    self.add(framed(block))
                elif block.heading:
                    # Left-aligned with the recording's text, which starts at its padding.
                    self.add(heading(block.heading, left=-FRAME_WIDTH / 2 + TERMINAL_PADDING * config.frame_width / 1920))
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
            image = Path(scene.renderer.file_writer.image_file_path)
        if block.video:
            frame = EPISODES / "media" / "terminal" / f"{name}-{number:02}.png"
            frame.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-1", "-i", str(block.video),
                            "-update", "1", str(frame)], check=True)
            with Image.open(image) as slide, Image.open(frame) as last:
                slide = slide.convert("RGB")
                box = area(slide.size)
                slide.paste(ImageOps.pad(last.convert("RGB"), box[2:], color="white"), box[:2])
                slide.save(image)
        images.append(image)
    return images


def area(size: tuple[int, int]) -> tuple[int, int, int, int]:
    """The content area in pixels of an image of this size: left, top, width, height."""
    left, top, width, height = content_area()
    return round(left * size[0]), round(top * size[1]), round(width * size[0]), round(height * size[1])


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
