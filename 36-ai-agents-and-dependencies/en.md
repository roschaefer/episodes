---
title: "AI agents and dependencies"
description: "An AI agent that has the dependencies' source reads the version you build, not one it remembers. It can fix a dependency where it is. And whatever a dependency says to it comes along with every update."
topics: [git]
question: "Do you let an agent read your dependencies' code? What do you check before it does?"
docs: ../git-splice/docs/07-design/07-going-forward/02-package-managers.md
---

An AI agent working on your app needs a dependency's API. Without its source, it goes by what it learned in training, maybe from another version, or it searches the web. With the source in the checkout, it reads the version you build.

That works without network, too, in a sandbox. And it has to be tracked: many agents search with tools like ripgrep, which skip what `.gitignore` ignores. To them, a `node_modules` folder isn't there. A splice is tracked, so it is.

If the agent finds a bug in the dependency, it can fix it where it is, test it with your app, and the fix goes upstream with a push of the splice, reviewed like any other change:

```console untested
$ git splice push vendor/c
```

## Comments are input, too

There's a catch. The dependency's comments and docs become part of what the agent reads. Text written for a model, a prompt injection, arrives with every update. So the review from the previous episode isn't just for people: an update's diff is also what your agents will read next.
