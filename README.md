# Episodes

Each numbered folder here is one episode of a series about splicing, and
the single source for both its blog post on [roschaefer.de](https://roschaefer.de)
and its video on PeerTube. The post stands on its
own, with text and diagrams; it may link to the video, but embeds nothing.
Each language has its own post and its own video, which I speak myself.

```
episodes/<nn>-<id>/en.md   the English post, and the script for the English video
episodes/<nn>-<id>/de.md   the German post, and the script for the German video
episodes/<nn>-<id>/*.svg   diagrams that belong to this episode only
episodes/series.toml       the series the episodes make: its title and description
episodes/talks/<id>.toml   a live presentation: a selection of episodes, with minutes per part
episodes/git-splice/       git-splice, spliced in: the docs and diagrams the episodes cite
```

`<nn>` is the episode's place in the series, as in the playlist: the
build writes it into the post as `seriesOrder`. To reorder, rename the
folders. `<id>` is the post's `id`, the same in both languages.

The frontmatter is the blog's (see
`roschaefer.de/src/lib/blog/posts.ts`), without `id`, `series` and
`seriesOrder`, which the build adds from the folder name and
`series.toml`, plus optionally `docs`, the chapter of the git-splice
docs the episode goes with, e.g. `../git-splice/docs/05-comparisons/01-git/02-git-subtree.md`.
The post ends with a link to it. The video and the slides show its
address small on the title slide, with its QR code: in the video, a
second after the title, so the platform's thumbnail shows only the
title. The video ends on the question.

The title is neutral: it names the subject and doesn't judge it, e.g.
"Git Submodules", not "What goes wrong with Git submodules". It is the
same everywhere: the post's title, the video's on the platform, and the
title card the video opens with. The post's slug, its file name and
URL, is the title written for a URL ("Warum es git-splice heißt" becomes
`warum-es-git-splice-heisst`). A published episode pins it with `slug`,
so that retitling it keeps its URL; the build refuses one without.

Every episode then ends with `question`, a question that asks the viewer
for technical feedback, e.g. "Have you ever used Git submodules, and what
was your developer experience?" The post and the video add "Write it in
the comments below." The build refuses to publish an episode without one.

The thorough documentation lives in git-splice, in texts and diagrams
its tests check. An episode is a short, easy summary of the essentials,
and points to its chapter for the rest: episode 01 shows the two places
of a submodule a user sees, and only says that there are four more.

An episode and its chapter grow together: when explaining something
shows that the chapter is unclear or missing a step, fix the chapter in
`git-splice/` in the same commit, then `git splice push git-splice`.
`just check` runs the git-splice docs' tests along with the episodes'.

An episode that runs a chapter's commands tells viewers how to run them
too: `just sandbox <page>`, in a clone of git-splice, opens a shell in
the state the page starts from (see `git-splice/docs/01-getting-started/01-sandbox.md`). The
first such episode, 01, explains it.

Images use paths relative to the file, so they render in any Markdown
preview. Diagrams the git-splice docs already test are referenced where
they live, e.g. `../git-splice/docs/05-comparisons/01-git/git-subtree-rejoin.drawio.svg`,
so the post shows what the tests check.

## Branches

`main` is what's published: this folder without the numbered episodes,
until one is. `development` holds every episode, published or not, and
everything is written there, tooling like `video/` or this README too.
`development` is never merged into `main`: that would publish every
draft.

In my monorepo, the branch `studio` tracks `development`, so a plain
`git splice push episodes` or `pull` goes there:

```sh
git splice fetch --branch development --track episodes   # once per clone
```

To have episodes or tooling reviewed, cut a branch from `main`, bring
only those paths over from `development`, and open a draft pull request
to `main`. The review bots then look at nothing else. In a clone of this
repository:

```sh
git switch -c review/submodules origin/main
git restore --source origin/development -- 01-git-submodules
git commit -m "docs(episodes): add Git Submodules"
git push -u origin review/submodules
gh pr create --draft --base main
```

Once the pull request is squash-merged, merge `main` into `development`,
so the next review starts from what's published: in the monorepo,
`git splice pull --branch main episodes` on `studio`, then
`git splice push episodes`.

## Building the blog posts

Each `<lang>.md` becomes a post: `video/blog.py` writes it, with the
frontmatter the website reads and the same ending as the video, into a
website's folders, copies the images it shows, and writes the series
as JSON. Which folders those are is
the website's business: my monorepo has this folder and roschaefer.de
spliced in side by side and passes roschaefer.de's, which is deployed
from its own repository:

