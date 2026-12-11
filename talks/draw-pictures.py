#!/usr/bin/env python3
"""Draws the talk's pictures of repositories, folders and files with
GitHub's own icons, Octicons, so viewers see at a glance what's private,
public, a fork, a pull request, a commit or a team's CI. Octicons:
Copyright (c) GitHub Inc., MIT license, https://github.com/primer/octicons.

    python3 talks/draw-pictures.py    # writes each picture into its episode, or git-splice's docs
"""

from pathlib import Path

EPISODES = Path(__file__).resolve().parent.parent
INK, MUTED, BLUE, ORANGE, GREEN = "#081421", "#5d7189", "#0a6b9c", "#E07000", "#1a7f37"
# A highlight is a frame, not a fill: a filled box took contrast from its text and icons.
HIGHLIGHT = 4
FONT = "Roboto Mono, monospace"

ICONS = {
    "git-commit": ["M16.944 11h4.306a.75.75 0 0 1 0 1.5h-4.306a5.001 5.001 0 0 1-9.888 0H2.75a.75.75 0 0 1 0-1.5h4.306a5.001 5.001 0 0 1 9.888 0Zm-1.444.75a3.5 3.5 0 1 0-7 0 3.5 3.5 0 0 0 7 0Z"],
    "file": ["M3 3a2 2 0 0 1 2-2h9.982a2 2 0 0 1 1.414.586l4.018 4.018A2 2 0 0 1 21 7.018V21a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Zm2-.5a.5.5 0 0 0-.5.5v18a.5.5 0 0 0 .5.5h14a.5.5 0 0 0 .5-.5V8.5h-4a2 2 0 0 1-2-2v-4Zm10 0v4a.5.5 0 0 0 .5.5h4a.5.5 0 0 0-.146-.336l-4.018-4.018A.5.5 0 0 0 15 2.5Z"],
    "lock": [
        "M6 9V7.25C6 3.845 8.503 1 12 1s6 2.845 6 6.25V9h.5a2.5 2.5 0 0 1 2.5 2.5v8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 19.5v-8A2.5 2.5 0 0 1 5.5 9Zm-1.5 2.5v8a1 1 0 0 0 1 1h13a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-13a1 1 0 0 0-1 1Zm3-4.25V9h9V7.25c0-2.67-1.922-4.75-4.5-4.75-2.578 0-4.5 2.08-4.5 4.75Z"
    ],
    "eye": [
        "M15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0Z",
        "M12 3.5c3.432 0 6.124 1.534 8.054 3.241 1.926 1.703 3.132 3.61 3.616 4.46a1.6 1.6 0 0 1 0 1.598c-.484.85-1.69 2.757-3.616 4.461-1.929 1.706-4.622 3.24-8.054 3.24-3.432 0-6.124-1.534-8.054-3.24C2.02 15.558.814 13.65.33 12.8a1.6 1.6 0 0 1 0-1.598c.484-.85 1.69-2.757 3.616-4.462C5.875 5.034 8.568 3.5 12 3.5ZM1.633 11.945a.115.115 0 0 0-.017.055c.001.02.006.039.017.056.441.774 1.551 2.527 3.307 4.08C6.691 17.685 9.045 19 12 19c2.955 0 5.31-1.315 7.06-2.864 1.756-1.553 2.866-3.306 3.307-4.08a.111.111 0 0 0 .017-.056.111.111 0 0 0-.017-.056c-.441-.773-1.551-2.527-3.307-4.08C17.309 6.315 14.955 5 12 5 9.045 5 6.69 6.314 4.94 7.865c-1.756 1.552-2.866 3.306-3.307 4.08Z"
    ],
    "repo": [
        "M3 2.75A2.75 2.75 0 0 1 5.75 0h14.5a.75.75 0 0 1 .75.75v20.5a.75.75 0 0 1-.75.75h-6a.75.75 0 0 1 0-1.5h5.25v-4H6A1.5 1.5 0 0 0 4.5 18v.75c0 .716.43 1.334 1.05 1.605a.75.75 0 0 1-.6 1.374A3.251 3.251 0 0 1 3 18.75ZM19.5 1.5H5.75c-.69 0-1.25.56-1.25 1.25v12.651A2.989 2.989 0 0 1 6 15h13.5Z",
        "M7 18.25a.25.25 0 0 1 .25-.25h5a.25.25 0 0 1 .25.25v5.01a.25.25 0 0 1-.397.201l-2.206-1.604a.25.25 0 0 0-.294 0L7.397 23.46a.25.25 0 0 1-.397-.2v-5.01Z"
    ],
    "repo-forked": [
        "M8.75 19.25a3.25 3.25 0 1 1 6.5 0 3.25 3.25 0 0 1-6.5 0ZM15 4.75a3.25 3.25 0 1 1 6.5 0 3.25 3.25 0 0 1-6.5 0Zm-12.5 0a3.25 3.25 0 1 1 6.5 0 3.25 3.25 0 0 1-6.5 0ZM5.75 6.5a1.75 1.75 0 1 0-.001-3.501A1.75 1.75 0 0 0 5.75 6.5ZM12 21a1.75 1.75 0 1 0-.001-3.501A1.75 1.75 0 0 0 12 21Zm6.25-14.5a1.75 1.75 0 1 0-.001-3.501A1.75 1.75 0 0 0 18.25 6.5Z",
        "M6.5 7.75v1A2.25 2.25 0 0 0 8.75 11h6.5a2.25 2.25 0 0 0 2.25-2.25v-1H19v1a3.75 3.75 0 0 1-3.75 3.75h-6.5A3.75 3.75 0 0 1 5 8.75v-1Z",
        "M11.25 16.25v-5h1.5v5h-1.5Z"
    ],
    "git-pull-request": [
        "M16 19.25a3.25 3.25 0 1 1 6.5 0 3.25 3.25 0 0 1-6.5 0Zm-14.5 0a3.25 3.25 0 1 1 6.5 0 3.25 3.25 0 0 1-6.5 0Zm0-14.5a3.25 3.25 0 1 1 6.5 0 3.25 3.25 0 0 1-6.5 0ZM4.75 3a1.75 1.75 0 1 0 .001 3.501A1.75 1.75 0 0 0 4.75 3Zm0 14.5a1.75 1.75 0 1 0 .001 3.501A1.75 1.75 0 0 0 4.75 17.5Zm14.5 0a1.75 1.75 0 1 0 .001 3.501 1.75 1.75 0 0 0-.001-3.501Z",
        "M13.405 1.72a.75.75 0 0 1 0 1.06L12.185 4h4.065A3.75 3.75 0 0 1 20 7.75v8.75a.75.75 0 0 1-1.5 0V7.75a2.25 2.25 0 0 0-2.25-2.25h-4.064l1.22 1.22a.75.75 0 0 1-1.061 1.06l-2.5-2.5a.75.75 0 0 1 0-1.06l2.5-2.5a.75.75 0 0 1 1.06 0ZM4.75 7.25A.75.75 0 0 1 5.5 8v8A.75.75 0 0 1 4 16V8a.75.75 0 0 1 .75-.75Z"
    ],
    "issue-opened": [
        "M12 1c6.075 0 11 4.925 11 11s-4.925 11-11 11S1 18.075 1 12 5.925 1 12 1ZM2.5 12a9.5 9.5 0 0 0 9.5 9.5 9.5 9.5 0 0 0 9.5-9.5A9.5 9.5 0 0 0 12 2.5 9.5 9.5 0 0 0 2.5 12Zm9.5 2a2 2 0 1 1-.001-3.999A2 2 0 0 1 12 14Z"
    ],
    "people": [
        "M3.5 8a5.5 5.5 0 1 1 8.596 4.547 9.005 9.005 0 0 1 5.9 8.18.751.751 0 0 1-1.5.045 7.5 7.5 0 0 0-14.993 0 .75.75 0 0 1-1.499-.044 9.005 9.005 0 0 1 5.9-8.181A5.496 5.496 0 0 1 3.5 8ZM9 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8Zm8.29 4c-.148 0-.292.01-.434.03a.75.75 0 1 1-.212-1.484 4.53 4.53 0 0 1 3.38 8.097 6.69 6.69 0 0 1 3.956 6.107.75.75 0 0 1-1.5 0 5.193 5.193 0 0 0-3.696-4.972l-.534-.16v-1.676l.41-.209A3.03 3.03 0 0 0 17.29 8Z"
    ],
    "organization": [
        "M6.25 12a.75.75 0 0 0 0 1.5h.5a.75.75 0 0 0 0-1.5h-.5ZM5.5 9.25a.75.75 0 0 1 .75-.75h.5a.75.75 0 0 1 0 1.5h-.5a.75.75 0 0 1-.75-.75ZM6.25 5a.75.75 0 0 0 0 1.5h.5a.75.75 0 0 0 0-1.5h-.5ZM9 12.75a.75.75 0 0 1 .75-.75h.5a.75.75 0 0 1 0 1.5h-.5a.75.75 0 0 1-.75-.75Zm.75-4.25a.75.75 0 0 0 0 1.5h.5a.75.75 0 0 0 0-1.5h-.5ZM9 5.75A.75.75 0 0 1 9.75 5h.5a.75.75 0 0 1 0 1.5h-.5A.75.75 0 0 1 9 5.75ZM13.25 12a.75.75 0 0 0 0 1.5h.5a.75.75 0 0 0 0-1.5h-.5Zm-.75-2.75a.75.75 0 0 1 .75-.75h.5a.75.75 0 0 1 0 1.5h-.5a.75.75 0 0 1-.75-.75ZM13.25 5a.75.75 0 0 0 0 1.5h.5a.75.75 0 0 0 0-1.5h-.5Z",
        "M2 20V3a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v17c0 .173-.022.34-.063.5H20a.5.5 0 0 0 .5-.5v-8a.5.5 0 0 0-.2-.4l-.5-.375a.75.75 0 0 1 .9-1.2l.5.375c.504.378.8.97.8 1.6v8a2 2 0 0 1-2 2h-3.562a.767.767 0 0 1-.166-.018c-.089.012-.18.018-.272.018h-3.75a.75.75 0 0 1-.75-.75V19h-3v2.25a.75.75 0 0 1-.75.75H4a2 2 0 0 1-2-2Zm2 .5h3v-2.25a.75.75 0 0 1 .75-.75h4.5a.75.75 0 0 1 .75.75v2.25h3a.5.5 0 0 0 .5-.5V3a.5.5 0 0 0-.5-.5H4a.5.5 0 0 0-.5.5v17a.5.5 0 0 0 .5.5Z"
    ],
    "play": [
        "M9.5 15.584V8.416a.5.5 0 0 1 .77-.42l5.576 3.583a.5.5 0 0 1 0 .842l-5.576 3.584a.5.5 0 0 1-.77-.42Z",
        "M1 12C1 5.925 5.925 1 12 1s11 4.925 11 11-4.925 11-11 11S1 18.075 1 12Zm11-9.5A9.5 9.5 0 0 0 2.5 12a9.5 9.5 0 0 0 9.5 9.5 9.5 9.5 0 0 0 9.5-9.5A9.5 9.5 0 0 0 12 2.5Z"
    ],
    "package": [
        "M12.876.64V.639l8.25 4.763c.541.313.875.89.875 1.515v9.525a1.75 1.75 0 0 1-.875 1.516l-8.25 4.762a1.748 1.748 0 0 1-1.75 0l-8.25-4.763a1.75 1.75 0 0 1-.875-1.515V6.917c0-.625.334-1.202.875-1.515L11.126.64a1.748 1.748 0 0 1 1.75 0Zm-1 1.298L4.251 6.34l7.75 4.474 7.75-4.474-7.625-4.402a.248.248 0 0 0-.25 0Zm.875 19.123 7.625-4.402a.25.25 0 0 0 .125-.216V7.639l-7.75 4.474ZM3.501 7.64v8.803c0 .09.048.172.125.216l7.625 4.402v-8.947Z"
    ],
    "file-directory": [
        "M2 4.75C2 3.784 2.784 3 3.75 3h4.971c.58 0 1.12.286 1.447.765l1.404 2.063c.046.069.124.11.207.11h8.471c.966 0 1.75.783 1.75 1.75V19.25A1.75 1.75 0 0 1 20.25 21H3.75A1.75 1.75 0 0 1 2 19.25Zm1.75-.25a.25.25 0 0 0-.25.25v14.5c0 .138.112.25.25.25h16.5a.25.25 0 0 0 .25-.25V7.687a.25.25 0 0 0-.25-.25h-8.471a1.75 1.75 0 0 1-1.447-.765L8.928 4.61a.252.252 0 0 0-.208-.11Z"
    ]
}


