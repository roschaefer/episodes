---
title: "Cycles"
description: "a depends on b, and b on a. Some package managers allow it, some refuse it, and for Nix it's impossible. A splice that contains itself would nest forever."
topics: [git]
question: "Have you ever needed a dependency cycle? Or did breaking it make the design better?"
docs: ../git-splice/docs/09-scenarios/05-nested-splices/04-cycle/README.md
---

`a` depends on `b`, and `b` depends on `a`: a cycle. Usually it's a design mistake, but it happens, for example between a library and its test helpers.

Package managers treat it differently:

```text
npm     installs it; Node breaks the cycle at runtime,
        with a module's exports half filled
Cargo   refuses it, "cyclic package dependency",
        unless one of the edges is a dev-dependency
Go      allows cycles of modules in go.mod,
        refuses cycles of package imports
Nix     can't even express it
```

Nix is the interesting one. It names each package by a hash of everything that goes into it, its dependencies' hashes included. For `a`'s hash to include `b`'s, `b` has to exist first, so `b` can't include `a`'s. Git is the same: a commit names its parent by its hash, so no commit can be its own ancestor.

## With splices

A splice doesn't refer to its upstream by hash, it contains a copy of its files. That's how a cycle gets in: in the docs scenario Cycle, the upstream of `vendor/a/` splices in the monorepo.

```text
M ---> A
^      |
+------+   A's upstream splices M in at i/
```

So the monorepo contains a copy of itself, from an earlier commit, with `vendor/a/` in it again. The repeated id shows it:

```console
$ git grep 'id = ' -- '*/.splice' | tr '\t' ' '
vendor/a/.splice: id = 224f2c2563d3b6f7
vendor/a/i/.splice: id = 0ceff458bb3bb1f7
vendor/a/i/vendor/a/.splice: id = 224f2c2563d3b6f7
```

Every pull of it would nest one level deeper. Nix and Git rule cycles out by hashing. A splice gets around that by copying, so git-splice has to refuse cycles itself. It doesn't yet; the plan is for `clone`, `merge` and `pull` to refuse a `.splice` with the id of one above it.
