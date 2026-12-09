---
title: "rebuild, the rebuilt commit"
description: "A push can't send the monorepo's commits, so git-splice rebuilds them as upstream commits: computed from HEAD each time, never stored, and always the same."
topics: [git]
question: "What would you check before you push a history that was rebuilt for you?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

When I push a splice, its upstream gets new commits. But which ones? The monorepo's own commits can't go there. They have the monorepo's layout, with every other project in it, and the monorepo's history as their parents. The upstream has never seen either.

## rebuild, the rebuilt commit

So git-splice rebuilds them. It takes the monorepo's commits since the last sync and copies each one that changed the folder as an upstream commit: only the folder's files, without `.splice`, with the same author, date and message, on top of the commit we last synced with.

That's the ours of the three-way merge from the lessons learned: `b` and `d` change `lib/`, `c` doesn't. So rebuild is `b'` and `d'`, on top of `k`, the synced commit. That's what a push sends.

## Never stored

rebuild isn't stored anywhere. git-splice computes it from `HEAD` every time, and the same `HEAD` always gives the same rebuild, down to the commit ids. So commits I've pushed once are rebuilt identically, and the next push is a fast-forward.

That's also why `.splice` never records a monorepo commit. A rebase or a squash merge would make such an id worthless. It only records the upstream commit we synced with.

## rebuild is an ordinary commit

rebuild is an ordinary commit, so I can look at it with ordinary Git, before anything leaves my machine:

```console
$ git log --oneline "$(git splice rebuild vendor/pkg-a)"
2d02eb8 pkg-a: a local fix
703b936 pkg-a: a second commit, after the clone
9bb866a pkg-a: seed
```

## `git worktree`: rebuild in the upstream's layout

Say my latest commit names an internal ticket, `INTERNAL-123`, which shouldn't go upstream. The rebuild has the upstream's layout, so I check it out in a detached worktree of its own:

```console
$ export rebuilt=$(git splice rebuild vendor/pkg-a)
$ git worktree add -q --detach ../edited $rebuilt
$ cd ../edited
$ ls
file.txt
$ git log --oneline -1
b45e8d3 pkg-a: fix INTERNAL-123
```

The prompt now names the worktree. Its files sit at the top, as in the upstream, not under `vendor/pkg-a/`. And its latest commit still names the ticket.

## rebuild can be edited at will

rebuild is an ordinary commit, so anything Git can do with a commit works here. I reword it, and the files stay the same:

```console
$ git commit -q --amend -m "pkg-a: fix the parser"
$ git log --oneline -1
f3dbe32 pkg-a: fix the parser
$ git diff --quiet $rebuilt && echo "same files"
same files
$ export edited=$(git rev-parse HEAD)
$ cd ../monorepo
```

This changes only the rebuilt history. The monorepo keeps its original commits. I could also squash unpublished commits with an interactive rebase in this worktree, as long as the final files stay the same.

## `--rebuilt-commit` pushes the edited commit

Back in the monorepo, `git splice log` lists the commit with the ticket, which a plain push would publish. I push the worktree's edited commit instead:

```console
$ git splice log vendor/pkg-a
===  vendor/pkg-a (main)
< b45e8d3 pkg-a: fix INTERNAL-123  (Walkthrough <walkthrough@example.com>)
$ git splice push --rebuilt-commit $edited vendor/pkg-a
ok   vendor/pkg-a: pushed f3dbe32 to main
??   vendor/pkg-a: record f3dbe32 as the synced commit before the next change to it
     git splice pull --bump vendor/pkg-a
$ git splice log vendor/pkg-a
```

The push checks that the edited commit has the splice's files and contains the synced commit. The upstream gets the new message, and `git splice log` has nothing left to publish.

## `pull --bump` makes it the sync point

Like every push, this one records no sync point, and the monorepo still has the original commit. Before the next change, `pull --bump` records what I pushed, so future rebuilds start there instead of publishing the original history again:

```console
$ git splice pull --bump vendor/pkg-a
ok   vendor/pkg-a fetched
ok   vendor/pkg-a: recorded f3dbe32 as the synced commit
     the folder already has its files
$ git worktree remove ../edited
```
