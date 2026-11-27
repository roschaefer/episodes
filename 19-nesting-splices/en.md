---
title: "Nesting splices"
description: "A splice's upstream can use git-splice itself. The nested .splice is just one of its files, so it travels along, and pull goes top-down while push goes bottom-up."
topics: [git]
question: "Do you have repositories that vendor other repositories? How deep does it go?"
docs: ../git-splice/test/concepts/nesting/README.md
---

A splice's upstream can use git-splice itself. Say I splice in a repository `a`, and `a` has another repository spliced in at `b/`. Then the monorepo has a splice inside a splice: `vendor/a/` and `vendor/a/b/`.

## Just another file

Nobody has to set that up. `b/.splice` is one of `a`'s files, like any other. So it travels with them: when I clone or pull `a`, it arrives in the monorepo, and git-splice sees a second splice there. When I push `a`, it goes back, and in `a`'s repository, `b/` is a splice again.

In the drawing, each splice has a lane, and the lanes nest like the folders:

![The monorepo's a; in the lane vendor/a/, a's upstream commits k and l; in vendor/a/b/, drawn inside it, b's upstream commit m, which l's b/.splice records](../git-splice/test/scenarios/05-nested-splices/01-nested-splices/nested-splices.drawio.svg)

`a`'s commit `l` contains `b/.splice`, and it records `m`. The monorepo's `vendor/a/b/.splice` records the same `m`. Both repositories agree on the state of the splice below.

## One change, two splices

A change in `vendor/a/b/` is a change in `vendor/a/` too. So both are ahead:

```console
$ git splice status
On branch main

  ahead 1  vendor/a
  ahead 1  vendor/a/b
```

## Top-down and bottom-up

That's why the order matters. `pull` goes top-down: pulling `a` can bring a new `b/.splice`, which moves the synced commit of the splice below. So the splice above comes first.

`push` goes bottom-up: pushing `a` publishes `b/.splice`, and that file must not name a commit that `b`'s upstream doesn't have yet. So the splice below goes first:

```console
$ git splice push vendor/a/b vendor/a
ok   vendor/a/b: pushed 701ab17 to main
ok   vendor/a: pushed b42292d to main
```

git-splice sorts the splices itself, whichever order I name them in.
