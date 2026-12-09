---
title: "Package managers"
description: "Nested splices form a dependency graph, like packages do. But a package manager refers to packages, and a splice contains its files: that decides what diamonds and cycles mean."
topics: [git]
question: "Where would you rather have a reference than a copy? And where a copy than a reference?"
docs: ../git-splice/docs/07-design/07-going-forward/02-package-managers.md
---

git-splice isn't meant to become a package manager. But since splices can nest, they form a dependency graph, and npm, Yarn or Cargo have solved many of the same problems.

git-splice borrows their ideas:

```text
idea from package managers  in git-splice
package name                upstream
version range, e.g. ^1.2    the upstream branch it syncs with
exact version in lockfile   the synced commit in .splice
a package's dependencies    a nested .splice
```

## Reference versus containment

One difference decides everything else. A package manager *refers* to packages. It builds a graph of names and versions, and installs each package once, wherever it's needed. A splice *contains* its files, and a nested splice is part of the files of the splice above.

Take a diamond: two apps share a library, and the monorepo has the apps and the library itself:

```text
   monorepo
    /  |  \
  a/   |   b/
    \  |  /
      c/
```

A package manager installs `c` once, if the version ranges allow it. With splices, the monorepo has the library three times: at `c/`, `a/c/` and `b/c/`, possibly at different versions. Each copy is real, so each app, cloned on its own, has the library's files.

A cycle is worse. A package manager can allow one, since installing a package that's already installed does nothing. A splice that contains itself contains itself again and again, an endless tree of folders. So git-splice doesn't support cycles.

## Why containment anyway

Containment is the point, not an accident. Every upstream is complete on its own, and anyone can clone it without git-splice. And I can change a splice in place and push the change back. A package manager can only patch a package, or link a local copy.

## What could be learned

Yarn's *zero installs* commit the package cache, so a fresh clone runs without an install step. A splice has that already: its files are committed.

The other way around, git-splice could learn something. `yarn dedupe --check` reports packages that could share a version. A report of copies of one library that have drifted apart would help a diamond.