def icon(name: str, x: float, y: float, size: float = 26, colour: str = INK) -> str:
    paths = "".join(f'<path d="{d}"/>' for d in ICONS[name])
    return f'<g transform="translate({x} {y}) scale({size / 24})" fill="{colour}">{paths}</g>'


def text(x: float, y: float, content: str, size: float = 22, colour: str = INK, anchor: str = "start", weight: str = "normal") -> str:
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{colour}" '
            f'text-anchor="{anchor}" font-weight="{weight}" dominant-baseline="central">{content}</text>')


def box(x: float, y: float, w: float, h: float, stroke: str = INK, fill: str = "none", dashed: bool = False, width: float = 2) -> str:
    dash = ' stroke-dasharray="8 6"' if dashed else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{dash}/>'


def badge(x: float, y: float, label: str) -> str:
    """GitHub's visibility label after a repository's name, e.g. Private."""
    w = len(label) * 10.8 + 22
    return (f'<rect x="{x}" y="{y - 14}" width="{w}" height="28" rx="14" fill="none" stroke="{MUTED}" stroke-width="1.5"/>'
            + text(x + w / 2, y, label, size=17, colour=MUTED, anchor="middle"))


def repository(x: float, y: float, w: float, h: float, name: str, kind: str, visibility: str | None = None, highlighted: bool = False) -> str:
    """A repository's frame, its name after its icon in its top line;
    highlighted like the folder it syncs with."""
    frame = box(x, y, w, h, stroke=BLUE, width=HIGHLIGHT) if highlighted else box(x, y, w, h)
    parts = [frame, icon(kind, x + 16, y + 16), text(x + 54, y + 29, name, weight="bold")]
    if visibility:
        parts.append(badge(x + 62 + len(name) * 13.2, y + 29, visibility))
    return "".join(parts)


