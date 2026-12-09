---
title: "Abhängigkeiten bauen und testen"
description: "Liegt ihr Quellcode im Checkout, kommen die Tests einer Abhängigkeit mit. Ihr könnt sie mit eurer Toolchain laufen lassen, und eure Tests, bevor eine Änderung daran upstream geht."
topics: [git]
question: "Lasst ihr die Tests eurer Abhängigkeiten laufen? Was bräuchtet ihr, um damit anzufangen?"
docs: ../git-splice/docs/07-design/07-going-forward/02-package-managers.md
---

Ein Paketmanager installiert, was ein Paket veröffentlicht. Oft ist das ohne seine Tests, und manchmal schon gebaut. Ein Splice hat das ganze Repository der Abhängigkeit, Tests inklusive. Das eröffnet drei Dinge.

Erstens: Die Tests der Abhängigkeit in eurem Monorepo laufen lassen, mit eurem Compiler, auf eurer Plattform, mit euren Patches. Wenn `c` mit eurer Toolchain kaputtgeht, seht ihr es vor eurer App:

```console untested
$ cd vendor/c && cargo test
```

Zweitens, die andere Richtung: Bevor eine Änderung an `c` upstream geht, die Tests aller im Monorepo laufen lassen, die `c` nutzen. Rust macht das für sein ganzes Ökosystem: [crater](https://github.com/rust-lang/crater) baut und testet die Crates auf crates.io mit einem geänderten Compiler, um Regressionen vor einem Release zu finden. Ein Monorepo mit Splices hat seinen eigenen kleinen crater.

Drittens, der Build: Ein Build-Tool sieht den ganzen Quellcode, über Repository-Grenzen hinweg, mit denselben Flags für alles, und es funktioniert offline, ohne Registry. Cargo und Go haben das als zusätzlichen Schritt, `cargo vendor` und `go mod vendor`. In einem Monorepo mit Splices ist es immer so.