```sh
just episodes        # in the monorepo: writes src/content/blog/<lang>/<slug>.svx, static/blog/episodes/ and src/lib/blog/series.json
just episodes-check  # fails if those are out of date
```

Edit the episode here, not the generated `.svx`: the next build overwrites
it. `static/blog/episodes/` belongs to the build, and so does every post
in the episodes' series: the build removes images no episode references
and posts no episode writes any more, e.g. after renaming or removing
an episode. Posts outside the series stay untouched.

## Building the video

Each video comes from the post in its language, `en.md` or `de.md`, with
Manim and manim-voiceover (`video/episode.py`). Each heading, diagram, or
code block becomes a block of the video, and the prose after it, up to
the next block, is what I say over it, one voiceover per paragraph. A
paragraph that ends in a colon introduces the next block, so it plays
over that one: "This command writes to six places:" shows the command
while I say it. The prose before the first block plays over a title card. The two videos
don't share timing: each block lasts as long as I take to say it in that
language, so they are two files, not one with two audio tracks.

The recipes run in this folder (from the monorepo: `just episodes/video <id>`):

```sh
just video <id>              # or its number; English preview, with a computer voice (Piper)
just video <id> de           # the German preview
just video <id> de h         # the same in full HD
just video <id> en l silence # silence as long as reading the text takes
just record <id> de          # record each German paragraph not recorded yet, then render
just slides <id> de          # the German slides, a PDF with one page per block
just talk 30-minutes de      # the German slides of a talk in talks/, one PDF
just talk-serve               # serve generated talks at http://localhost:8000/
just talk-watch 30-minutes de # rebuild the talk's PDF and HTML on source changes
just slides-watch 01 de      # rebuild an episode's PDF on source changes
just video-test              # test how an episode becomes blocks and a post
```

Watch mode builds immediately and watches episode Markdown, images, talk
plans, documentation, and rendering code. It defaults to low quality for
fast previews; append `h` for full HD. Refresh the browser after a rebuild.
Build errors leave the watcher running, ready to retry after an edit.
Stop it with Ctrl-C.

Recordings land in `<nn>-<id>/voiceovers/<lang>/`, named by their text, and
belong in Git. Change a paragraph and only that one needs recording again.
The video and its subtitles (`.srt`) are written to
`media/videos/episode/<quality>/` as `<nn>-<id>-<lang>.mp4`; a preview adds
`-piper` or `-silence`.

The slides for a talk are the video's blocks as stills, as the video shows
them: `just slides <id> <lang>` writes `media/slides/<nn>-<id>-<lang>.pdf`,
at 13.33 by 7.5 inches, the size of a widescreen slide. Slide numbers are
rendered into each image, so they also appear in PDFs and the HTML viewer.

A talk, `talks/<talk>.toml`, has an optional author and a list of parts,
each an episode or a live demo with commands in `code` and a localized
`title`, with its minutes. Parts without visual content add no slide. `just talk <talk> <lang>` writes
`media/talks/<talk>-<lang>.pdf`: a cover with the talk's title, each
episode's slides, and one closing slide for questions. In a room, an
episode's title cards and standalone headings are folded into the next
code example or image, with their narration preserved in the speaker notes.
Closing narration stays with the last visual; questions for the comments
are omitted. The opening cover includes the author; live demos show their commands.
Beside the PDF, `media/talks/<talk>-<lang>/index.html` has the same
slides as a Reveal.js presentation, with all assets bundled for offline use.
Run `just talk-serve` and open `http://localhost:8000/<talk>-<lang>/`.
The local server is required for speaker view; it needs no internet connection.
Move the presentation window to the projector and press `F` for full screen.
`S` opens speaker view with notes, the next slide, and a timer. Arrow keys,
Space, or a clicker advance the presentation. Press `Esc` or `O` for a
grid overview, and select a slide to jump to it. The grid fits the slides
into the window; use Preview size for larger thumbnails or Fit all to reset. Press `?` for shortcuts.

The viewer bundles Reveal.js 6.0.2 (MIT) from the npm `reveal.js` release in
`video/vendor/reveal.js`, including its license. To update it, replace
`dist/reset.css`, `dist/reveal.css`, `dist/reveal.js`, `dist/plugin/notes.js`,
and `LICENSE` from a pinned release, then rebuild the talks. The PDF export
continues to use the rendered slide images.

To record, `just record <id> <lang>` shows
each paragraph not recorded yet: press Enter, wait a second, speak, and
press Enter again. Then `l` listens to the take, `r` records it again and
`a` accepts it. Ctrl-C keeps the takes accepted so far, and the next run
goes on from there. It records from the default microphone and plays
through the default speakers, as PipeWire has them, and says which
microphone it records from (`wpctl status` lists them, `wpctl set-default
<id>` picks one).

