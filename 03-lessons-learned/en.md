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

|             | separate histories | files in the monorepo |
|-------------|:------------------:|:---------------------:|
| submodules  | ✓                  | ✗                     |
| git subtree | ✗                  | ✓                     |
| ?           | ✓                  | ✓                     |

## Only the files move, no commits

It's not that hard, really: we copy the other repository's files into a folder of the monorepo, and that's it:

![The files of a.git, src/parse.js and README.md, are copied into the monorepo's folder vendor/a/, next to app/main.js](only-the-files-move.svg)

No commits are exchanged. The monorepo doesn't get the other repository's history, and the other repository doesn't get the monorepo's. A fix in `vendor/a/` and the code in `app/` that calls it are one ordinary commit.

## `.splice` remembers the last sync

We only remember one thing: which commit of the other repository we last copied. It's similar to a gitlink, but it doesn't promise to be the checked-out commit. It's enough for it to be the last *synced* commit. A small file in the folder keeps it, along with the URL we know from `.gitmodules`:

```ini
# stays in the monorepo: a push leaves it out
[splice]
	# the sync point: the last synced commit, not a
	# checkout; the folder's files may have changed since
	commit = bafd496b1f4512a95b69464604f3da428aa9e33b
[upstream "origin"]
	# not a Git remote: a plain git push can't go there
	url = git@github.com:x/a.git
```

The file is committed, so it moves along with the folder, and rewriting commits can't lose it.

But it stays in the monorepo and never goes to the other repository. The other repository doesn't need to know that it's vendored anywhere. That's how I can vendor any repository, even one I can't write to.

And the URL isn't a Git remote. A plain `git push`, or an IDE's sync button, can't send the whole private monorepo there by mistake. Only `git splice push` goes there, with just the folder.

## A plain three-way merge is enough

In the meantime, both sides move on. To bring them together, a plain three-way merge is enough. Drawn as commits, with the other repository's files in `lib/`:

![Monorepo commits a to d, with HEAD at d and boundary at a, the clone of k; upstream commits k to n, theirs at n; ours is d prime, the rebuilt b prime and d prime on top of k, which is U(boundary) and base](before-pull-git-names.drawio.svg)

The base is `k`, the commit we last copied. Theirs is `n`. And ours is what the monorepo has done to the folder since: its commits `b` and `d`, copied onto `k`.

The sync point is the base. Git compares our files and theirs with it and takes the changes of both sides. We don't have to bring two histories into line as with `git subtree`; it's only about changes to files.

If different branches sync at different times, the sync point can conflict. But that's intended, and we resolve it the way we're used to in Git.
