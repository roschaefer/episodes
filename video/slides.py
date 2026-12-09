"""Renders an episode's <lang>.md as presentation slides: a PDF with one
page per block of the video, as the video shows it. See ../README.md.

    slides.py <episode> <lang>
"""

import io
import subprocess
import sys
from pathlib import Path

import cairo
import recordings
import numpy as np
from episode import TEXT_LEFT, EPISODES, Block, content_area, find_episode, framed, heading, parse
from manim import DOWN, RIGHT, BackgroundRectangle, Mobject, Scene, Text, tempconfig
from manim.camera.camera import Camera
from PIL import Image

# A widescreen slide, 13.33 by 7.5 inches, in PDF points.
PAGE = (960, 540)


class VectorCamera(Camera):
    """Manim's camera, drawing into a vector surface instead of pixels:
    shapes and text stay shapes, and images keep their own pixels."""

    def __init__(self, ctx: cairo.Context) -> None:
        super().__init__(pixel_width=PAGE[0], pixel_height=PAGE[1])
        self.ctx = ctx
        width, height = PAGE
        ctx.set_matrix(cairo.Matrix(width / self.frame_width, 0, 0, -height / self.frame_height, width / 2, height / 2))

    def get_cairo_context(self, pixel_array: np.ndarray) -> cairo.Context:
        return self.ctx

    def set_cairo_context_color(self, ctx: cairo.Context, rgbas: np.ndarray, vmobject: Mobject) -> "VectorCamera":
        # Manim reverses the colors for its BGRA pixels; vector surfaces take them as they are.
        super().set_cairo_context_color(ctx, rgbas[:, [2, 1, 0, 3]], vmobject)
        return self

    def display_image_mobject(self, image_mobject: Mobject, pixel_array: np.ndarray) -> None:
        image = Image.fromarray(image_mobject.get_pixel_array()).convert("RGBA")
        # Its corners: where the image's top left, top right and bottom left go.
        origin, right, down = (point[:2] for point in image_mobject.points[:3])
        self.ctx.save()
        self.ctx.transform(cairo.Matrix(*(right - origin) / image.width, *(down - origin) / image.height, *origin))
        paint(self.ctx, image)
        self.ctx.restore()


def paint(ctx: cairo.Context, image: Image.Image) -> None:
    """The image at 0, 0, one unit per pixel, in its own pixels."""
    png = io.BytesIO()
    image.save(png, "PNG")
    png.seek(0)
    ctx.set_source_surface(cairo.ImageSurface.create_from_png(png))
    ctx.rectangle(0, 0, image.width, image.height)
    ctx.fill()


def slides(episode: Path, lang: str) -> Path:
    name = f"{episode.name}-{lang}"
    return render(parse(episode / f"{lang}.md"), name, EPISODES / "media" / "slides" / f"{name}.pdf")[0]


def render(blocks: list[Block], name: str, out: Path, stills: Path = EPISODES / "media" / "stills") -> tuple[Path, list[Path]]:
    """Each block as the video shows it: a page each in the PDF at out,
    and an SVG each for the web. A recorded block shows its heading and
    the recording's last frame where it plays: in the content area, or
    beside its diagram."""
    out.parent.mkdir(parents=True, exist_ok=True)
    stills.mkdir(parents=True, exist_ok=True)
    pdf = cairo.PDFSurface(str(out), *PAGE)
    images = []
    for number, block in enumerate(blocks, 1):
        mobjects = slide(block, number)
        frame = last_frame(block.video) if block.video and block.video.suffix != ".cast" else None
        cast = block.video if block.video and block.video.suffix == ".cast" else None
        images.append(stills / f"{name}-{number:02}.svg")
        svg = cairo.SVGSurface(str(images[-1]), *PAGE)
        for surface in (pdf, svg):
            draw(cairo.Context(surface), mobjects, frame, bool(block.beside), cast)
        svg.finish()
        pdf.show_page()
    pdf.finish()
    return out, images


def slide(block: Block, number: int) -> list[Mobject]:
    """What a block's slide shows, numbered at the bottom right."""

    class Slide(Scene):
        def construct(self) -> None:
            if not block.video or block.beside:
                self.add(framed(block))
            elif block.heading:
                self.add(heading(block.heading, left=TEXT_LEFT))
            label = Text(str(number), color="#081421", font_size=20).to_corner(DOWN + RIGHT, buff=0.15)
            self.add(BackgroundRectangle(label, color="#ffffff", fill_opacity=1, buff=0.05), label)

    with tempconfig({"media_dir": str(EPISODES / "media"), "write_to_movie": False, "verbosity": "WARNING"}):
        scene = Slide()
        scene.construct()
        return scene.mobjects


def last_frame(video: Path) -> Image.Image:
    png = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-1", "-i", str(video), "-update", "1", "-c:v", "png", "-f", "image2pipe", "-"],
                         check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")


def draw(ctx: cairo.Context, mobjects: list[Mobject], frame: Image.Image | None, beside: bool, cast: Path | None = None) -> None:
    ctx.set_source_rgb(1, 1, 1)
    ctx.paint()
    if cast:
        recordings.draw(ctx, cast, area(PAGE, beside))
    if frame:
        ctx.save()
        left, top, width, height = area(PAGE, beside)
        scale = min(width / frame.width, height / frame.height)
        ctx.translate(left + (width - frame.width * scale) / 2, top + (height - frame.height * scale) / 2)
        ctx.scale(scale, scale)
        paint(ctx, frame)
        ctx.restore()
    VectorCamera(ctx).capture_mobjects(mobjects)


def area(size: tuple[float, float], beside: bool = False) -> tuple[float, float, float, float]:
    """Where a recording plays, in units of a page of this size: left, top, width, height."""
    left, top, width, height = content_area(beside)
    return left * size[0], top * size[1], width * size[0], height * size[1]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(slides(find_episode(sys.argv[1]), sys.argv[2]))
