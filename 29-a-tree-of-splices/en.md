---
title: "A tree of splices"
description: "Nested splices form a tree. push walks it bottom-up, so every record names a commit its upstream has, and a recursive pull walks it top-down, one splice after another, and makes one commit of it all."
topics: [git]
question: "Would you rather get one commit per splice from a recursive pull, or one for the whole tree?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

Nested splices form a tree: the monorepo at the root, and below each splice the splices inside it. Each node shows the commit that the one around it records, its synced commit. Where a splice has commits of its own, its R follows after `…`. Let's watch git-splice walk that tree, once up and once down.

## `git splice push`: bottom-up

Three upstreams nest: `a` has `b` spliced in, and `b` has `c`. The docs scenario Three levels builds them, and these commands open it in a sandbox:

![The tree: the monorepo at s; vendor/a/ at a1; in it, b/ at b1, with c/ at c1 in it](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/tree.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/nested-splices/three-levels
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/01-nested-splices/02-three-levels
```

The monorepo changes `vendor/a/b/c/` in `m`:

![The tree: the monorepo at m; vendor/a/ at a1, then dashed m prime; b/ at b1, then the same; c/ at c1, then the same](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/push-before.drawio.svg)

Every level's rebuild has a copy of it, `m'`. It's dashed: no upstream has it yet. `c`'s upstream gets its copy first:

![The tree: the monorepo at m; vendor/a/ at a1, then dashed m prime; b/ at b1, then the same; c/ at c1, then m prime, solid](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/push-pushed-c.drawio.svg)

Then `b`'s upstream. Its `m'` records `c`'s `m'` as the commit of `c/`, which `c`'s upstream has now:

![The tree: the monorepo at m; vendor/a/ at a1, then dashed m prime; b/ at b1, then m prime, solid; c/ at c1, then m prime, solid](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/push-pushed-b.drawio.svg)

And last, `a`'s upstream:

![The tree: the monorepo at m; vendor/a/ at a1, then m prime, solid; b/ at b1, then the same; c/ at c1, then the same](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/push-pushed.drawio.svg)

Every record names a commit its upstream already has. That's why push goes bottom-up.

## `git splice pull`: top-down

Now the other way, in a wider tree, a new sandbox from the docs scenario A recursive pull. `a` has `b`, with `c` in it, and `d`:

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

Each step was a commit of its own: `pa`, `pb`, `pc` and `pd`. At the end, the pull folds them into one, `p`:

![The tree after folding: one pull commit p, with copies in each updated splice](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-folded.drawio.svg)

One commit for the whole tree, and in each splice above a pulled one, one copy of it.
