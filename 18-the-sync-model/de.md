---
title: "Das Sync-Modell"
description: "Ein paar Commits sagen, wo ein Splice steht: die Grenze B, der synchronisierte Commit U(H), der verfolgte Stand T und der Neubau R. Ein Pull und ein Push verschieben sie."
topics: [git]
question: "Welchen dieser Commits sollte git-splice euch direkter zeigen?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

Der Ordner eines Splices hat zwei Historien: die des Monorepos, wo er ein Ordner ist, und die seines Upstreams, wo er das ganze Repository ist. Um zu sagen, wo ein Splice steht, benennt git-splice ein paar Commits in beiden. Verfolgen wir sie durch einen Pull und einen Push.

## Vor dem Pull

![Monorepo-Commits a bis d, Upstream-Commits k bis n und die neu gebauten Commits b Strich und d Strich auf k: U(H) = U(B) = k](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull.drawio.svg)

H ist `HEAD`. B ist die Grenze, die letzte Synchronisation, ab der der Neubau beginnt. U(H) ist der synchronisierte Commit, den `.splice` festhält, hier `k`. T ist der Upstream-Branch, wie wir ihn zuletzt geholt haben. Und R ist der Neubau: die Commits des Ordners seit B, als Upstream-Commits.

## R und T

`status` vergleicht R und T. Beide beginnen bei `k`. R bringt `b'` und `d'` dazu, die ein Push senden würde, und T bringt `l`, `m` und `n`, die ein Pull holen würde:

```console
$ git splice status
On branch main

  ahead 2, behind 3  lib
$ git splice log lib
===  lib (main)
< d4da194 d  (Test <test@example.com>)
> df79a48 n  (Test <test@example.com>)
< 9ec734f b  (Test <test@example.com>)
> d34c417 m  (Test <test@example.com>)
> 5ba0fc7 l  (Test <test@example.com>)
```

## Nach dem Pull

Ein Pull ist ein Drei-Wege-Merge: Die Basis ist, wo R und T sich treffen, ours ist der Ordner, theirs ist T. Das Ergebnis ist ein gewöhnlicher Commit, `e`:

```console
$ git splice pull -m e lib
ok   lib fetched
ok   lib: pulled df79a48
```

In den Graphen kommt mit dem Pull `e` im Monorepo dazu:

![Dieselben Graphen nach einem Pull: Der Pull-Commit e hält n fest, also U(H) = n; B bleibt bei a, und U(B) = k; R ist e Strich, ein Merge aus dem neu gebauten d Strich und n](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/after-pull.drawio.svg)

`e` hält `n` als synchronisierten Commit fest. Aber sein Ordner enthält auch `b` und `d`, die noch nicht gepusht sind, also ist er keine Grenze: B bleibt bei `a`. Der Neubau von `e` ist ein Merge aus `d'` und `n`. Jetzt enthält R den Stand T: nichts mehr zu pullen, drei Commits zu pushen:

```console
$ git splice log lib
===  lib (main)
< 8430dba e  (Test <test@example.com>)
< d4da194 d  (Test <test@example.com>)
< 9ec734f b  (Test <test@example.com>)
```

## Nach dem Push

Ein Push sendet R. Er schreibt nichts ins Monorepo, also hält `pull --bump` den gepushten Commit als synchronisierten Commit fest, in einem neuen Commit `f`:

```console
$ git splice push lib
ok   lib: pushed 8430dba to main
$ git splice pull --bump -m f lib
ok   lib fetched
ok   lib: bumped the synced commit to 8430dba
$ git splice status
On branch main

  up to date  lib
```

![Nach Push und Bump: Der Bump-Commit f ist H und B, U(H) = U(B) = e Strich, und auch T und R zeigen auf e Strich](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/01-pushed/pushed-and-bumped.drawio.svg)

Der Ordner von `f` ist genau `e'`, also ist `f` die neue Grenze. Alles zeigt auf `e'`, und der Neubau hat nichts hinzuzufügen.
