---
title: "Das Sync-Modell"
description: "Ein paar Commits sagen, wo ein Splice steht: die Grenze B, der synchronisierte Commit U(H), der verfolgte Stand T und der Neubau R. Ein Pull und ein Push verschieben sie."
topics: [git]
question: "Welchen dieser Commits sollte git-splice euch direkter zeigen?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

Der Ordner eines Splices hat zwei Historien: die des Monorepos, wo er ein Ordner ist, und die seines Upstreams, wo er das ganze Repository ist. Um zu sagen, wo ein Splice steht, benennt git-splice ein paar Commits in beiden. Verfolgen wir sie durch einen Pull und einen Push.

## Das Kapitel Sync-Modell: vor dem Pull

![Monorepo-Commits a bis d, Upstream-Commits k bis n und die neu gebauten Commits b Strich und d Strich auf k: U(H) = U(B) = k](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull.drawio.svg)

H ist `HEAD`. B ist die Grenze, die letzte Synchronisation, ab der der Neubau beginnt. U(H) ist der synchronisierte Commit, den `.splice` festhält, hier `k`. T ist der Upstream-Branch, wie wir ihn zuletzt geholt haben. Und R ist der Neubau: die Commits des Ordners seit B, als Upstream-Commits.

Das Kapitel Sync-Modell der Dokumentation beginnt in diesem Zustand. Diese Befehle öffnen ihn in einer Sandbox, und jeder Befehl gibt dort aus, was ihr hier seht:

```console untested
# git-splice.roschaefer.de/docs/concepts/sync-model
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 03-concepts/02-sync-model
```

## `git splice boundary`

`boundary` druckt B. Hier ist das `a`, der Klon, denn seitdem hat niemand gepullt:

![Vor dem Pull, mit B und dem Commit a, auf den es zeigt, hervorgehoben](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-boundary.drawio.svg)

```console
$ export B=$(git splice boundary lib)
$ git show -s --format=%s $B
a
```

## `git splice rebuild`

`rebuild` druckt R, einen einzigen Commit: `d'`, den Neubau von `d`, mit dessen Nachricht:

![Vor dem Pull, mit R und dem Commit d Strich, auf den es zeigt, hervorgehoben](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-rebuild.drawio.svg)

```console
$ export R=$(git splice rebuild lib)
$ git show -s --format=%s $R
d
```

## `git splice status`

`status` vergleicht R und T und zählt, was beide seit `k` dazubringen: R zwei Commits, `b'` und `d'`, die ein Push senden würde, und T drei, `l`, `m` und `n`, die ein Pull holen würde:

![Vor dem Pull, mit den Commits hervorgehoben, die status zählt: b Strich, d Strich, l, m und n](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-status.drawio.svg)

```console
$ git splice status
On branch main

  ahead 2, behind 3  lib
```

## `git splice log --graph`

`log --graph` zeigt diese Commits, mit `k`, wo R und T sich treffen:

![Vor dem Pull, mit den Commits hervorgehoben, die log --graph zeigt: b Strich, d Strich, l, m, n und k, und R und T](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull-log-graph.drawio.svg)

```console
$ git splice log --graph lib
===  lib (main)
< d4da194 (R) d  (Test <test@example.com>)
< 9ec734f b  (Test <test@example.com>)
| > df79a48 (T) n  (Test <test@example.com>)
| > d34c417 m  (Test <test@example.com>)
| > 5ba0fc7 l  (Test <test@example.com>)
|/  
o ae8b31f k  (Test <test@example.com>)
```

## `git splice pull`

Ein Pull ist ein Drei-Wege-Merge: Die Basis ist, wo R und T sich treffen, ours ist der Ordner, theirs ist T. Das Ergebnis ist ein gewöhnlicher Commit, `e`, der in den Graphen im Monorepo dazukommt:

![Dieselben Graphen nach einem Pull: Der Pull-Commit e hält n fest, also U(H) = n; B bleibt bei a, und U(B) = k; R ist e Strich, ein Merge aus dem neu gebauten d Strich und n. Hervorgehoben sind die neuen Commits e und e Strich und die Namen, die sich bewegt haben: H, R und U(H)](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/after-pull-pull.drawio.svg)

```console
$ git splice pull -m e lib
ok   lib fetched
ok   lib: pulled df79a48
```

## `git splice log`

`e` hält `n` als synchronisierten Commit fest. Aber sein Ordner enthält auch `b` und `d`, die noch nicht gepusht sind, also ist er keine Grenze: B bleibt bei `a`. Der Neubau von `e` ist ein Merge aus `d'` und `n`. Jetzt enthält R den Stand T: nichts mehr zu pullen, drei Commits zu pushen:

![Nach dem Pull, mit den Commits hervorgehoben, die log zeigt: b Strich, d Strich und e Strich](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/after-pull-log.drawio.svg)

```console
$ git splice log lib
===  lib (main)
< 8430dba e  (Test <test@example.com>)
< d4da194 d  (Test <test@example.com>)
< 9ec734f b  (Test <test@example.com>)
```

## `git splice push`

Ein Push sendet `b'`, `d'` und `e'`. Sie sind jetzt upstream, nicht mehr gestrichelt, und T zeigt auf `e'`:

![Nach dem Push: e ist H, U(H) = n, B ist a, U(B) = k, und T und R zeigen auf e Strich. Hervorgehoben sind die gepushten Commits b Strich, d Strich und e Strich, nicht mehr gestrichelt, und T](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/01-pushed/pushed-push.drawio.svg)

```console
$ git splice push lib
ok   lib: pushed 8430dba to main
```

## `git splice pull --bump`

Der Push schreibt nichts ins Monorepo, also hält `pull --bump` den gepushten Commit als synchronisierten Commit fest, in einem neuen Commit `f`. Danach zeigt alles auf `e'`:

![Nach Push und Bump: Der Bump-Commit f ist H und B, U(H) = U(B) = e Strich, und auch T und R zeigen auf e Strich. Hervorgehoben sind f und die Namen, die sich bewegt haben](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/01-pushed/pushed-and-bumped-bump.drawio.svg)

```console
$ git splice pull --bump -m f lib
ok   lib fetched
ok   lib: bumped the synced commit to 8430dba
$ git splice status
On branch main

  up to date  lib
```

Der Ordner von `f` ist genau `e'`, also ist `f` die neue Grenze, und der Neubau hat nichts hinzuzufügen.
