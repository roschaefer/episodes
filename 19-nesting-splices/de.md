---
title: "Verschachtelte Splices"
description: "Der Upstream eines Splices kann selbst git-splice nutzen. Die verschachtelte .splice ist nur eine seiner Dateien, also enthält jeder Neubau die Neubauten der Splices darunter, und Push geht von unten nach oben."
topics: [git]
question: "Habt ihr Repositories, die andere Repositories einbinden? Wie tief geht das?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

Der Upstream eines Splices kann selbst git-splice nutzen. Sagen wir, ich splice ein Repository `a` ein, und `a` hat ein anderes Repository unter `b/` eingespliced. Dann hat das Monorepo einen Splice in einem Splice: `vendor/a/` und `vendor/a/b/`.

## Rekursion: nur eine weitere Datei

Einrichten muss das niemand. `b/.splice` ist eine von `a`s Dateien, wie jede andere. Also reist sie mit ihnen: Wenn ich `a` klone oder pulle, kommt sie im Monorepo an, und git-splice sieht dort einen zweiten Splice. Wenn ich `a` pushe, geht sie zurück, und im Repository von `a` ist `b/` wieder ein Splice.

In der Zeichnung hat jeder Splice eine Bahn, und die Bahnen sind verschachtelt wie die Ordner. Das Szenario Nested splices der Dokumentation baut diesen Zustand, und diese Befehle öffnen ihn in einer Sandbox:

![Das a des Monorepos; in der Bahn vendor/a/ die Upstream-Commits k und l von a; in vendor/a/b/, darin gezeichnet, der Upstream-Commit m von b, den die b/.splice von l festhält](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-splices.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/nested-splices
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/01-nested-splices
```

`a`s Commit `l` enthält `b/.splice`, und die hält `m` fest. Die `vendor/a/b/.splice` des Monorepos hält dasselbe `m` fest. Beide Repositories sind sich über den Zustand des unteren Splices einig.

## Eine Änderung, zwei Splices

Eine Änderung in `vendor/a/b/` ist auch eine Änderung in `vendor/a/`. Als Baum, mit dem Monorepo an der Wurzel, liegt der Commit `n` des Monorepos auf dem synchronisierten Commit jedes Splices, als Kopie `n'`, gestrichelt: Noch hat sie kein Upstream. Also sind beide voraus:

![Der Baum: das Monorepo bei n; vendor/a/ bei l, dann gestrichelt n Strich; b/ bei m, dann ebenso](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-changed.drawio.svg)

```console
$ git splice status
On branch main

  ahead 1  vendor/a
  ahead 1  vendor/a/b
```

## Ein Neubau enthält die darunter

Ein Push schickt R, die Commits des Ordners, als Upstream-Commits neu gebaut. Der Neubau von `vendor/a/` kopiert jeden Commit, der den Ordner geändert hat. Dazu gehört auch die Änderung in `vendor/a/b/`, zusammen mit `b/.splice`.

Im Repository von `a` ist `b/` wieder ein Splice, um diese Änderung vor `m`. Dort neu gebaut, ergibt er genau das R von `vendor/a/b/`, bis auf die Commit-IDs genau, denn derselbe Zustand ergibt immer dasselbe R. Jeder Neubau enthält also die Neubauten der Splices darunter.

## Von unten nach oben und von oben nach unten

Das bestimmt die Reihenfolge. `push` geht von unten nach oben: Bevor das Repository von `a` das R von `vendor/a/` bekommt, muss das Repository von `b` das R darin haben. Sonst hielte `a` Änderungen in `b/` fest, die `b` nicht hat. Ein Hook, der den Push anhält, sobald der Upstream von `b` seine Kopie hat, zeigt die Reihenfolge: Das `n'` von `b/` ist durchgezogen, das von `vendor/a/` noch gestrichelt:

![Der Baum: das Monorepo bei n; vendor/a/ bei l, dann gestrichelt n Strich; b/ bei m, dann n Strich, durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-pushed-b.drawio.svg)

```console
$ git splice push vendor/a/b vendor/a --exec 'test "$GIT_SPLICE_EVENT" != after-push'
ok   vendor/a/b: pushed 701ab17 to main
!!   --exec stopped push at after-push of vendor/a/b, what it did so far stays -- re-run push to go on
```

Noch einmal ausgeführt, bekommt auch der Upstream von `a` seine Kopie:

![Der Baum: das Monorepo bei n; vendor/a/ bei l, dann n Strich, durchgezogen; b/ bei m, dann ebenso](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-pushed.drawio.svg)

```console
$ git splice push vendor/a/b vendor/a
ok   vendor/a/b: nothing to push
ok   vendor/a: pushed f3a4007 to main
```

`pull` geht andersherum, von oben nach unten: Ein Pull von `a` kann eine neue `b/.splice` mitbringen, und die verschiebt den synchronisierten Commit des Splices darunter. git-splice sortiert die Splices selbst, egal in welcher Reihenfolge ich sie nenne.
