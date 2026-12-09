---
title: "Git Subtree"
description: "git subtree fügt überflüssige Merge-Commits in die Git-Historie ein. Eine lineare Historie bekommt man damit nicht."
topics: [git]
question: "Habt ihr schon mal Git-Subtrees benutzt, um ein anderes Repository zu vendoren?"
docs: ../git-splice/docs/05-comparisons/01-git/02-git-subtree.md
---

Seit 2012 gibt es das Skript `git subtree`, das meist zusammen mit Git installiert wird. Damit importiert man die Commit-Historie eines anderen Repos in ein Monorepo.

## Subtree: die Historie importieren

So beschreibt es die Manpage:

```console untested
$ man git-subtree
NAME
     git-subtree - Merge subtrees together and split repository
     into subtrees

DESCRIPTION
     Subtrees allow subprojects to be included within a
     subdirectory of the main project, optionally including the
     subproject’s entire history.
```

Auch das ist ein vielversprechendes Konzept, denn dadurch leben alle Commits im selben Monorepo. Die Standardbefehle wie `git status` und `git log` funktionieren also so, wie man es gewohnt ist.

### Zwei Repositories mit 40 und 30 Commits

Wir schauen uns das an einem Beispiel an. Das Monorepo hat 40 Commits:

```console
$ git rev-list --count HEAD
40
$ git fetch -q https://git.example.com/lib.git main &&
>   git rev-list --count FETCH_HEAD
30
```

### `git subtree add` fügt es hinzu

Wir fügen das andere Repository mit `git subtree` hinzu:

```console
$ git subtree add --prefix=vendor/lib \
>   https://git.example.com/lib.git main
git fetch https://git.example.com/lib.git main
From $COMPARISON/upstream/lib
 * branch            main       -> FETCH_HEAD
Added dir 'vendor/lib'
```

### Die ganze Historie kommt mit

`git subtree` zieht dabei die gesamte Historie des anderen Repos mit ins Monorepo. Danach hat das Monorepo 71 Commits:

```console
$ git rev-list --count HEAD
71
$ git log --graph --format=%s -4
*   Add 'vendor/lib/' from commit 'bafd496b1f4512a95b69464604f3da428aa9e33b'
|\  
| * lib commit 30
| * lib commit 29
| * lib commit 28
```

Aber will ich das überhaupt? In einem Monorepo, in das ich ein anderes Repository vendore, brauche ich dessen Commits gar nicht. Ich will das Repository einfach nur hineinkopieren. Eventuell schreibe ich danach noch Code, der es mit meiner App verdrahtet. Dieser Teil gehört in die Historie des Monorepos, denn das ist die Integration.

## Noch einmal, mit `--squash`

`git subtree` bringt auch eine Option mit, die Historie des anderen Repos zu squashen. Zurück zum Monorepo vor dem Subtree, mit seinen 40 Commits:

```console
$ git rev-list --count HEAD
40
$ git subtree add --squash --prefix=vendor/lib \
>   https://git.example.com/lib.git main
git fetch https://git.example.com/lib.git main
From $COMPARISON/upstream/lib
 * branch            main       -> FETCH_HEAD
Added dir 'vendor/lib'
$ git rev-list --count HEAD
42
```

Statt 71 hat das Monorepo danach nur 42 Commits.

### Zwei Commits statt einem

Allerdings versteht `git subtree` unter `--squash` etwas Eigenartiges. Statt eines einzigen Commits squasht es nur das andere Repository zu einem Commit *q*, und ein Merge-Commit *s* des Monorepos joint ihn ein. Es entstehen also immer zwei Commits statt einem:

![Die Commits a und s des Monorepos in einer Reihe, und q, ein Commit ohne Eltern, als zweiter Elternteil von s](../git-splice/docs/05-comparisons/01-git/git-subtree-squash-add.drawio.svg)

### Split durchsucht die ganze Historie

Weil dann die Historie fehlt, muss `git subtree` bei jedem Push neu berechnen, welche Commits das andere Repository noch nicht kennt. Seine Synchronisationspunkte merkt es sich in den Commit-Nachrichten. Die Nachricht von *q* nennt aber nur den Commit des anderen Repos, keinen Commit des Monorepos.

Sagen wir, *c* und *e* fixen das Sub-Repository, *b* und *d* ändern die App. Um *c* und *e* zu finden, durchsucht `git subtree split` auf einmal die gesamte Historie des Monorepos. Hier sind das 46 Commits, denn *a* steht für 40 App-Commits, und nur zwei davon zählen:

