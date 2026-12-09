---
title: "rebuild, der neu gebaute Commit"
description: "Ein Push kann die Commits des Monorepos nicht schicken, also baut git-splice sie als Upstream-Commits neu: jedes Mal aus HEAD berechnet, nie gespeichert und immer gleich."
topics: [git]
question: "Was würdet ihr prüfen, bevor ihr eine Historie pusht, die für euch neu gebaut wurde?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

Wenn ich einen Splice pushe, bekommt sein Upstream neue Commits. Aber welche? Die Commits des Monorepos selbst können dort nicht hin. Sie haben das Layout des Monorepos, mit allen anderen Projekten darin, und die Historie des Monorepos als Eltern. Beides hat der Upstream nie gesehen.

## rebuild, der Neubau

Also baut git-splice sie neu. Es nimmt die Commits des Monorepos seit der letzten Synchronisation und kopiert jeden, der den Ordner geändert hat, als Upstream-Commit: nur die Dateien des Ordners, ohne `.splice`, mit demselben Autor, Datum und derselben Nachricht, auf den Commit, mit dem wir zuletzt synchronisiert haben.

Das ist das ours des Three-Way-Merges aus den Lessons Learned: `b` und `d` ändern `lib/`, `c` nicht. Der Neubau, rebuild, besteht also aus `b'` und `d'`, auf `k`, dem synchronisierten Commit. Das schickt ein Push.

## Nie gespeichert

rebuild wird nirgends gespeichert. git-splice berechnet ihn jedes Mal aus `HEAD`, und derselbe `HEAD` ergibt immer denselben rebuild, bis auf die Commit-IDs genau. Commits, die ich einmal gepusht habe, werden also identisch neu gebaut, und der nächste Push ist ein Fast-Forward.

Deshalb hält `.splice` auch nie einen Commit des Monorepos fest. Ein Rebase oder ein Squash-Merge würde so eine ID wertlos machen. Es hält nur den Upstream-Commit fest, mit dem wir synchronisiert haben.

## rebuild ist ein ganz normaler Commit

rebuild ist ein ganz normaler Commit, also kann ich ihn mit normalem Git anschauen, bevor irgendetwas meinen Rechner verlässt:

```console
$ git log --oneline "$(git splice rebuild vendor/pkg-a)"
2d02eb8 pkg-a: a local fix
703b936 pkg-a: a second commit, after the clone
9bb866a pkg-a: seed
```

## `git worktree`: rebuild im Layout des Upstreams

Sagen wir, mein letzter Commit nennt ein internes Ticket, `INTERNAL-123`, das nicht upstream landen soll. Der Neubau hat das Layout des Upstreams, also checke ich ihn in einem eigenen Worktree ohne Branch aus:

```console
$ export rebuilt=$(git splice rebuild vendor/pkg-a)
$ git worktree add -q --detach ../edited $rebuilt
$ cd ../edited
$ ls
file.txt
$ git log --oneline -1
b45e8d3 pkg-a: fix INTERNAL-123
```

Der Prompt nennt jetzt den Worktree. Seine Dateien liegen oben, wie im Upstream, nicht unter `vendor/pkg-a/`. Und sein letzter Commit nennt noch das Ticket.

## rebuild lässt sich beliebig bearbeiten

rebuild ist ein ganz normaler Commit, also funktioniert hier alles, was Git mit einem Commit kann. Ich formuliere ihn um, und die Dateien bleiben gleich:

```console
$ git commit -q --amend -m "pkg-a: fix the parser"
$ git log --oneline -1
f3dbe32 pkg-a: fix the parser
$ git diff --quiet $rebuilt && echo "same files"
same files
$ export edited=$(git rev-parse HEAD)
$ cd ../monorepo
```

Das ändert nur die neu gebaute Historie. Das Monorepo behält seine ursprünglichen Commits. Mit einem interaktiven Rebase könnte ich im Worktree auch noch nicht veröffentlichte Commits zusammenfassen, solange die Dateien am Ende gleich bleiben.

## `--rebuilt-commit` pusht unsere Fassung

Zurück im Monorepo zeigt `git splice log` den Commit mit dem Ticket, den ein einfacher Push veröffentlichen würde. Stattdessen pushe ich den bearbeiteten Commit des Worktrees:

```console
$ git splice log vendor/pkg-a
===  vendor/pkg-a (main)
< b45e8d3 pkg-a: fix INTERNAL-123  (Walkthrough <walkthrough@example.com>)
$ git splice push --rebuilt-commit $edited vendor/pkg-a
ok   vendor/pkg-a: pushed f3dbe32 to main
??   vendor/pkg-a: record f3dbe32 as the synced commit before the next change to it
     git splice pull --bump vendor/pkg-a
$ git splice log vendor/pkg-a
```

Der Push prüft, dass der bearbeitete Commit die Dateien des Splices hat und den synchronisierten Commit enthält. Der Upstream bekommt die neue Nachricht, und `git splice log` hat nichts mehr zu veröffentlichen.

## `pull --bump` speichert den Sync

Wie jeder Push hält auch dieser keinen Synchronisationspunkt fest, und das Monorepo hat weiterhin den ursprünglichen Commit. Vor der nächsten Änderung hält `pull --bump` den gepushten Commit fest. Künftige Neubauten setzen dort an, statt die ursprüngliche Historie erneut zu veröffentlichen:

```console
$ git splice pull --bump vendor/pkg-a
ok   vendor/pkg-a fetched
ok   vendor/pkg-a: recorded f3dbe32 as the synced commit
     the folder already has its files
$ git worktree remove ../edited
```
