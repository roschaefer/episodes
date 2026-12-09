---
title: "Checking out mirrors once"
description: "Git stores identical files once, but its checkout writes every copy. Splices with the same id are meant to be the same, which a version control system could use to check them out once."
topics: [git]
question: "Should a change to one mirror show up in the others right away, or only after a push and a pull?"
docs: ../git-splice/docs/07-design/07-going-forward/01-mirrors.md
---

In the docs scenario Diamond, the monorepo has the library three times. In the repository, that costs almost nothing.

Git stores a file by its content, so the three `file.txt` are one object:

```console
$ git ls-tree -r --abbrev=7 --format='%(objectname) %(path)' HEAD -- c a/c b/c
10b4956 a/c/.splice
3436b98 a/c/file.txt
cb3b983 b/c/.splice
3436b98 b/c/file.txt
b6f8f56 c/.splice
3436b98 c/file.txt
```

The checkout doesn't share them: it writes all three. A big dependency, used in many places, takes up the disk once for every copy, and a build may compile each.

## How others share files

pnpm keeps each file once, in a store, and hard-links it into every `node_modules` folder. A hard link is the same file, though: an edit to one copy edits all of them. That's fine for packages nobody edits, and wrong for copies that are meant to differ.

Copy-on-write fits those better. Btrfs, XFS and APFS can clone a file, so that both copies share their disk blocks until one of them is written. Git doesn't do that yet.

## What the id adds

Splices with the same id, mirrors, are meant to have the same files. For them, the hard link's behavior is the point: one folder, shown at two paths, where a change shows up in both at once. A version control system that knew the splice id could check mirrors out once. Today, mirrors are kept alike by a push and a pull, and they may differ while you work.
