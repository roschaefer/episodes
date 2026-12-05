---
title: "Updating a transitive dependency"
description: "A package manager can raise a dependency of a dependency on its own, with an override that stays in your project. git-splice pulls the nested splice instead, and that changes the splice around it: a commit for its upstream."
topics: [git]
question: "Have you ever overridden a transitive dependency? Did the fix make it back to the package in between?"
docs: ../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/README.md
---

Your app depends on `a`, and `a` depends on `c`. `c` releases a fix, but `a` hasn't updated yet. You don't have to wait: package managers let you raise a transitive dependency yourself.

```text
npm     "overrides": { "c": "1.2.4" }
Yarn    "resolutions": { "c": "1.2.4" }
Cargo   cargo update -p c --precise 1.2.4
Go      go get c@v1.2.4
```

Each of these writes into your own project: `package.json`, the lockfile, `go.mod`. `a`'s manifest stays as it is, so everyone else who uses `a` still gets the old `c`. The override is local.

## The same with splices

The docs scenario Diamond has it with splices. The apps `a` and `b` each have `c` spliced in, and the monorepo has both apps, and `c` too. The monorepo fixed `c` in its own `c/` and pushed the fix, `f'`:

![The tree: the monorepo at f; a/ at a1, with c/ at c1 in it; b/ at b1, with c/ at c1 in it; c/ at c1, then f', solid](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-pushed-c.drawio.svg)

```console
$ git splice status
On branch main

  up to date  a
  behind 1    a/c
  up to date  b
  behind 1    b/c
  up to date  c
```

`a/c/` and `b/c/` are the transitive dependencies here, and I can pull them directly, without waiting for the apps:

```console untested
$ git splice pull a/c b/c
```

## Not an override: a contribution

Pulling `a/c/` changes `a/`'s files too. So `a/` gets a commit, `pa'`, dashed, since `a`'s upstream doesn't have it yet:

![The tree: the monorepo at pa; a/ at a1, then dashed pa', with c/ at f' in it; b/ at b1, with c/ at c1 in it; c/ at c1, then f', solid](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-pulled-a.drawio.svg)

Unlike an override, that's a change to the app itself, and `status` says so:

```console
$ git splice status
On branch main

  ahead 1     a
  up to date  a/c
  ahead 1     b
  up to date  b/c
  up to date  c
```

A push sends it to the apps' upstreams:

![The tree: the monorepo at pb; a/ at a1, then pa', solid, with c/ at f' in it; b/ at b1, then pb', solid, with c/ at f' in it; c/ at c1, then f', solid](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-end.drawio.svg)

Now a clone of `a` on its own, without the monorepo, has the fixed `c` too:

```console
$ cat ../a-standalone/c/file.txt
c seed
c fix
```

An override fixes my project. Pulling a nested splice fixes the package in between, for everyone who uses it.
