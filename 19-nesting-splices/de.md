---
title: "Verschachtelte Splices"
description: "Der Upstream eines Splices kann selbst git-splice nutzen. Die verschachtelte .splice ist nur eine seiner Dateien, also reist sie mit, und Pull geht von oben nach unten, Push von unten nach oben."
topics: [git]
question: "Habt ihr Repositories, die andere Repositories einbinden? Wie tief geht das?"
docs: ../git-splice/test/concepts/nesting/README.md
---

Der Upstream eines Splices kann selbst git-splice nutzen. Sagen wir, ich splice ein Repository `a` ein, und `a` hat ein anderes Repository unter `b/` eingespliced. Dann hat das Monorepo einen Splice in einem Splice: `vendor/a/` und `vendor/a/b/`.

## Nur eine weitere Datei

Einrichten muss das niemand. `b/.splice` ist eine von `a`s Dateien, wie jede andere. Also reist sie mit ihnen: Wenn ich `a` klone oder pulle, kommt sie im Monorepo an, und git-splice sieht dort einen zweiten Splice. Wenn ich `a` pushe, geht sie zurück, und im Repository von `a` ist `b/` wieder ein Splice.

In der Zeichnung hat jeder Splice eine Bahn, und die Bahnen sind verschachtelt wie die Ordner:

![Das a des Monorepos; in der Bahn vendor/a/ die Upstream-Commits k und l von a; in vendor/a/b/, darin gezeichnet, der Upstream-Commit m von b, den die b/.splice von l festhält](../git-splice/test/scenarios/05-nested-splices/01-nested-splices/nested-splices.drawio.svg)

`a`s Commit `l` enthält `b/.splice`, und die hält `m` fest. Die `vendor/a/b/.splice` des Monorepos hält dasselbe `m` fest. Beide Repositories sind sich über den Zustand des unteren Splices einig.

## Eine Änderung, zwei Splices

Eine Änderung in `vendor/a/b/` ist auch eine Änderung in `vendor/a/`. Also sind beide voraus:

```console
$ git splice status
On branch main

  ahead 1  vendor/a
  ahead 1  vendor/a/b
```

## Von oben nach unten und von unten nach oben

Deshalb kommt es auf die Reihenfolge an. `pull` geht von oben nach unten: Ein Pull von `a` kann eine neue `b/.splice` mitbringen, und die verschiebt den synchronisierten Commit des Splices darunter. Also kommt der obere Splice zuerst.

`push` geht von unten nach oben: Ein Push von `a` veröffentlicht `b/.splice`, und diese Datei darf keinen Commit nennen, den der Upstream von `b` noch nicht hat. Also kommt der untere Splice zuerst:

```console
$ git splice push vendor/a/b vendor/a
ok   vendor/a/b: pushed 701ab17 to main
ok   vendor/a: pushed b42292d to main
```

git-splice sortiert die Splices selbst, egal in welcher Reihenfolge ich sie nenne.
