---
title: "Lessons learned"
description: "Copy the other repository's files into a folder, remember the last synced commit, and that commit is the base of a three-way merge."
topics: [git]
question: "What else would you need to keep two repositories in sync for good?"
docs: ../git-splice/docs/03-concepts/README.md
---

Neither Git submodules nor `git subtree` are a good way to keep two repositories in sync continuously.

## The best of both worlds

To combine the best of both worlds, we need separate histories, as with submodules. At the same time, the monorepo should contain the sub-repository's files, as with `git subtree`. That way, the standard commands like `git status` and `git log` keep working the way you're used to.

```text
              separate histories   files in the monorepo
submodules            ✓                      ✗
git subtree           ✗                      ✓
wanted                ✓                      ✓
```

## Just the files

It's not that hard, really: we copy the other repository's files into a folder of the monorepo, and that's it:

```text
a.git                         monorepo/
                              ├── app/
                              │   └── main.js
                              └── vendor/
.  ──────── copy ──────────►      └── a/
├── src/                              ├── src/
│   └── parse.js                      │   └── parse.js
└── README.md                         └── README.md
```

No commits are exchanged. The monorepo doesn't get the other repository's history, and the other repository doesn't get the monorepo's. A fix in `vendor/a/` and the code in `app/` that calls it are one ordinary commit.

## A sync point

We only remember one thing: which commit of the other repository we last copied. It's similar to a gitlink, but it doesn't promise to be the checked-out commit. It's enough for it to be the last *synced* commit. A small file in the folder keeps it, along with the URL we know from `.gitmodules`:

```text
[splice]
	commit = bafd496b1f4512a95b69464604f3da428aa9e33b
[upstream "origin"]
	url = git@github.com:x/a.git
```

The file is committed, so it moves along with the folder, and rewriting commits can't lose it.

But it stays in the monorepo and never goes to the other repository. The other repository doesn't need to know that it's vendored anywhere. That's how I can vendor any repository, even one I can't write to.

## A three-way merge

In the meantime, both sides move on. To bring them together, a plain three-way merge is enough:

```text
BASE     vendor/a/ as we last copied it
OURS     vendor/a/ in the monorepo, as it is now
THEIRS   a.git, as it is now
```

Drawn as commits, with the other repository's files in `lib/`:

![Monorepo commits a to d, with HEAD at d and boundary at a, the clone of k; upstream commits k to n, theirs at n; ours is d prime, the rebuilt b prime and d prime on top of k, which is U(boundary) and base](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-git-names.drawio.svg)

The base is `k`, the commit we last copied. Theirs is `n`. And ours is what the monorepo has done to the folder since: its commits `b` and `d`, copied onto `k`.

The sync point is the base. Git compares our files and theirs with it and takes the changes of both sides. We don't have to bring two histories into line as with `git subtree`; it's only about changes to files.

If different branches sync at different times, the sync point can conflict. But that's intended, and we resolve it the way we're used to in Git.
