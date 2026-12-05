---
title: "Updates as diffs"
description: "A package manager's update changes a version and a hash in a lockfile. A pull changes the dependency's files, and that's a diff you can review."
topics: [git]
question: "Would you review the diff of a dependency update? Up to what size?"
docs: ../git-splice/docs/07-design/07-going-forward/02-package-managers.md
---

Updating a dependency means trusting new code. How much of that code does the update show you?

When a package manager updates `c`, a reviewer sees this in the lockfile:

```text
-  "version": "1.2.3",
-  "integrity": "sha512-Xa1…",
+  "version": "1.2.4",
+  "integrity": "sha512-Qm7…",
```

The hash says that the archive is the one the registry has. It doesn't say what's in it.

With splices, a pull brings the dependency's commits into the monorepo as files. An update is a diff like any other change, and before the pull, `log` shows which commits it will bring in. Here from the docs scenario Diamond:

```console
$ git splice log --graph c a/c b/c
===  a/c (main)
> 2f685c3 (T) c fix  (Test <test@example.com>)
o 0bfc154 (R) c seed  (Test <test@example.com>)
===  b/c (main)
> 2f685c3 (T) c fix  (Test <test@example.com>)
o 0bfc154 (R) c seed  (Test <test@example.com>)
```

## What a release archive hides

In 2024, the [backdoor in xz-utils](https://en.wikipedia.org/wiki/XZ_Utils_backdoor) was switched on by a build script that was only in the release archives, not in the Git repository. Whoever built from the repository didn't run it. To be fair: the payload itself was in the repository, hidden in test files. Reviewing diffs doesn't catch everything.

But a splice comes from the repository, not from an archive someone built from it. And a local change to a dependency can't hide either: `status` shows the splice as ahead of its upstream.
