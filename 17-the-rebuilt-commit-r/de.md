---
title: "Der neu gebaute Commit R"
description: "Ein Push kann die Commits des Monorepos nicht schicken, also baut git-splice sie als Upstream-Commits neu: jedes Mal aus HEAD berechnet, nie gespeichert und immer gleich."
topics: [git]
question: "Was würdet ihr prüfen, bevor ihr eine Historie pusht, die für euch neu gebaut wurde?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

Wenn ich einen Splice pushe, bekommt sein Upstream neue Commits. Aber welche? Die Commits des Monorepos selbst können dort nicht hin. Sie haben das Layout des Monorepos, mit allen anderen Projekten darin, und die Historie des Monorepos als Eltern. Beides hat der Upstream nie gesehen.

## R, der Neubau

Also baut git-splice sie neu. Es nimmt die Commits des Monorepos seit der letzten Synchronisation und kopiert jeden, der den Ordner geändert hat, als Upstream-Commit: nur die Dateien des Ordners, ohne `.splice`, mit demselben Autor, Datum und derselben Nachricht, auf den Commit, mit dem wir zuletzt synchronisiert haben.

In dieser Zeichnung ist links das Monorepo und rechts der Upstream von `lib/`:

![Monorepo-Commits a bis d, Upstream-Commits k bis n und die neu gebauten Commits b' und d' auf k](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull.drawio.svg)

`b` und `d` ändern `lib/`, `c` nicht. Der Neubau R besteht also aus `b'` und `d'`, auf `k`, dem synchronisierten Commit. Das schickt ein Push.

## Nie gespeichert

R wird nirgends gespeichert. git-splice berechnet es jedes Mal aus `HEAD`, und derselbe `HEAD` ergibt immer dasselbe R, bis auf die Commit-IDs genau. Commits, die ich einmal gepusht habe, werden also identisch neu gebaut, und der nächste Push ist ein Fast-Forward.

Deshalb hält `.splice` auch nie einen Commit des Monorepos fest. Ein Rebase oder ein Squash-Merge würde so eine ID wertlos machen. Es hält nur den Upstream-Commit fest, mit dem wir synchronisiert haben.

## R vor dem Push anschauen

R ist ein ganz normaler Commit, also kann ich ihn mit normalem Git anschauen, bevor irgendetwas meinen Rechner verlässt:

```console
$ git log --oneline "$(git splice rebuild vendor/pkg-a)"
2d02eb8 pkg-a: a local fix
703b936 pkg-a: a second commit, after the clone
9bb866a pkg-a: seed
```

## Die Historie im Worktree umschreiben

Der Neubau hat das Layout des Upstreams. Ich checke ihn in einem eigenen Worktree ohne Branch aus und formuliere dort die letzte Commit-Nachricht um. Die Dateien bleiben gleich:

```sh
rebuilt=$(git splice rebuild vendor/pkg-a)
git worktree add --detach ../edited "$rebuilt"
cd ../edited
git commit --amend -m "pkg-a: fix the parser"
```

Das ändert nur die neu gebaute Historie. Das Monorepo behält seine ursprünglichen Commits. Mit einem interaktiven Rebase könnte ich im Worktree auch noch nicht veröffentlichte Commits zusammenfassen, solange die Dateien am Ende gleich bleiben.

## Den bearbeiteten Commit pushen

Ich merke mir den bearbeiteten Commit und wechsle zurück ins Monorepo. Dort veröffentliche ich den bearbeiteten Commit des Worktrees statt des ursprünglichen Neubaus und halte ihn danach als neuen Synchronisationspunkt fest:

```sh
edited=$(git rev-parse HEAD)
cd -
git splice push --rebuilt-commit "$edited" vendor/pkg-a
git splice pull --bump vendor/pkg-a
git worktree remove ../edited
```

Der Push prüft, dass der bearbeitete Commit die Dateien des Splices hat und den synchronisierten Commit enthält. Vor der nächsten Änderung hält `pull --bump` den gepushten Commit fest. Künftige Neubauten setzen dort an, statt die ursprüngliche Historie erneut zu veröffentlichen.
