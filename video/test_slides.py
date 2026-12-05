import re
import subprocess

from episode import Block
from slides import render


def test_slides_draw_text_and_diagrams_as_vectors_that_stay_sharp_at_any_size(tmp_path):
    pdf, svgs = render([Block("code", "$ git splice status", heading="Status")], "test", tmp_path / "slides.pdf", tmp_path)
    assert subprocess.run(["pdfimages", "-list", pdf], capture_output=True, text=True, check=True).stdout.count("\n") == 2
    assert "<image" not in svgs[0].read_text()


def test_slides_keep_manims_colors_on_vector_surfaces(tmp_path):
    pdf, svgs = render([Block("heading", "Blue")], "test", tmp_path / "slides.pdf", tmp_path)
    # The headings' #0a6b9c, not the red Manim's reversal for BGRA pixels would give.
    assert re.search(r"rgb\(3\.\d+%, ?41\.\d+%, ?61\.\d+%\)", svgs[0].read_text())


def test_a_recording_shows_its_last_frame_in_its_own_pixels(tmp_path):
    video = tmp_path / "recording.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=white:s=1756x696:d=1", "-pix_fmt", "yuv420p", video], check=True)
    pdf, _ = render([Block("code", "$ git splice status", heading="Status", video=video)], "test", tmp_path / "slides.pdf", tmp_path)
    images = subprocess.run(["pdfimages", "-list", pdf], capture_output=True, text=True, check=True).stdout.splitlines()[2:]
    assert [line.split()[3:5] for line in images] == [["1756", "696"]]
