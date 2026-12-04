---
title: "The sync model"
description: "A few commits say where a splice stands: the boundary B, the synced commit U(H), the tracked tip T and the rebuild R. One pull and one push move them."
topics: [git]
question: "Which of these commits would you like git-splice to show you more directly?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

A splice's folder has two histories: the monorepo's, where it's a folder, and its upstream's, where it's the whole repository. To say where a splice stands, git-splice names a few commits in both. Let's follow them through one pull and one push.

## The chapter Sync model: before the pull

![Monorepo commits a to d, upstream commits k to n, and the rebuilt commits b prime and d prime on top of k: U(H) = U(B) = k](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull.drawio.svg)

H is `HEAD`. B is the boundary, the last sync, where the rebuild starts. U(H) is the synced commit, the upstream commit that `.splice` records, here `k`. T is the upstream branch as we last fetched it. And R is the rebuild: the folder's commits since B, as upstream commits.

The docs chapter Sync model starts from this state. These commands open it in a sandbox, where each command prints what you see here:

```console untested
# git-splice.roschaefer.de/docs/concepts/sync-model
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 03-concepts/02-sync-model
```

## `git splice boundary`

`boundary` prints B. Here it's `a`, the clone, since nobody has pulled yet:

![Before the pull, with B and the commit it points at, a, highlighted](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-boundary.drawio.svg)

```console
$ export B=$(git splice boundary lib)
$ git show -s --format=%s $B
a
```

## `git splice rebuild`

`rebuild` prints R, a single commit: `d'`, the rebuild of `d`, with its message:

![Before the pull, with R and the commit it points at, d prime, highlighted](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-rebuild.drawio.svg)

```console
$ export R=$(git splice rebuild lib)
$ git show -s --format=%s $R
d
```

## `git splice status`

`status` compares R and T and counts what each adds since `k`: R two commits, `b'` and `d'`, which a push would send, and T three, `l`, `m` and `n`, which a pull would bring in:

![Before the pull, with the commits status counts highlighted: b prime, d prime, l, m and n](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-status.drawio.svg)

```console
$ git splice status
On branch main

  ahead 2, behind 3  lib
```

## `git splice log --graph`

`log --graph` shows these commits, with `k`, where R and T meet:

![Before the pull, with the commits log --graph lists highlighted: b prime, d prime, l, m, n and k, and R and T](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-log-graph.drawio.svg)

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

## `git splice pull`

A pull is a three-way merge: the base is where R and T meet, ours is the folder, theirs is T. The result is one ordinary commit, `e`, which the graphs add to the monorepo:

![The same graphs after a pull: the pull commit e records n, so U(H) = n; B stays at a, and U(B) = k; R is e prime, a merge of the rebuilt d prime and n. Highlighted are the new commits e and e prime, and the names that moved: H, R and U(H)](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/after-pull-pull.drawio.svg)

```console
$ git splice pull -m e lib
ok   lib fetched
ok   lib: pulled df79a48
```

## `git splice log`

`e` records `n` as the synced commit. But its folder also has `b` and `d`, which aren't pushed yet, so it's no boundary: B stays at `a`. The rebuild of `e` is a merge of `d'` and `n`. Now R contains T: nothing left to pull, three commits to push:

![After the pull, with the commits log shows highlighted: b prime, d prime and e prime](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/after-pull-log.drawio.svg)

```console
$ git splice log lib
===  lib (main)
< 8430dba e  (Test <test@example.com>)
< d4da194 d  (Test <test@example.com>)
< 9ec734f b  (Test <test@example.com>)
```

## `git splice push`

A push sends `b'`, `d'` and `e'`. They're upstream now, no longer dashed, and T points at `e'`:

![After the push: e is H, U(H) = n, B is a, U(B) = k, and T and R point at e prime. Highlighted are the pushed commits b prime, d prime and e prime, no longer dashed, and T](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/01-pushed/pushed-push.drawio.svg)

```console
$ git splice push lib
ok   lib: pushed 8430dba to main
```

## `git splice pull --bump`

The push writes nothing to the monorepo, so `pull --bump` records the pushed commit as the synced commit, in a new commit `f`. Then everything points at `e'`:

![After the push and the bump: the bump commit f is H and B, U(H) = U(B) = e prime, and T and R point at e prime too. Highlighted are f and the names that moved](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/01-pushed/pushed-and-bumped-bump.drawio.svg)

```console
$ git splice pull --bump -m f lib
ok   lib fetched
ok   lib: bumped the synced commit to 8430dba
$ git splice status
On branch main

  up to date  lib
```

`f`'s folder is exactly `e'`, so `f` is the new boundary, and the rebuild has nothing to add.
