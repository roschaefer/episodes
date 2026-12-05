---
title: "Building and testing dependencies"
description: "With its source in the checkout, a dependency's tests come along. You can run them with your toolchain, and run your tests before a change to it goes upstream."
topics: [git]
question: "Do you run your dependencies' tests? What would you need to start?"
docs: ../git-splice/docs/07-design/07-going-forward/02-package-managers.md
---

A package manager installs what a package publishes. Often that's without its tests, and sometimes it's built already. A splice has the dependency's whole repository, tests included. That opens three things.

First: run the dependency's tests in your monorepo, with your compiler, on your platform, with your patches. If `c` breaks with your toolchain, you see it before your app does:

```console untested
$ cd vendor/c && cargo test
```

Second, the other direction: before a change to `c` goes upstream, run the tests of everyone in the monorepo who uses `c`. Rust does that for its whole ecosystem: [crater](https://github.com/rust-lang/crater) builds and tests the crates on crates.io with a changed compiler, to find regressions before a release. A monorepo with splices has a small crater of its own.

Third, the build: one build tool sees all the source, across repository boundaries, with the same flags for everything, and it works offline, without a registry. Cargo and Go have that as an extra step, `cargo vendor` and `go mod vendor`. In a monorepo with splices, it's how it always is.
