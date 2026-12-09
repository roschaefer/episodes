---
title: "Git Submodules"
description: "Adding a submodule and committing it writes to six places. The commit records a pointer, not the change, and the rest is state that clones and worktrees share in different ways."
topics: [git]
question: "Have you ever used Git submodules, and what was your developer experience?"
docs: ../git-splice/docs/05-comparisons/01-git/01-git-submodule.md
---

Git has its own implementation of nested repositories: submodules.

## Submodules: repositories in a repository

Its man page describes them like this:

```console untested
$ man git-submodule
NAME
     git-submodule - Initialize, update or inspect submodules

DESCRIPTION
     Inspects, updates and manages submodules.
```

"Submodule" – that sounds like the right concept. But unfortunately, using them is quite error-prone. Let's have a look at why.

## Every example runs in a sandbox

So let's build an example:

```console untested
# git-splice.roschaefer.de/docs/getting-started/sandbox
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 05-comparisons/01-git/01-git-submodule
```

By the way: you can run the example yourself. These commands open a sandbox with the submodule and the monorepo, and every command prints what you see here. The [git-splice documentation](https://git-splice.roschaefer.de/docs/getting-started/sandbox/#any-page-in-a-sandbox) explains how.

The example builds a monorepo and another repository with 30 commits.

## `git submodule add` clones a second repo

We add the other repository to the monorepo as a submodule:

```console
$ git submodule add \
>   https://git.example.com/lib.git vendor/lib
Cloning into '$COMPARISON/monorepo/vendor/lib'...
done.
```

### One commit writes to six places

Then we commit it. That writes to six places in total. The commit itself creates two entries: the file `.gitmodules`, and `vendor/lib` with mode `160000`:

```console
$ git commit -m "add lib as a submodule"
[main 5fc3d06] add lib as a submodule
 2 files changed, 4 insertions(+)
 create mode 100644 .gitmodules
 create mode 160000 vendor/lib
```

## The commit stores only a pointer

Let's take a closer look at the commit's tree and `.gitmodules`:

```console
$ git ls-tree -r --abbrev=7 HEAD
100644 blob 02c4ddb	.gitmodules
100644 blob bab081f	app/main.txt
160000 commit bafd496	vendor/lib
$ cat .gitmodules
[submodule "vendor/lib"]
	path = vendor/lib
	url = https://git.example.com/lib.git
```

- At the submodule's folder path, the monorepo's commit holds only a so-called gitlink, with the ID of the submodule's checked-out commit. The commit itself isn't stored in the monorepo.

- The root folder has one more file, `.gitmodules`. It gives the submodule a name and stores the folder path to the submodule and its upstream URL, much like a `git remote`.

There are also [four more places](https://git-splice.roschaefer.de/docs/comparisons/git/git-submodule/#where-a-submodule-keeps-its-state) where Git keeps a submodule. But only the two above end up in the commit.

## Mistake 1: what belongs together is split

Cohesion is a term from software design. Robert C. Martin put it as the Common Closure Principle: what changes together belongs together. Submodules split one change into two commits, in two repositories.

Because the monorepo stores only the submodule's commit ID, it doesn't see the submodule's files. Say I change one file inside the submodule and one outside it:

```console
$ echo "fix" >>vendor/lib/src/parse.txt
$ echo "call parse()" >>app/main.txt
```

### `git status` sees only the submodule's folder

`git status` shows the changed file in the monorepo, but only the folder of the submodule. It does not show which file changed inside it:

```console
$ git status --short
 M app/main.txt
 m vendor/lib
```

### One change, two commits

For this one change I need two commits in two repositories. First the bugfix *f* in the submodule, then *b* in the monorepo, which records nothing but the new pointer to *f*:

![The monorepo's a and b in a line. Below it, the submodule's l and f, each under the monorepo commit that records it](../git-splice/docs/05-comparisons/01-git/git-submodule-fix.drawio.svg)

### A forgotten push breaks the clone

That has consequences. For example, I can push the monorepo and forget the submodule's commit that goes with it. Then my colleagues get an error when they clone:

```console
$ git init -q --bare ../origin.git && git push -q ../origin.git main
$ git clone -q --recurse-submodules ../origin.git ../colleague
fatal: remote error: upload-pack: not our ref a6152f5cee8b2bfd6b5dfc7bbb2bf5d8a7562325
fatal: Fetched in submodule path 'vendor/lib', but it did not contain a6152f5cee8b2bfd6b5dfc7bbb2bf5d8a7562325. Direct fetching of that commit failed.
```

### Git doesn't look into the submodule

Other commands like `git log`, `git grep` or `git blame` don't look past the submodule's border either, because the monorepo only knows the pointer. The history of a file in the submodule is empty in the monorepo, though the submodule has one. `git grep` finds the library's lines only with `--recurse-submodules`, and `git blame` doesn't know the file at all:

```console
$ git log --oneline -- vendor/lib/src/parse.txt
$ git -C vendor/lib log --oneline -1 -- src/parse.txt
a6152f5 fix parse()
$ git grep -c line
app/main.txt:40
$ git grep --recurse-submodules -c line
app/main.txt:40
vendor/lib/src/parse.txt:30
$ git blame vendor/lib/src/parse.txt
fatal: no such path 'vendor/lib/src/parse.txt' in HEAD
```

### The path, twice

And why is the submodule's path in `.gitmodules` again? The gitlink already sits at that path:

```text
monorepo/
├── .gitmodules      path: vendor/lib
├── app/
│   └── main.txt
└── vendor/
    └── lib          here the path is implicit
```

## Mistake 2: no isolation between worktrees

"Shared mutable state is the root of all evil" – that's a well-known trap in programming, and submodules run right into it.

Submodules also keep global state outside the worktree, for example in the monorepo's `.git/config`. All worktrees share that file. I often use several worktrees to work in parallel, for example `feature`:

```console
$ git worktree add -q ../feature -b feature && ls -A ../feature/vendor/lib
$ cd ../feature
```

### A change applies to every worktree

If I change the configuration in one worktree, for example the upstream URL, I've changed it *in all worktrees*:

```console
$ git config submodule.vendor/lib.url \
>   https://git.example.com/lib-fork.git
$ cd ../monorepo && git config submodule.vendor/lib.url
https://git.example.com/lib-fork.git
```

### Git can't remove the worktree

And if you want to remove a worktree with submodules again, you get a scary error:

```console
$ git worktree remove ../feature
fatal: working trees containing submodules cannot be moved or removed
```

A classic case of shared mutable state. According to the Git documentation, the support for submodules in worktrees is incomplete.

## What I want: one commit for both sides

Shouldn't the monorepo carry everything it needs to live? Why is a submodule's state scattered across so many different places? The submodule's files could just be in the monorepo commit, like all other files.

From within the monorepo, a single commit *c* could change the submodule's files and the monorepo's at the same time:

![The monorepo's s and c in a line. Below it, the library's l, with main at l](../git-splice/docs/05-comparisons/01-git/git-submodule-splice-fix.drawio.svg)

Only when I decide to bring the bugfix to the submodule's repository would I send a commit there.
