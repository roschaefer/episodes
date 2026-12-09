---
title: "Verschachtelte Splices"
description: "Der Upstream eines Splices kann selbst git-splice nutzen. Die verschachtelte .splice ist nur eine seiner Dateien, also enthält jeder Neubau die Neubauten der Splices darunter, und Push geht bottom-up."
topics: [git]
question: "Habt ihr Repositories, die andere Repositories einbinden? Wie tief geht das?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

Der Upstream eines Splices kann selbst git-splice nutzen. Sagen wir, ich splice ein Repository `a` ein, und `a` hat ein anderes Repository unter `b/` eingespliced. Dann hat das Monorepo einen Splice in einem Splice: `vendor/a/` und `vendor/a/b/`.

## Rekursion

Einrichten muss das niemand. `b/.splice` ist eine von `a`s Dateien, wie jede andere. Also reist sie mit ihnen: Wenn ich `a` klone oder pulle, kommt sie im Monorepo an, und git-splice sieht dort einen zweiten Splice. Wenn ich `a` pushe, geht sie zurück, und im Repository von `a` ist `b/` wieder ein Splice.

In der Zeichnung hat jeder Splice eine Bahn, und die Bahnen sind verschachtelt wie die Ordner. Das Szenario Nested splices der Dokumentation baut diesen Zustand, und diese Befehle öffnen ihn in einer Sandbox:

![Das a des Monorepos; in der Bahn vendor/a/ die Upstream-Commits k und l von a; in vendor/a/b/, darin gezeichnet, der Upstream-Commit m von b, den die b/.splice von l festhält](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-splices.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/nested-splices Szenario: verschachtelte Splices
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/01-nested-splices
```

`a`s Commit `l` enthält `b/.splice`, und die hält `m` fest. Die `vendor/a/b/.splice` des Monorepos hält dasselbe `m` fest. Beide Repositories sind sich über den Zustand des unteren Splices einig.

Jedes Repository hält nur die Splices fest, die direkt in ihm liegen. Der eigene des Monorepos ist `vendor/a/`; der Splice darunter ist Sache von `a`:

```text
monorepo/
└── vendor/a/
    ├── .splice    vom Monorepo
    └── b/
        └── .splice    von a
```

## Eine Änderung, zwei Splices

Der Commit `n` des Monorepos ändert eine Datei in `vendor/a/b/`. Das ist auch eine Änderung in `vendor/a/`, also sind beide Splices voraus. Als Baum zeigt jede Zeile einen Splice: zuerst seinen synchronisierten Commit, den der Splice darüber festhält, und wo er eigene Commits hat, nach `…`, seinen rebuild. Die Wurzel ist der `HEAD` des Monorepos. Hier ist der rebuild beider Splices `n'`, die Kopie von `n`, gestrichelt: Noch hat sie kein Upstream:

![Der Baum: das Monorepo bei n; vendor/a/ bei l, dann gestrichelt n Strich; b/ bei m, dann ebenso](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-changed.drawio.svg)

```console
$ echo "b local" >>vendor/a/b/file.txt &&
>   git commit -q -a -m "n: b local"
$ git splice status
On branch main

  ahead 1  vendor/a
  ahead 1  vendor/a/b
```

## Ein Neubau enthält die darunter

Ein Push schickt rebuild, die Commits des Ordners, als Upstream-Commits neu gebaut. Der Neubau von `vendor/a/` kopiert jeden Commit, der den Ordner geändert hat. Dazu gehört auch die Änderung in `vendor/a/b/`, zusammen mit `b/.splice`.

Im Repository von `a` ist `b/` wieder ein Splice, um diese Änderung vor `m`. Dort neu gebaut, ergibt er genau den rebuild von `vendor/a/b/`, bis auf die Commit-IDs genau, denn derselbe Zustand ergibt immer denselben rebuild. Jeder Neubau enthält also die Neubauten der Splices darunter: Der rebuild von `vendor/a/` hält in `b/.splice` den rebuild von `vendor/a/b/` fest:

```text
rebuild von vendor/a/
├── file.txt
└── b/
    ├── .splice    commit = rebuild von vendor/a/b/
    └── file.txt
```

## `--exec`: die Rekursion anhalten

`push` geht die Splices einen nach dem anderen durch. `--exec` führt bei jedem Schritt einen Befehl aus, und `GIT_SPLICE_EVENT` sagt, welcher Schritt es ist. Schlägt der Befehl fehl, hält git-splice an, und was bis dahin geschehen ist, bleibt. Dieser hier hält nach dem ersten Push an: Das `n'` von `b/` ist durchgezogen, das von `vendor/a/` noch gestrichelt:

![Der Baum: das Monorepo bei n; vendor/a/ bei l, dann gestrichelt n Strich; b/ bei m, dann n Strich, durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-pushed-b.drawio.svg)

```console
$ git splice push --all --exec 'test "$GIT_SPLICE_EVENT" != after-push'
ok   vendor/a/b: pushed 8ba29ca to main
!!   --exec stopped push at after-push of vendor/a/b, what it did so far stays
     re-run push to go on
```

## `git splice push`: bottom-up

`b/` kam zuerst, und das ist Absicht. Dass jeder Neubau die darunter enthält, bestimmt die Reihenfolge: Bevor das Repository von `a` den rebuild von `vendor/a/` bekommt, muss das Repository von `b` den rebuild darin haben. Sonst hielte `a` Änderungen in `b/` fest, die `b` nicht hat. Noch einmal ausgeführt, bekommt auch der Upstream von `a` seine Kopie:

![Der Baum: das Monorepo bei n; vendor/a/ bei l, dann n Strich, durchgezogen; b/ bei m, dann ebenso](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/nested-pushed.drawio.svg)

```console
$ git splice push --all
ok   vendor/a/b: nothing to push
ok   vendor/a: pushed 7d86ca5 to main
```

## `git splice pull`: top-down

`pull` geht andersherum, top-down: Ein Pull von `a` kann eine neue `b/.splice` mitbringen, und die verschiebt den synchronisierten Commit des Splices darunter. git-splice sortiert die Splices selbst, egal in welcher Reihenfolge ich sie nenne.