def folder(x: float, y: float, name: str, highlighted: bool = False, w: float = 0) -> str:
    """A folder in a repository, highlighted as the one this is about."""
    frame = box(x - 10, y - 24, w, 48, stroke=BLUE, width=HIGHLIGHT) if highlighted else ""
    return frame + icon("file-directory", x, y - 13, colour=MUTED) + text(x + 38, y, name)


def file(x: float, y: float, name: str) -> str:
    return icon("file", x, y - 13, colour=MUTED) + text(x + 38, y, name)


def bracket(x: float, top: float, bottom: float, colour: str) -> str:
    """A bracket on the right of rows from top to bottom: they belong together."""
    return (f'<path d="M{x - 12} {top}H{x}V{bottom}H{x - 12}" fill="none" stroke="{colour}" stroke-width="3"/>')


def head(x: float, y: float, dx: float, dy: float) -> str:
    """An arrowhead at x, y pointing along dx, dy: a triangle, since Manim
    draws no SVG markers."""
    length = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / length, dy / length
    back, side = 14, 7
    points = [(x, y), (x - back * ux - side * uy, y - back * uy + side * ux), (x - back * ux + side * uy, y - back * uy - side * ux)]
    return f'<path d="M{points[0][0]:g} {points[0][1]:g}L{points[1][0]:g} {points[1][1]:g}L{points[2][0]:g} {points[2][1]:g}Z" fill="{INK}"/>'


