---
title: "The sync model"
description: "A few commits say where a splice stands: the boundary, the synced commit U(HEAD), the tracked upstream branch, and the rebuild. One pull and one push move them."
topics: [git]
question: "Which of these commits would you like git-splice to show you more directly?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

A splice's folder has two histories: the monorepo's, where it's a folder, and its upstream's, where it's the whole repository. To say where a splice stands, git-splice names a few commits in both. Let's follow them through one pull and one push.

## Two histories: the monorepo and the upstream

![Monorepo commits a to d, upstream commits k to n, and the rebuilt commits b prime and d prime on top of k: U(HEAD) = U(boundary) = k](before-pull.drawio.svg)

HEAD is the commit we're on. boundary is the boundary, the last sync, where the rebuild starts. U(HEAD) is the synced commit, the upstream commit that `.splice` records, here `k`. tracked is the upstream branch the splice tracks, as we last fetched it: the branch a pull fetches from and a push goes to, for a pull request its branch. And rebuild is the rebuild: the folder's commits since boundary, as upstream commits.

The docs chapter Sync model starts from this state. These commands open it in a sandbox, where each command prints what you see here:

```console untested
# git-splice.roschaefer.de/docs/concepts/sync-model
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 03-concepts/02-sync-model
```

## `git splice boundary` finds the boundary

`boundary` prints the boundary. Here it's `a`, the clone, since nobody has pulled yet:

![Before the pull, with boundary and the commit it points at, a, highlighted](before-pull-boundary.drawio.svg)

```console
$ B=$(git splice boundary lib)
$ git show -s --format=%s "$B"
a
```

## `git splice rebuild` builds the rebuild

`rebuild` prints the rebuild, a single commit: `d'`, the rebuild of `d`, with its message:

![Before the pull, with rebuild and the commit it points at, d prime, highlighted](before-pull-rebuild.drawio.svg)

```console
$ R=$(git splice rebuild lib)
$ git show -s --format=%s "$R"
d
```

## `git splice status` counts both sides

`status` compares rebuild and tracked and counts what each adds since `k`: rebuild two commits, `b'` and `d'`, which a push would send, and tracked three, `l`, `m` and `n`, which a pull would bring in:

![Before the pull, with the commits status counts highlighted: b prime, d prime, l, m and n](before-pull-status.drawio.svg)

```console
$ git splice status
On branch main

  ahead 2, behind 3  lib
```

## `git splice log --graph`: where both sides meet

`log --graph` shows these commits, with `k`, where rebuild and tracked meet:

![Before the pull, with the commits log --graph lists highlighted: b prime, d prime, l, m, n and k, and rebuild and tracked](before-pull-log-graph.drawio.svg)

```console
$ git splice log --graph lib
===  lib (main)
< d4da194 (R) d  (Test <test@example.com>)
< 9ec734f b  (Test <test@example.com>)
| > df79a48 (T) n  (Test <test@example.com>)
| > d34c417 m  (Test <test@example.com>)
| > 5ba0fc7 l  (Test <test@example.com>)
|/  
o ae8b31f k  (Test <test@example.com>)
```

## `git splice pull` is a three-way merge

A pull is a three-way merge: the base is where rebuild and tracked meet, ours is the folder, theirs is tracked. The result is one ordinary commit, `e`, which the graphs add to the monorepo:

![The same graphs after a pull: the pull commit e records n, so U(HEAD) = n; boundary stays at a, and U(boundary) = k; rebuild is e prime, a merge of the rebuilt d prime and n. Highlighted are the new commits e and e prime, and the names that moved: HEAD, rebuild and U(HEAD)](after-pull-pull.drawio.svg)

```console
$ git splice pull -m e lib
ok   lib fetched
ok   lib: pulled df79a48
```

## `git splice log`: what a push would send

`e` records `n` as the synced commit. But its folder also has `b` and `d`, which aren't pushed yet, so it's no boundary: boundary stays at `a`. The rebuild of `e` is a merge of `d'` and `n`. Now rebuild contains tracked: nothing left to pull, three commits to push:

![After the pull, with the commits log shows highlighted: b prime, d prime and e prime](after-pull-log.drawio.svg)

```console
$ git splice log lib
===  lib (main)
< 8430dba e  (Test <test@example.com>)
< d4da194 d  (Test <test@example.com>)
< 9ec734f b  (Test <test@example.com>)
```

## `git splice push` sends the rebuild

A push sends `b'`, `d'` and `e'`. They're upstream now, no longer dashed, and tracked points at `e'`:

![After the push: e is HEAD, U(HEAD) = n, boundary is a, U(boundary) = k, and tracked and rebuild point at e prime. Highlighted are the pushed commits b prime, d prime and e prime, no longer dashed, and tracked](pushed-push.drawio.svg)

```console
$ git splice push lib
ok   lib: pushed 8430dba to main
```

## `git splice pull --bump` records the push

The push writes nothing to the monorepo, so `pull --bump` records the pushed commit as the synced commit, in a new commit `f`. Then everything points at `e'`:

![After the push and the bump: the bump commit f is HEAD and boundary, U(HEAD) = U(boundary) = e prime, and tracked and rebuild point at e prime too. Highlighted are f and the names that moved](pushed-and-bumped-bump.drawio.svg)

```console
$ git splice pull --bump -m f lib
ok   lib fetched
ok   lib: bumped the synced commit to 8430dba
$ git splice status
On branch main

  up to date  lib
```

`f`'s folder is exactly `e'`, so `f` is the new boundary, and the rebuild has nothing to add.
