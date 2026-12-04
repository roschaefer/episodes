---
title: "Nesting splices"
description: "A splice's upstream can use git-splice itself. The nested .splice is just one of its files, so every rebuild contains the rebuilds of the splices below it, and push goes bottom-up."
topics: [git]
question: "Do you have repositories that vendor other repositories? How deep does it go?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

A splice's upstream can use git-splice itself. Say I splice in a repository `a`, and `a` has another repository spliced in at `b/`. Then the monorepo has a splice inside a splice: `vendor/a/` and `vendor/a/b/`.

## Recursion: just another file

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

## One change, two splices

A change in `vendor/a/b/` is a change in `vendor/a/` too. As a tree, with the monorepo at the root, the monorepo's commit `n` sits on top of each splice's synced commit, as the copy `n'`, dashed: no upstream has it yet. So both are ahead:

![The tree: the monorepo at n; vendor/a/ at l, then dashed n prime; b/ at m, then the same](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-changed.drawio.svg)

```console
$ git splice status
On branch main

  ahead 1  vendor/a
  ahead 1  vendor/a/b
```

## A rebuild contains the ones below

A push sends R, the folder's commits rebuilt as upstream commits. The rebuild of `vendor/a/` copies every commit that changed the folder. That includes the change in `vendor/a/b/`, together with `b/.splice`.

In `a`'s repository, `b/` is a splice again, ahead of `m` by that change. Rebuilt there, it gives exactly the R of `vendor/a/b/`, down to the commit ids, since the same state always gives the same R. So every rebuild contains the rebuilds of the splices below it.

## Bottom-up and top-down

That decides the order. `push` goes bottom-up: before `a`'s repository gets R of `vendor/a/`, `b`'s repository must have the R inside it. Otherwise `a` would record changes in `b/` that `b` doesn't have. A hook that stops the push once `b`'s upstream has its copy shows the order: `b/`'s `n'` is solid, and `vendor/a/`'s is still dashed:

![The tree: the monorepo at n; vendor/a/ at l, then dashed n prime; b/ at m, then n prime, solid](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-pushed-b.drawio.svg)

```console
$ git splice push vendor/a/b vendor/a --exec 'test "$GIT_SPLICE_EVENT" != after-push'
ok   vendor/a/b: pushed 701ab17 to main
!!   --exec stopped push at after-push of vendor/a/b, what it did so far stays -- re-run push to go on
```

Run again, `a`'s upstream gets its copy too:

![The tree: the monorepo at n; vendor/a/ at l, then n prime, solid; b/ at m, then the same](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-pushed.drawio.svg)

```console
$ git splice push vendor/a/b vendor/a
ok   vendor/a/b: nothing to push
ok   vendor/a: pushed f3a4007 to main
```

`pull` goes the other way, top-down: pulling `a` can bring a new `b/.splice`, which moves the synced commit of the splice below. git-splice sorts the splices itself, whichever order I name them in.
