---
title: "The rebuilt commit R"
description: "A push can't send the monorepo's commits, so git-splice rebuilds them as upstream commits: computed from HEAD each time, never stored, and always the same."
topics: [git]
question: "What would you check before you push a history that was rebuilt for you?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

When I push a splice, its upstream gets new commits. But which ones? The monorepo's own commits can't go there. They have the monorepo's layout, with every other project in it, and the monorepo's history as their parents. The upstream has never seen either.

## R, the rebuild

So git-splice rebuilds them. It takes the monorepo's commits since the last sync and copies each one that changed the folder as an upstream commit: only the folder's files, without `.splice`, with the same author, date and message, on top of the commit we last synced with.

In this drawing, the monorepo is on the left, and the upstream of `lib/` on the right:

![Monorepo commits a to d, upstream commits k to n, and the rebuilt commits b prime and d prime on top of k](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull.drawio.svg)

`b` and `d` change `lib/`, `c` doesn't. So the rebuild, R, is `b'` and `d'`, on top of `k`, the synced commit. That's what a push sends.

## Never stored

R isn't stored anywhere. git-splice computes it from `HEAD` every time, and the same `HEAD` always gives the same R, down to the commit ids. So commits I've pushed once are rebuilt identically, and the next push is a fast-forward.

That's also why `.splice` never records a monorepo commit. A rebase or a squash merge would make such an id worthless. It only records the upstream commit we synced with.

## Looking at R before the push

R is an ordinary commit, so I can look at it with ordinary Git, before anything leaves my machine:

```console
$ git log --oneline "$(git splice rebuild vendor/pkg-a)"
2d02eb8 pkg-a: a local fix
703b936 pkg-a: a second commit, after the clone
9bb866a pkg-a: seed
```

## Rewrite the history in a worktree

The rebuild has the upstream's layout. I check it out in a detached worktree and reword the latest commit there, leaving its files unchanged:

```fish
set rebuilt (git splice rebuild vendor/pkg-a)
git worktree add --detach ../edited $rebuilt
git -C ../edited commit --amend -m "pkg-a: fix the parser"
```

This changes only the rebuilt history. The monorepo keeps its original commits. I could also squash unpublished commits with an interactive rebase in this worktree, as long as the final files stay the same.

## Push the edited commit

Back in the monorepo, I publish the worktree's edited commit instead of the original rebuild, then record it as the new sync point:

```fish
set edited (git -C ../edited rev-parse HEAD)
git splice push --rebuilt-commit $edited vendor/pkg-a
git splice pull --bump vendor/pkg-a
git worktree remove ../edited
```

The push checks that the edited commit has the splice's files and contains the synced commit. Before the next change, `pull --bump` records what I pushed so future rebuilds start there instead of publishing the original history again.
