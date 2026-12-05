---
title: "Diamonds"
description: "Two dependencies share a third, at different versions. Package managers differ on whether it may be there twice. With splices, every path has a copy of its own."
topics: [git]
question: "Which rule would you rather have: one version for everyone, or each its own?"
docs: ../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/README.md
---

Two of your dependencies, `a` and `b`, both depend on `c`. In a dependency graph, that's a diamond.

It gets interesting when `a` wants `c` 1.x and `b` wants `c` 2.x:

```text
       app
      /   \
     a     b
      \   /
        c
```

May `c` be there twice? Package managers answer differently:

```text
npm, Yarn  yes: in a node_modules folder of its own
Cargo      once per major version: 1.x and 2.x
Go         once per module path: c/v2 is another module
pip        no: one version per environment, or an error
Maven      no: the nearest declaration wins, silently
Gradle     no: the highest version wins
Nix        yes: each version has its own store path
```

Two versions have a price. In Rust, a type from `c` 1.x and the same type from `c` 2.x are different types, and the compiler says something like "expected `Foo`, found `Foo`". One version has a price, too: someone has to choose it. pip makes you choose, Maven and Gradle choose for you.

## With splices

Splices have nothing to choose: every path contains a copy of its own. In the docs scenario Diamond, both apps and the monorepo have `c` spliced in. After a fix in the monorepo's `c/`, the copies differ:

![The tree: the monorepo at f; a/ at a1, with c/ at c1 in it; b/ at b1, with c/ at c1 in it; c/ at c1, then f', solid](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-pushed-c.drawio.svg)

Compared without their `.splice`, the folders show it:

```console
$ git diff --stat HEAD:c HEAD:a/c -- ':!.splice'
 file.txt | 1 -
 1 file changed, 1 deletion(-)
```

So splices are like npm: as many versions as paths. What a package manager decides in its resolver, splices leave to whoever pulls. Bringing the copies to one version is a pull of each.