def arrow(x1: float, y1: float, x2: float, y2: float, both: bool = False) -> str:
    line = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="2.5"/>'
    return line + head(x2, y2, x2 - x1, y2 - y1) + (head(x1, y1, x1 - x2, y1 - y2) if both else "")


def svg(width: int, height: int, *parts: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            + "".join(parts) + "</svg>\n")


DRAWINGS = {
    "public-folder-in-a-private-monorepo.svg": svg(
        960, 300,
        repository(10, 10, 420, 280, "monorepo", "lock", "Private"),
        folder(40, 120, "accounting/"),
        folder(40, 210, "tools/", highlighted=True, w=380),
        arrow(432, 210, 588, 210, both=True),
        repository(590, 60, 360, 230, "tools.git", "eye", "Public", highlighted=True),
        icon("issue-opened", 616, 128, colour=GREEN), text(654, 141, "issues"),
        icon("git-pull-request", 616, 178, colour=GREEN), text(654, 191, "pull requests"),
        icon("people", 616, 228, colour=MUTED), text(654, 241, "contributors"),
    ),
    "fix-goes-upstream.svg": svg(
        960, 300,
        repository(10, 10, 290, 280, "monorepo", "repo"),
        folder(40, 120, "app/"),
        folder(40, 210, "vendor/lib/", highlighted=True, w=250),
        arrow(302, 210, 368, 210),
        repository(370, 150, 270, 120, "lib-fork.git", "repo-forked", highlighted=True),
        text(386, 238, "my fork", size=18, colour=MUTED),
        arrow(642, 210, 728, 210),
        icon("git-pull-request", 670, 160, colour=GREEN),
        text(685, 240, "pull", size=16, colour=MUTED, anchor="middle"),
        text(685, 260, "request", size=16, colour=MUTED, anchor="middle"),
        repository(730, 150, 220, 120, "lib.git", "repo"),
        text(746, 238, "not mine", size=18, colour=MUTED),
    ),
    "every-team-its-own-ci.svg": svg(
        960, 330,
        repository(10, 10, 360, 310, "company", "organization"),
        *(folder(40, 120 + 80 * i, f"team-{t}/", highlighted=True, w=320) for i, t in enumerate("abc")),
        *(arrow(372, 120 + 80 * i, 538, 120 + 80 * i, both=True) for i in range(3)),
        *(box(540, 96 + 80 * i, 410, 48, stroke=BLUE, width=HIGHLIGHT) + icon("repo", 556, 107 + 80 * i) + text(594, 120 + 80 * i, f"team-{t}.git")
          + icon("play", 800, 107 + 80 * i, colour=GREEN) + text(836, 120 + 80 * i, "CI")
          for i, t in enumerate("abc")),
    ),
    "a-commit-covers-the-whole-repository.svg": svg(
        960, 320,
        repository(10, 10, 440, 300, "monorepo", "repo"),
        box(30, 76, 400, 214, stroke=ORANGE, dashed=True, width=3),
        icon("git-commit", 46, 248, colour=ORANGE), text(84, 261, "commit", colour=ORANGE),
        folder(50, 120, "accounting/"),
        folder(50, 195, "project/", highlighted=True, w=360),
        arrow(452, 195, 588, 195, both=True),
        repository(590, 145, 360, 100, "project.git", "repo", highlighted=True),
    ),
}

