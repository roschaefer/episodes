---
title: "Eine transitive Abhängigkeit aktualisieren"
description: "Ein Paketmanager kann eine Abhängigkeit einer Abhängigkeit selbst anheben, mit einem Override, der in eurem Projekt bleibt. git-splice pullt stattdessen den verschachtelten Splice, und das ändert den Splice drumherum: ein Commit für dessen Upstream."
topics: [git]
question: "Habt ihr schon mal eine transitive Abhängigkeit per Override angehoben? Ist der Fix je beim Paket dazwischen angekommen?"
docs: ../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/README.md
---

Eure App hängt von `a` ab, und `a` von `c`. `c` veröffentlicht einen Fix, aber `a` hat noch nicht aktualisiert. Warten müsst ihr nicht: Mit Paketmanagern könnt ihr eine transitive Abhängigkeit selbst anheben.

```text
npm     "overrides": { "c": "1.2.4" }
Yarn    "resolutions": { "c": "1.2.4" }
Cargo   cargo update -p c --precise 1.2.4
Go      go get c@v1.2.4
```

Jeder davon schreibt in euer eigenes Projekt: in die `package.json`, das Lockfile, die `go.mod`. Das Manifest von `a` bleibt, wie es ist, also bekommen alle anderen, die `a` nutzen, weiter das alte `c`. Der Override ist lokal.

## Dasselbe mit Splices

Das Szenario Diamond der Dokumentation zeigt das mit Splices. Die Apps `a` und `b` haben jeweils `c` eingespleißt, und das Monorepo hat beide Apps und auch `c`. Das Monorepo hat `c` in seinem eigenen `c/` repariert und den Fix gepusht, `f'`:

![Der Baum: das Monorepo bei f; a/ bei a1, mit c/ bei c1 darin; b/ bei b1, mit c/ bei c1 darin; c/ bei c1, dann f', durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-pushed-c.drawio.svg)

```console
$ git splice status
On branch main

  up to date  a
  behind 1    a/c
  up to date  b
  behind 1    b/c
  up to date  c
```

`a/c/` und `b/c/` sind hier die transitiven Abhängigkeiten. Niemand kopiert den Fix hinein: Er ist jetzt im Upstream der Bibliothek, also pullt jede Kopie ihn von dort, ohne auf die Apps zu warten. Ein Hook hält den Pull nach `a/c/` an, um zwischendurch hinzuschauen. Der Pull von `a/c/` ändert auch die Dateien von `a/`, also bekommt `a/` einen Commit, `pa'`, gestrichelt, denn der Upstream von `a` hat ihn noch nicht:

![Der Baum: das Monorepo bei pa; a/ bei a1, dann gestrichelt pa', mit c/ bei f' darin; b/ bei b1, mit c/ bei c1 darin; c/ bei c1, dann f', durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-pulled-a.drawio.svg)

```console
$ git splice pull a/c b/c --exec 'test "$GIT_SPLICE_EVENT" != after-merge'
ok   a/c fetched
ok   b/c fetched
ok   a/c: pulled 2f685c3
!!   --exec stopped pull at after-merge of a/c, what it did so far stays
     re-run pull to go on
```

## Kein Override, sondern ein Beitrag

Noch einmal gestartet, zieht `b/c/` nach, und `b/` bekommt sein `pb'`. Anders als ein Override ist das eine Änderung an den Apps selbst, und `status` sagt das auch:

![Der Baum: das Monorepo bei pb; a/ bei a1, dann gestrichelt pa', mit c/ bei f' darin; b/ bei b1, dann gestrichelt pb', mit c/ bei f' darin; c/ bei c1, dann f', durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-pulled.drawio.svg)

```console
$ git splice pull a/c b/c
ok   a/c fetched
ok   b/c fetched
ok   a/c: nothing to pull
ok   b/c: pulled 2f685c3
$ git splice status
On branch main

  ahead 1     a
  up to date  a/c
  ahead 1     b
  up to date  b/c
  up to date  c
```

Ein Push schickt sie an die Upstreams der Apps:

![Der Baum: das Monorepo bei pb; a/ bei a1, dann pa', durchgezogen, mit c/ bei f' darin; b/ bei b1, dann pb', durchgezogen, mit c/ bei f' darin; c/ bei c1, dann f', durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-end.drawio.svg)

Jetzt hat auch ein Klon von `a` für sich, ohne das Monorepo, das reparierte `c`:

```console
$ cat ../a-standalone/c/file.txt
c seed
c fix
```

Ein Override repariert mein Projekt. Der Pull eines verschachtelten Splices repariert das Paket dazwischen, für alle, die es nutzen.
