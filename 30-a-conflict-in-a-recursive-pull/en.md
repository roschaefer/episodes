---
title: "A conflict in a recursive pull"
description: "A recursive pull stops at the first merge conflict, in the splice where it happens. Once it's resolved and committed, the same command goes on from there."
topics: [git]
question: "Should a recursive pull stop at the first conflict, or pull all the other splices first and collect the conflicts at the end?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

A recursive pull walks the tree top-down, one splice after another. What happens when one of them has a merge conflict?

## The tree

The same tree as before. This time the monorepo itself changed `vendor/a/` and `b/` in it, in `m1`, outlined orange, and the upstreams of `a` and `c` changed the same lines. The docs scenario A recursive pull builds it, and these commands open it in a sandbox:

![The tree: the monorepo at m1, outlined orange; vendor/a/ at a1, then dashed m1 prime, outlined orange; in it, b/ at b1, then the same, with c/ at c1 in it; and d/ at d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-before.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/05-recursion/01-recursive-pull
```

## The pull stops

The pull starts at the top, with `vendor/a/`. There `a2` meets the monorepo's change, `m1'`: a conflict, outlined red. The pull stops, and the splices below aren't pulled yet:

![The tree as before, without colors, and a2, outlined red, after vendor/a/'s m1 prime: merged in, it conflicts](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-a-conflicts.drawio.svg)

```console
$ git splice pull --recursive vendor/a
ok   vendor/a fetched (main moved 764d9c4..6d12ed8)
ok   vendor/a/b fetched (main moved f815a3c..be68b59)
ok   vendor/a/b/c fetched (main moved 8c169b6..94cad5e)
ok   vendor/a/d fetched (main moved 2c64d15..36c850e)
Auto-merging vendor/a/file.txt
CONFLICT (content): Merge conflict in vendor/a/file.txt
!!   vendor/a: conflict
     resolve it, then:
     git commit
     or to give up:
     git cherry-pick --abort
!!   vendor/a: pull failed
ok   vendor/a/e fetched
!!   Not pulled yet: vendor/a/b vendor/a/b/c vendor/a/d
     resolve the conflict, then:
     git commit
     and re-run pull
!!   Failed: vendor/a
```

I resolve the conflict as in any merge, and commit. That finishes `vendor/a/`'s pull: it's at `a2` now, with `pa'` on top, and `a2` brought `e/` along. `b/` and `c/` aren't pulled yet:

![The tree: the monorepo at pa, outlined blue; vendor/a/ at a2, outlined blue, then dashed pa prime; in it, b/ at b1, then dashed m1 prime, with c/ at c1 in it; d/ at d1; and the new e/ at e1, outlined blue](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-a-resolved.drawio.svg)

```console
$ printf 'a seed\na in the monorepo\na upstream\n' \
>     >vendor/a/file.txt &&
>   git add vendor/a/file.txt &&
>   git commit -q --no-edit
```

## The same command goes on

Then I run the same pull again. `vendor/a/` has nothing left to pull, so it goes on below, up to the next conflict, here in `c/`:

![The tree: the monorepo at pb; vendor/a/ at a2, then dashed pb prime; b/ at b2, then dashed pb prime; c/ at c1, then dashed b2 prime, and c2, outlined red: c/ conflicts; d/ at d1; and the new e/ at e1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-c-conflicts.drawio.svg)

After the third run, the whole tree is pulled, and as always, the pull makes one commit of it, `p`:

![The tree: the monorepo at p, the one commit for the whole pull; vendor/a/ at a2, then dashed p prime; b/ at b2, then the same; c/ at c2, then the same; d/ at d2; e/ at e1; all outlined blue](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-pulled.drawio.svg)