# Docs pages switch to dark mode, slides don't: the docs' copies switch
# colours with light-dark(), as the docs' draw.io drawings do.
DARK = {INK: "#e6edf3", MUTED: "#9198a1", BLUE: "#4493f8", ORANGE: "#f0883e", GREEN: "#3fb950"}


def dark_aware(picture: str) -> str:
    rules = "".join(f'[{attr}="{light}"]{{{attr}:light-dark({light},{dark})}}'
                    for light, dark in DARK.items() for attr in ("fill", "stroke"))
    style = f"<style>svg{{color-scheme:light dark;background-color:light-dark(#ffffff,#121212)}}{rules}</style>"
    opening = picture.index(">") + 1
    return picture[:opening] + style + picture[opening:]


WORKAROUND = {
    # Two repositories, two commits: the monorepo only gets the project's releases.
    "two-repositories-to-maintain.svg": svg(
        960, 320,
        repository(10, 10, 400, 300, "monorepo", "repo"),
        box(30, 76, 360, 214, stroke=ORANGE, dashed=True, width=3),
        icon("git-commit", 46, 248, colour=ORANGE), text(84, 261, "commit", colour=ORANGE),
        folder(50, 120, "app/"),
        box(40, 171, 340, 48, stroke=BLUE, width=HIGHLIGHT),
        icon("package", 50, 182, colour=MUTED), text(88, 195, "project 1.2"),
        arrow(588, 195, 412, 195),
        text(500, 172, "release", size=16, colour=MUTED, anchor="middle"),
        repository(590, 10, 360, 300, "project.git", "repo", highlighted=True),
        box(610, 76, 320, 214, stroke=ORANGE, dashed=True, width=3),
        icon("git-commit", 626, 248, colour=ORANGE), text(664, 261, "commit", colour=ORANGE),
        icon("play", 830, 26, colour=GREEN), text(866, 39, "CI"),
        folder(630, 120, "src/"),
        file(630, 195, "README.md"),
    ),
}

