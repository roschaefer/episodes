---
title: "Nesting splices"
description: "A splice's upstream can use git-splice itself. The nested .splice is just one of its files, so every rebuild contains the rebuilds of the splices below it, and push goes bottom-up."
topics: [git]
question: "Do you have repositories that vendor other repositories? How deep does it go?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

A splice's upstream can use git-splice itself. Say I splice in a repository `a`, and `a` has another repository spliced in at `b/`. Then the monorepo has a splice inside a splice: `vendor/a/` and `vendor/a/b/`.

## Recursion

Nobody has to set that up. `b/.splice` is one of `a`'s files, like any other. So it travels with them: when I clone or pull `a`, it arrives in the monorepo, and git-splice sees a second splice there. When I push `a`, it goes back, and in `a`'s repository, `b/` is a splice again.

In the drawing, each splice has a lane, and the lanes nest like the folders. The docs scenario Nested splices builds this state, and these commands open it in a sandbox:

![The monorepo's a; in the lane vendor/a/, a's upstream commits k and l; in vendor/a/b/, drawn inside it, b's upstream commit m, which l's b/.splice records](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-splices.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/nested-splices
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/01-nested-splices
```

`a`'s commit `l` contains `b/.splice`, and it records `m`. The monorepo's `vendor/a/b/.splice` records the same `m`. Both repositories agree on the state of the splice below.

Each repository records only the splices directly in it. The monorepo's own is `vendor/a/`; the splice below is `a`'s business:

```text
monorepo/
└── vendor/a/
    ├── .splice    the monorepo's
    └── b/
        └── .splice    a's
```

## One change, two splices

The monorepo's commit `n` changes a file in `vendor/a/b/`. That's a change in `vendor/a/` too, so both splices are ahead. As a tree, each row is a splice: first its synced commit, the one the splice above records, and where it has commits of its own, after `…`, its rebuild. The root is the monorepo's `HEAD`. Here both splices' rebuild is `n'`, the copy of `n`, dashed: no upstream has it yet:

![The tree: the monorepo at n; vendor/a/ at l, then dashed n prime; b/ at m, then the same](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-changed.drawio.svg)

```console
$ echo "b local" >>vendor/a/b/file.txt &&
>   git commit -q -a -m "n: b local"
$ git splice status
On branch main

  ahead 1  vendor/a
  ahead 1  vendor/a/b
```

## A rebuild contains the ones below

A push sends rebuild, the folder's commits rebuilt as upstream commits. The rebuild of `vendor/a/` copies every commit that changed the folder. That includes the change in `vendor/a/b/`, together with `b/.splice`.

In `a`'s repository, `b/` is a splice again, ahead of `m` by that change. Rebuilt there, it gives exactly the rebuild of `vendor/a/b/`, down to the commit ids, since the same state always gives the same rebuild. So every rebuild contains the rebuilds of the splices below it: the rebuild of `vendor/a/` records the rebuild of `vendor/a/b/` in `b/.splice`:

```text
rebuild of vendor/a/
├── file.txt
└── b/
    ├── .splice    commit = rebuild of vendor/a/b/
    └── file.txt
```

## `--exec`: stopping the recursion

`push` walks the splices one after another. `--exec` runs a command at each step, and `GIT_SPLICE_EVENT` says which step it is. If the command fails, git-splice stops, and what it did so far stays. This one stops after the first push: `b/`'s `n'` is solid, and `vendor/a/`'s is still dashed:

![The tree: the monorepo at n; vendor/a/ at l, then dashed n prime; b/ at m, then n prime, solid](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-pushed-b.drawio.svg)

```console
$ git splice push --all --exec 'test "$GIT_SPLICE_EVENT" != after-push'
ok   vendor/a/b: pushed 8ba29ca to main
!!   --exec stopped push at after-push of vendor/a/b, what it did so far stays
     re-run push to go on
```

## `git splice push`: bottom-up

`b/` came first, on purpose. That every rebuild contains the ones below decides the order: before `a`'s repository gets the rebuild of `vendor/a/`, `b`'s repository must have the rebuild inside it. Otherwise `a` would record changes in `b/` that `b` doesn't have. Run again, `a`'s upstream gets its copy too:

![The tree: the monorepo at n; vendor/a/ at l, then n prime, solid; b/ at m, then the same](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-pushed.drawio.svg)

```console
$ git splice push --all
ok   vendor/a/b: nothing to push
ok   vendor/a: pushed 7d86ca5 to main
```

## `git splice pull`: top-down

`pull` goes the other way, top-down: pulling `a` can bring a new `b/.splice`, which moves the synced commit of the splice below. git-splice sorts the splices itself, whichever order I name them in.
