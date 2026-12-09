---
title: "Git Subtree"
description: "git subtree adds needless merge commits to the Git history. It doesn't give you a linear history."
topics: [git]
question: "Have you ever used Git subtrees in order to vendor another repository?"
docs: ../git-splice/docs/05-comparisons/01-git/02-git-subtree.md
---

Since 2012, there has been a script called `git subtree`, which is usually installed along with Git. It imports the commit history of another repository into a monorepo.

## Subtree: import the history

Its man page puts it like this:

```console untested
$ man git-subtree
NAME
     git-subtree - Merge subtrees together and split repository
     into subtrees

DESCRIPTION
     Subtrees allow subprojects to be included within a
     subdirectory of the main project, optionally including the
     subproject’s entire history.
```

That's a promising concept too, because all commits then live in the same monorepo. So the standard commands like `git status` and `git log` work just the way you're used to.

### Two repositories with 40 and 30 commits

Let's look at an example. The monorepo has 40 commits:

```console
$ git rev-list --count HEAD
40
$ git fetch -q https://git.example.com/lib.git main &&
>   git rev-list --count FETCH_HEAD
30
```

### `git subtree add` adds it

We add the other repository with `git subtree`:

```console
$ git subtree add --prefix=vendor/lib \
>   https://git.example.com/lib.git main
git fetch https://git.example.com/lib.git main
From $COMPARISON/upstream/lib
 * branch            main       -> FETCH_HEAD
Added dir 'vendor/lib'
```

### The whole history comes along

`git subtree` pulls the other repository's whole history into the monorepo. Afterwards, the monorepo has 71 commits:

```console
$ git rev-list --count HEAD
71
$ git log --graph --format=%s -4
*   Add 'vendor/lib/' from commit 'bafd496b1f4512a95b69464604f3da428aa9e33b'
|\  
| * lib commit 30
| * lib commit 29
| * lib commit 28
```

But do I even want that? In a monorepo that I vendor another repository into, I don't need its commits at all. I just want to copy the repository in. Maybe I then add some code that wires it into my app. That part belongs in the monorepo's history, because it's the integration.

## Once more, with `--squash`

`git subtree` also comes with an option to squash the other repository's history. Back to the monorepo before the subtree, with its 40 commits:

```console
$ git rev-list --count HEAD
40
$ git subtree add --squash --prefix=vendor/lib \
>   https://git.example.com/lib.git main
git fetch https://git.example.com/lib.git main
From $COMPARISON/upstream/lib
 * branch            main       -> FETCH_HEAD
Added dir 'vendor/lib'
$ git rev-list --count HEAD
42
```

### Two commits instead of one

However, `git subtree` has a peculiar idea of what `--squash` means. Instead of a single commit, it squashes only the other repository into a commit *q*, and a merge commit *s* of the monorepo joins it in. So you always get two commits instead of one:

![The monorepo's commits a and s in a line, and q, a commit without parents, as the second parent of s](../git-splice/docs/05-comparisons/01-git/git-subtree-squash-add.drawio.svg)

### Split walks the whole history

Because the history is missing then, `git subtree` has to work out again on every push which commits the other repository doesn't know yet. It remembers its sync points in the commit messages. But *q*'s message names only the other repository's commit, no commit of the monorepo.

Say *c* and *e* fix the sub-repository, and *b* and *d* change the app. To find *c* and *e*, `git subtree split` suddenly searches the monorepo's whole history. That's 46 commits here, since *a* stands for 40 app commits, and only two of them matter:

![The monorepo's commits a, s, b, c, d and e in a line, and q as the second parent of s. All of them are grey, as split walks them, and c and e are outlined orange, as it finds them](../git-splice/docs/05-comparisons/01-git/git-subtree-split-walks.drawio.svg)

With only `--squash`, that doesn't scale.

## `--rejoin` leaves a sync point

Another flag is meant to solve this problem: `--rejoin`. With it, `git subtree` leaves a sync point in the history on every push: a merge *j*, whose message names two commits:

```console
$ git subtree split --rejoin --squash --prefix=vendor/lib
Merge made by the 'ort' strategy.
48108daa0f798109c3e672ed47a7de6204cf4e02
$ git log -1 --format=%b
git-subtree-dir: vendor/lib
git-subtree-mainline: 9d3cc6061455cb38432ce9846218e1227e4771be
git-subtree-split: 48108daa0f798109c3e672ed47a7de6204cf4e02

$ git log --oneline -1 HEAD^
9d3cc60 lib fix 2
```

### Two commits per pull, two per --rejoin

The two it names are *e*, the monorepo commit it was split from, and *e'*, the commit `split` made for the library from *c* and *e*, along with *c'*. Those two are what the library should get. But *j* also brings in *r*, a squashed copy of *e'*, so the monorepo gets two commits that change none of its files. That's the price: much like with submodules, you get commits that feel completely unnecessary. With `--squash`, every pull makes two, like *q* and *s*, and with `--rejoin`, every push makes two more, *r* and *j*. A pull and a push: four commits:

![The monorepo's commits a, s, b, c, d, e and j in a line. Below it, the squashed q as the second parent of s, and r, on top of q, as the second parent of j. Below them, the library's l, c' and e'. j's message names e, as git-subtree-mainline, and e', as git-subtree-split. q and s are filled green, as add or pull --squash makes them, r and j purple, as split --rejoin makes them](../git-splice/docs/05-comparisons/01-git/git-subtree-rejoin.drawio.svg)

### Split walks only the commits from e on

After that, `split` only walks the commits from *e* on. After two more commits *g* and *h*, that's five:

![The monorepo's commits a, s, b, c, d, e, j, g and h in a line. Below it, q as the second parent of s, and r, on top of q, as the second parent of j. e, r, j, g and h are grey, as split walks them, and h is outlined orange, as it finds it. j's message names e](../git-splice/docs/05-comparisons/01-git/git-subtree-rejoin-walks.drawio.svg)

### The history becomes unreadable

The history looks just as messy. Here with three sub-repositories, pulled or pushed twice in the same order. It doesn't take `--rejoin`: regular pulls with `--squash` braid the history just the same:

![The monorepo's history with merges for three sub-repositories x, y and z, pulled or rejoined twice in the same order. Each sub-repository's squashed commits form their own line, and the arrows from y and z to their merges cross the rows above them](../git-splice/docs/05-comparisons/01-git/git-subtree-rejoin-three.drawio.svg)

I saw this pattern when I first built my tool on top of `git subtree`.

Because the sync points live only in the commit messages, they get lost as soon as a rewrite combines commits, for example when a pull request is squash-merged. Then `split` searches the whole history again.

All of this shows: `git subtree` is the wrong tool if you want to synchronize two repositories with different histories back and forth. It's a good fit, though, if you want to turn two repositories into one. But that's not our use case.
