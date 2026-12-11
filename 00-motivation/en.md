---
title: "Motivation"
description: "Sometimes a folder in a monorepo has to be a repository of its own as well: a public project in a private monorepo, a vendored library, teams with their own CI."
topics: [git]
question: "Have you ever been in a similar situation? Have you had to decide between a monorepo and separate repos?"
---

I love monorepos.

## A monorepo versions everything together

All my code is in one place, one commit can change several projects at once, and I test them all together.

![The monorepo with the folders accounting, app, tools and website; a commit, outlined dashed, covers them all](everything-in-one-place.svg)

If a monorepo is possible, it is almost always the best choice. It keeps complexity low, and many problems go away by themselves. Several projects live side by side in the same repository, and every team has access to every project. But there are situations where, unfortunately, that doesn't work.

## A public folder in a private monorepo

![The private monorepo, with a lock, with the folders accounting and tools; tools is connected to the public tools.git, with an eye, where issues, pull requests and contributors come in](public-folder-in-a-private-monorepo.svg)

For example, I do "plain text accounting": my bookkeeping lives in the same repository as its reports. Now I want to publish the source code behind those reports as open source tools. Of course not the whole monorepo, only the folders with public source code.

Publishing the source code on GitHub once isn't enough. People open issues and pull requests, a bot updates the dependencies. Those commits have to come back into the monorepo, where I keep working on the tools next to everything else.

## A bug fix has to go upstream

![The folder vendor/lib in the monorepo goes to my fork lib-fork.git, and from there as a pull request to lib.git, which isn't mine](fix-goes-upstream.svg)

The other way round: my app uses a library that someone else maintains. I find a bug in it and want to fix it. So I copy the library's source into my monorepo, fix the bug there and test the bugfix together with my app.

Then the bugfix should go upstream. I don't own the library's repository, so the bugfix first has to reach a branch in my fork, as a library commit without any of my app's code. From there I can open a pull request.

## Each team wants its own CI

![A company with the folders team-a, team-b and team-c, each connected to its own repository with its own CI](every-team-its-own-ci.svg)

Some friends of mine work at large companies with many teams. They don't want to work in one monorepo, because they want separate CI pipelines. If the whole company worked in one monorepo, it would get quite messy, and the teams would block each other in CI.

## The workaround: two places to update

![The monorepo with app/ and the package project 1.2, and project.git with its CI, src/ and README.md; each has a commit of its own, outlined dashed, and a release goes from project.git to the package in the monorepo](two-repositories-to-maintain.svg)

The cause is the same in all three cases: a commit always covers the whole repository. So the common workaround keeps the project in a repository of its own, outside the monorepo. I clone it separately, and the monorepo only gets its releases.

But now I always have to keep two places up to date instead of one. A change to the app and the project takes two commits, and I can only test them together after a release.

In all three cases I'd like the best of both worlds: I can work in the monorepo or in the project's own repository, and the changes flow both ways.
