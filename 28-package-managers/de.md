---
title: "Paketmanager"
description: "Verschachtelte Splices bilden einen Abhängigkeitsgraphen, wie Pakete. Aber ein Paketmanager verweist auf Pakete, und ein Splice enthält seine Dateien: Das entscheidet, was Diamanten und Zyklen bedeuten."
topics: [git]
question: "Wo hättet ihr lieber einen Verweis als eine Kopie? Und wo lieber eine Kopie als einen Verweis?"
docs: ../git-splice/docs/07-design/07-going-forward/02-package-managers.md
---

git-splice soll kein Paketmanager werden. Aber weil Splices sich verschachteln lassen, bilden sie einen Abhängigkeitsgraphen, und npm, Yarn oder Cargo haben viele der gleichen Probleme schon gelöst.

Vieles lässt sich direkt übertragen:

```text
Paketmanager                git-splice
Paketname                   Upstream
Versionsbereich, z.B. ^1.2  der Upstream-Branch des Splices
exakte Version im Lockfile  synchronisierter Commit in .splice
Abhängigkeiten              verschachtelte .splice
```

## Verweis oder Enthaltensein

Ein Unterschied entscheidet alles andere. Ein Paketmanager *verweist* auf Pakete. Er baut einen Graphen aus Namen und Versionen und installiert jedes Paket einmal, wo auch immer es gebraucht wird. Ein Splice *enthält* seine Dateien, und ein verschachtelter Splice ist Teil der Dateien des Splices darüber.

Nehmen wir einen Diamanten: Zwei Apps teilen sich eine Bibliothek, und das Monorepo hat die Apps und die Bibliothek selbst:

```text
   monorepo
    /  |  \
  a/   |   b/
    \  |  /
      c/
```

Ein Paketmanager installiert `c` einmal, wenn die Versionsbereiche es zulassen. Mit Splices hat das Monorepo die Bibliothek dreimal: unter `c/`, `a/c/` und `b/c/`, womöglich in verschiedenen Versionen. Jede Kopie ist echt, also hat jede App, für sich geklont, die Dateien der Bibliothek.

Ein Zyklus ist schlimmer. Ein Paketmanager kann ihn erlauben, denn ein Paket zu installieren, das schon installiert ist, tut nichts. Ein Splice, der sich selbst enthält, enthält sich immer wieder, ein endloser Baum aus Ordnern. Deshalb unterstützt git-splice keine Zyklen.

## Warum trotzdem enthalten

Das Enthaltensein ist der Sinn der Sache, kein Zufall. Jeder Upstream ist für sich vollständig, und jeder kann ihn ohne git-splice klonen. Und ich kann einen Splice an Ort und Stelle ändern und die Änderung zurückpushen. Ein Paketmanager kann ein Paket nur patchen oder eine lokale Kopie verlinken.

## Was man lernen könnte

Die *Zero Installs* von Yarn committen den Paket-Cache, damit ein frischer Klon ohne Installationsschritt läuft. Ein Splice hat das schon: Seine Dateien sind committet.

Umgekehrt könnte git-splice etwas lernen. `yarn dedupe --check` meldet Pakete, die sich eine Version teilen könnten. Eine Meldung über Kopien einer Bibliothek, die auseinandergelaufen sind, würde bei einem Diamanten helfen.