SOLUTION = {
    "fix-goes-upstream-with-git-splice.svg": svg(
        960, 320,
        repository(10, 10, 280, 300, "monorepo", "repo"),
        box(30, 76, 240, 214, stroke=ORANGE, dashed=True, width=3),
        icon("git-commit", 46, 248, colour=ORANGE), text(84, 261, "commit", colour=ORANGE),
        folder(50, 120, "app/"),
        folder(50, 195, "vendor/lib/", highlighted=True, w=210),
        arrow(292, 180, 458, 180), text(375, 160, "git splice push", size=16, colour=MUTED, anchor="middle"),
        arrow(458, 210, 292, 210), text(375, 232, "git splice pull", size=16, colour=MUTED, anchor="middle"),
        repository(460, 135, 240, 120, "lib-fork.git", "repo-forked", highlighted=True),
        text(476, 223, "my fork", size=18, colour=MUTED),
        arrow(702, 195, 778, 195),
        icon("git-pull-request", 728, 145, colour=GREEN),
        text(740, 225, "pull", size=16, colour=MUTED, anchor="middle"),
        text(740, 245, "request", size=16, colour=MUTED, anchor="middle"),
        repository(780, 135, 170, 120, "lib.git", "repo"),
        text(796, 223, "not mine", size=18, colour=MUTED),
    ),
}


def circle(cx: float, cy: float, r: float, colour: str) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{colour}" stroke-width="{HIGHLIGHT}"/>'


BOTH_WORLDS = {
    "en": (["separate", "histories"], ["files in the", "monorepo"]),
    "de": (["getrennte", "Historien"], ["Dateien im", "Monorepo"]),
}


def lines(x: float, y: float, words: list[str], colour: str) -> str:
    """Lines of bold text, centred on x and y."""
    top = y - (len(words) - 1) * 15
    return "".join(text(x, top + 30 * i, word, colour=colour, anchor="middle", weight="bold") for i, word in enumerate(words))


def both_worlds(lang: str, middle: str) -> str:
    """The best of both worlds: one circle has separate histories, the
    other the files in the monorepo, and what has both stands in the
    overlap."""
    histories, files = BOTH_WORLDS[lang]
    return svg(
        960, 480,
        circle(340, 240, 230, BLUE), circle(620, 240, 230, ORANGE),
        lines(215, 240, histories, BLUE),
        lines(745, 240, files, ORANGE),
        text(480, 240, middle, size=26 if middle == "?" else 22, anchor="middle", weight="bold"),
    )


FOLDERS = ["accounting/", "app/", "tools/", "website/"]
PICTURES = {
    "00-motivation": {
        **DRAWINGS,
        "everything-in-one-place.svg": svg(
            480, 420,
            repository(10, 10, 460, 400, "monorepo", "repo"),
            box(30, 76, 420, 314, stroke=ORANGE, dashed=True, width=3),
            *(folder(50, 120 + 62 * i, name) for i, name in enumerate(FOLDERS)),
            icon("git-commit", 46, 348, colour=ORANGE), text(84, 361, "commit", colour=ORANGE),
        ),
    },
    # The problems and their solution open git-splice's README.
    "git-splice/docs/images": {name: dark_aware(picture) for name, picture in {**DRAWINGS, **WORKAROUND, **SOLUTION}.items()
                               if name != "a-commit-covers-the-whole-repository.svg"},
    "talks": {f"both-worlds-git-splice-{lang}.svg": both_worlds(lang, "git-splice") for lang in BOTH_WORLDS},
    "03-lessons-learned": {
        **{f"both-worlds-{lang}.svg": both_worlds(lang, "?") for lang in BOTH_WORLDS},
        "only-the-files-move.svg": svg(
            960, 380,
            repository(10, 90, 330, 220, "a.git", "repo"),
            folder(40, 170, "src/"), file(80, 220, "parse.js"), file(40, 270, "README.md"),
            arrow(342, 185, 478, 185),
            text(410, 160, "copy", size=20, colour=MUTED, anchor="middle"),
            repository(460, 10, 490, 360, "monorepo", "repo"),
            folder(490, 90, "app/"), file(530, 135, "main.js"),
            box(480, 161, 440, 183, stroke=BLUE, width=HIGHLIGHT),
            folder(490, 185, "vendor/a/"),
            folder(530, 230, "src/"), file(570, 275, "parse.js"), file(530, 320, "README.md"),
        ),
    },
}

if __name__ == "__main__":
    for episode, pictures in PICTURES.items():
        for name, picture in pictures.items():
            (EPISODES / episode / name).write_text(picture)
