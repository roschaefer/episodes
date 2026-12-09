---
title: "A tree of splices"
description: "Nested splices form a tree. push walks it bottom-up, so every record names a commit its upstream has, and a recursive pull walks it top-down, one splice after another, and makes one commit of it all."
topics: [git]
question: "Would you rather get one commit per splice from a recursive pull, or one for the whole tree?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

Nested splices form a tree: the monorepo at the root, and below each splice the splices inside it. Each node shows the commit that the one around it records, its synced commit. Where a splice has commits of its own, its rebuild follows after `…`. Let's watch git-splice walk that tree, once up and once down.

## `git splice push`: bottom-up

A tree of four upstreams: `a` has `b` spliced in, with `c` in it, and `d` too. The docs scenario A failed push below builds it, and these commands open it in a sandbox:

![The tree: the monorepo at s; vendor/a/ at a1; in it, b/ at b1, with c/ at c1 in it, and d/ at d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-0.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull/failed-push-below
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-below
```

The monorepo changes `vendor/a/b/c/` in `m1`. Every rebuild above it has a copy of it, `m1'`, dashed: no upstream has it yet:

![The tree: the monorepo at m1; vendor/a/ at a1, then dashed m1 prime; b/ at b1, then the same; c/ at c1, then the same; d/ at d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-before.drawio.svg)

```console
$ echo "c in the monorepo" >>vendor/a/b/c/file.txt &&
>   git commit -q -am "m1: c in the monorepo"
```

Meanwhile `c`'s upstream gets a commit from someone else, `c2`. `push --all` goes bottom-up and starts at `c`. Its upstream rejects the push, since it's no fast-forward. The recursive push stops there: `push --all` doesn't push the splices above `c` at all, only `d`, which has nothing to do with it:

![The tree, unchanged: the monorepo at m1; vendor/a/, b/ and c/ each with the dashed m1 prime; d/ at d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-before.drawio.svg)

```console
$ git splice push --all
To $UPSTREAM-c.git
 ! [rejected]        30bd30abe9a17ddfcf3e4f0626dedab790bc0e07 -> main (fetch first)
error: failed to push some refs to '$UPSTREAM-c.git'
!!   vendor/a/b/c: push failed
!!   vendor/a/b: not pushed, since vendor/a/b/c below it failed
ok   vendor/a/d: nothing to push
!!   vendor/a: not pushed, since vendor/a/b/c below it failed
!!   Failed: vendor/a/b/c vendor/a/b vendor/a
```

A push of one splice, named explicitly, isn't recursive, though. Pushing `b` on its own succeeds, even though `c` inside it isn't pushed. Then `b`'s upstream records `c/` at `m1'`, a commit `c`'s upstream doesn't have:

![The tree after the push of vendor/a/b: b/'s m1 prime is solid, c/'s dashed, since c's upstream doesn't have it; vendor/a/ wasn't pushed](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-pushed-b.drawio.svg)

```console
$ git splice push vendor/a/b
ok   vendor/a/b: pushed e879cb1 to main
```

That's why push goes bottom-up: every record should name a commit its upstream already has.

## `git splice pull`: top-down

Now the other way, with the same tree, built afresh in a new sandbox from the docs scenario A recursive pull:

![The tree: the monorepo at s; vendor/a/ at a1; in it, b/ at b1, with c/ at c1 in it, and d/ at d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-0.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull/step-by-step
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-by-step
```

Every upstream moves on, and `a`'s splices in another repository at `e/`. A recursive pull starts at the top, with `vendor/a/`:

![The tree: the monorepo at pa, outlined blue; vendor/a/ at a2, outlined blue; b/ at b1 with c/ at c1; d/ at d1; the new e/ at e1, outlined blue](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-a.drawio.svg)

Blue is what the pull brought in. `a2` brought `e/` along, a splice now. Next comes `b/`, inside `vendor/a/`:

![The tree: the monorepo at pb; vendor/a/ at a2, then dashed pb prime; b/ at b2; c/ at c1; d/ at d1; e/ at e1; all but c1 and d1 outlined blue](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-b.drawio.svg)

Pulling `b/` changes `vendor/a/`'s folder too, so `vendor/a/` gets a copy, `pb'`, that its upstream doesn't have yet. `c/` is inside both, so both get a copy:

![The tree: the monorepo at pc; vendor/a/ at a2, then dashed pc prime; b/ at b2, then dashed pc prime; c/ at c2; d/ at d1; e/ at e1; all but d1 outlined blue](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-c.drawio.svg)

Then `d/`:

![The tree: the monorepo at pd; vendor/a/ at a2, then dashed pd prime; b/ at b2, then dashed pc prime; c/ at c2; d/ at d2; e/ at e1; all outlined blue](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-d.drawio.svg)

Each step was a commit of its own: `pa`, `pb`, `pc` and `pd`. At the end, the pull folds them into one, `p`: one commit for the whole tree, and in each splice above a pulled one, a copy of it, `p'`. `status` shows what of it isn't pushed yet:

![The tree after folding: one pull commit p, with copies in each updated splice](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-folded.drawio.svg)

```console
$ git splice status
On branch main

  ahead 1     vendor/a
  ahead 1     vendor/a/b
  up to date  vendor/a/b/c
  up to date  vendor/a/d
  up to date  vendor/a/e
```