![Die Commits a, s, b, c, d und e des Monorepos in einer Reihe, und q als zweiter Elternteil von s. Alle sind grau, weil split sie durchläuft, und c und e sind orange umrandet, weil es sie findet](../git-splice/docs/05-comparisons/01-git/git-subtree-split-walks.drawio.svg)

Nur mit `--squash` skaliert das nicht.

## `--rejoin` merkt sich zwei Referenzen

Dieses Problem soll ein weiteres Flag lösen, `--rejoin`. Damit erzeugt `git subtree` zwei zusätzliche Commits: *r* und den Merge *j*. Die Nachricht von *j* hält zwei Referenzen fest:

```console
$ git subtree split --rejoin --squash --prefix=vendor/lib
Merge made by the 'ort' strategy.
48108daa0f798109c3e672ed47a7de6204cf4e02
$ git log -1 --format=%b
git-subtree-dir: vendor/lib
git-subtree-mainline: 9d3cc6061455cb38432ce9846218e1227e4771be
git-subtree-split: 48108daa0f798109c3e672ed47a7de6204cf4e02

$ git log --oneline -1 HEAD^
9d3cc60 lib fix 2
```

### Zwei Commits pro Pull, zwei pro `--rejoin`

Die beiden genannten sind *e*, der Commit des Monorepos, von dem aus gesplittet wurde, und *e'*, der Commit, den `split` aus *c* und *e* für die Bibliothek gemacht hat, zusammen mit *c'*. Diese beiden soll die Bibliothek bekommen. Aber *j* holt auch *r* herein, eine gesquashte Kopie von *e'*. So bekommt das Monorepo zwei Commits, die keine seiner Dateien ändern. Das ist der Preis: Ähnlich wie bei Submodulen entstehen Commits, die sich völlig überflüssig anfühlen. Mit `--squash` entstehen bei jedem Pull zwei, wie *q* und *s*, mit `--rejoin` bei jedem Push zwei weitere, *r* und *j*. Ein Pull und ein Push: vier Commits:

![Die Commits a, s, b, c, d, e und j des Monorepos in einer Reihe. Darunter das gesquashte q als zweiter Elternteil von s, und r, auf q aufbauend, als zweiter Elternteil von j. Darunter l, c' und e' der Bibliothek. Die Nachricht von j nennt e, als git-subtree-mainline, und e', als git-subtree-split. q und s sind grün gefüllt, weil add oder pull --squash sie anlegt, r und j violett, weil split --rejoin sie anlegt](../git-splice/docs/05-comparisons/01-git/git-subtree-rejoin.drawio.svg)

### `split` durchsucht nur noch die Commits ab `e`

Danach durchläuft `split` nur noch die Commits ab *e*. Nach zwei weiteren Commits *g* und *h* sind das fünf:

![Die Commits a, s, b, c, d, e, j, g und h des Monorepos in einer Reihe. Darunter q als zweiter Elternteil von s, und r, auf q aufbauend, als zweiter Elternteil von j. e, r, j, g und h sind grau, weil split sie durchläuft, und h ist orange umrandet, weil es ihn findet. Die Nachricht von j nennt e](../git-splice/docs/05-comparisons/01-git/git-subtree-rejoin-walks.drawio.svg)

### Die Historie wird unlesbar

Die Historie sieht entsprechend durcheinander aus. Hier sind es drei Sub-Repositories, zweimal in derselben Reihenfolge gepullt oder gepusht. Dafür braucht es kein `--rejoin`: Schon regelmäßige Pulls mit `--squash` flechten die Historie genauso:

![Die Historie des Monorepos mit Merges für drei Sub-Repositories x, y und z, zweimal in derselben Reihenfolge gepullt oder rejoined. Die gesquashten Commits jedes Sub-Repos bilden eine eigene Reihe, und die Pfeile von y und z zu ihren Merges kreuzen die Reihen darüber](../git-splice/docs/05-comparisons/01-git/git-subtree-rejoin-three.drawio.svg)

Dieses Muster habe ich gesehen, als ich mein Tool zunächst auf `git subtree` aufgebaut hatte.

Weil die Synchronisationspunkte nur in den Commit-Nachrichten stehen, gehen sie verloren, sobald ein Rewrite Commits zusammenfasst, etwa beim Squash-Merge eines Pull Requests. Dann durchsucht `split` wieder die gesamte Historie.

All das zeigt: `git subtree` ist das falsche Werkzeug, wenn man zwei Repositories mit unterschiedlichen Historien hin und her synchronisieren möchte. Gut geeignet ist es dagegen, wenn man aus zwei Repositories eins machen möchte. Das ist in unserem Anwendungsfall aber nicht so.