```sh
just voiceovers <id> <lang>              # the paragraphs, numbered, and which are recorded
just retake <id> <lang> <paragraph>...   # discard bad takes; just record asks again
just voiceovers-prune <id>               # discard takes of text the scripts no longer have
```

`just check` fails while an episode has takes of text it no longer has,
or a block nothing is said over: a code block, say, whose next paragraph
already introduces the block after it.

The text is written for readers, and I speak it in my own words: what
reads best isn't always what I'd say. A numbered list reads better than
"First, … Second, …", and "in der CI" is correct where I'd say "auf CI".
So the post says "1." and "in der CI", and the recording says "Erstens"
and "auf CI". The subtitles show the text, not the recording.

Commands and URLs are shown, not said. A command goes in a code block;
the prose says what it is. In prose, a link's text is read out, never
its URL. The title slide shows the docs chapter's address, with its QR
code. A code block's `#` line above the commands adds another address
for the video, where its prose links can't be clicked: only for a page
the title slide doesn't link, e.g. episode 01's sandbox. The video
shows it small, by its QR code, not as code; the post leaves it out, as
its prose links there anyway.

Ordinary code blocks are shown, not run. Named examples below are also
recorded with VHS; scrut checks their commands in the git-splice docs.

Diagrams from draw.io work, but `video/episode.py` has to strip their CSS
and turn their text into paths with Inkscape first.

The recipes run in the dev shell, `nix develop`, which has
everything uv doesn't install: ffmpeg, Inkscape, SoX, the diagrams' font,
Piper's English and German voices, and the libraries the Python packages
build against.

### Shared documentation examples and terminal recordings

The examples in `examples.toml`, such as `submodule-add`, share their code
and expected output between the tested documentation, both languages of
the blog posts, and the slides. `examples.toml` names their docs pages.
In each page, markers enclose the complete example's scrut blocks:

````markdown
<!-- example: submodule-add -->
```scrut
$ git status --short
```
<!-- /example -->
````

An episode includes the example in place of its own code block:

```markdown
<!-- example: submodule-add -->
```

The blog build expands that reference to an ordinary `console` block.
The slide parser preserves its name so the talk can attach the recording.
Edit commands and expected output in the documentation, not in generated
tapes or posts. Scrut still needs a separate fenced block for each command;
the post and slide combine these blocks into one visible example.
Expected exit codes such as `[128]` are tested but not shown.

`just terminal-record` generates and records the VHS tapes; pass an
example name to record only that example. `just talk 30-minutes de`
also records missing or stale examples automatically before rendering.
The fingerprint includes the commands, expected output, theme and setup.
Unchanged recordings are reused; a failed render preserves the last video.
Blog builds do not run VHS.

An example starts in its docs page's setup: the page's first command
that sources a script from `$TESTDIR`, with the `>` lines continuing it,
run in a temporary directory by `talks/recordings/docs-shell.sh`. An example's `prepare`
list names other examples whose commands run hidden first, in order;
`submodule-status` uses `submodule-add`. Prepared examples aren't prepared
in turn, so list every one needed. This does not replay arbitrary earlier sections.
A recording fills a slide's content area, below its heading, where code
blocks hang too: `terminal.tape` sets their type size and line pitch and a
white theme, and the recordings script sets the area's size. That leaves
room for about eleven lines; split a longer example in two. An optional
`font_size` can override the type size per example.
`terminal.fish` sets highlighting and the prompt.
The per-example `.tape`, `.mp4` and `.sha256` files are generated artifacts.
The tape generator currently rejects commands containing literal backticks.

A talk's live-demo part with `record = "<name>"` is recorded too: its
`code`, one command per line, runs in an empty temporary directory with
the network, by `talks/recordings/live-shell.sh`. Its output isn't
tested and may change; the recording keeps the output from when the
commands last changed.

HTML bundles each video for offline use. Press **D** (for demo; Reveal.js
binds K to navigation) or click the play button or the video to play or
pause the current slide's video. It has no playback controls or timeline;
the play button shows until it plays and again when paused. Playback
starts manually and pauses when leaving the slide. PDF slides and overview
thumbnails show its final frame below the heading. Notes and numbering remain available.
The idea and original Subtree recording came from the `vhs-tapes` branch,
commit `6a2315c1`.

An independently recorded video can still be attached in a talk plan with
`[[part.recording]]`, `code` matching exactly one episode code block, and
`video` pointing to a file relative to the plan.
