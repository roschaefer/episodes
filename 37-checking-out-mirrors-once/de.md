---
title: "Mirrors einmal auschecken"
description: "Git speichert gleiche Dateien einmal, aber sein Checkout schreibt jede Kopie. Splices mit derselben Id sollen gleich sein, und das könnte ein Versionskontrollsystem nutzen, um sie einmal auszuchecken."
topics: [git]
question: "Soll eine Änderung an einem Mirror sofort in den anderen auftauchen, oder erst nach einem Push und einem Pull?"
docs: ../git-splice/docs/07-design/07-going-forward/01-mirrors.md
---

Im Szenario Diamond der Dokumentation hat das Monorepo die Bibliothek dreimal. Im Repository kostet das fast nichts.

Git speichert eine Datei nach ihrem Inhalt, also sind die drei `file.txt` ein Objekt:

```console
$ git ls-tree -r --abbrev=7 --format='%(objectname) %(path)' HEAD -- c a/c b/c
10b4956 a/c/.splice
3436b98 a/c/file.txt
cb3b983 b/c/.splice
3436b98 b/c/file.txt
b6f8f56 c/.splice
3436b98 c/file.txt
```

Der Checkout teilt sie nicht: Er schreibt alle drei. Eine große Abhängigkeit, an vielen Stellen genutzt, belegt die Platte für jede Kopie, und ein Build kompiliert womöglich jede.

## Wie andere Dateien teilen

pnpm hält jede Datei einmal, in einem Store, und verlinkt sie per Hardlink in jeden `node_modules`-Ordner. Ein Hardlink ist aber dieselbe Datei: Eine Änderung an einer Kopie ändert alle. Das ist in Ordnung für Pakete, die niemand ändert, und falsch für Kopien, die sich unterscheiden dürfen.

Copy-on-Write passt dazu besser. Btrfs, XFS und APFS können eine Datei klonen, sodass beide Kopien ihre Blöcke auf der Platte teilen, bis eine davon geschrieben wird. Git macht das noch nicht.

## Was die Id hinzufügt

Splices mit derselben Id, Mirrors, sollen dieselben Dateien haben. Für sie ist das Verhalten des Hardlinks gerade richtig: ein Ordner, an zwei Pfaden gezeigt, in dem eine Änderung in beiden zugleich auftaucht. Ein Versionskontrollsystem, das die Splice-Id kennt, könnte Mirrors einmal auschecken. Heute hält man Mirrors mit einem Push und einem Pull gleich, und während man arbeitet, dürfen sie sich unterscheiden.
