---
title: "Lessons Learned"
description: "Die Dateien des anderen Repos in einen Ordner kopieren, den zuletzt synchronisierten Commit merken, und dieser Commit ist die Basis eines Three-Way-Merges."
topics: [git]
question: "Was bräuchtet ihr noch, um zwei Repositories dauerhaft zu synchronisieren?"
docs: ../git-splice/docs/03-concepts/README.md
---

Weder Git-Submodule noch `git subtree` sind eine gute Lösung, um zwei Repositories kontinuierlich miteinander zu synchronisieren.

## Das Beste aus beiden Welten

Um das Beste aus beiden Welten zu kombinieren, brauchen wir getrennte Historien, wie bei Submodulen. Gleichzeitig soll das Monorepo die Dateien des Sub-Repos enthalten, wie bei `git subtree`. Dadurch funktionieren die Standardbefehle wie `git status` und `git log` weiterhin so, wie man es gewohnt ist.

|             | getrennte Historien | Dateien im Monorepo |
|-------------|:-------------------:|:-------------------:|
| Submodule   | ✓                   | ✗                   |
| git subtree | ✗                   | ✓                   |
| ?           | ✓                   | ✓                   |

## Nur die Dateien wandern, keine Commits

Das ist doch nicht so schwierig: Wir kopieren die Dateien des anderen Repos in einen Ordner des Monorepos, und fertig:

![Die Dateien von a.git, src/parse.js und README.md, werden in den Ordner vendor/a/ des Monorepos kopiert, neben app/main.js](only-the-files-move.svg)

Es werden keine Commits ausgetauscht. Das Monorepo bekommt nicht die Historie des anderen Repos, und das andere Repo nicht die des Monorepos. Ein Fix in `vendor/a/` und der Code in `app/`, der ihn aufruft, sind ein ganz normaler Commit.

## `.splice` merkt sich den letzten Sync

Wir merken uns nur eines: welchen Commit des anderen Repos wir zuletzt kopiert haben. Er ähnelt einem Gitlink, verspricht aber nicht, dass es sich um den ausgecheckten Commit handelt. Es reicht, wenn es der zuletzt *synchronisierte* Commit ist. Eine kleine Datei im Ordner hält ihn fest, zusammen mit der URL, die wir aus `.gitmodules` kennen:

```ini
# bleibt im Monorepo: ein Push lässt sie weg
[splice]
	# der Synchronisationspunkt: der zuletzt synchronisierte
	# Commit, kein Checkout; die Dateien des Ordners können
	# sich seitdem geändert haben
	commit = bafd496b1f4512a95b69464604f3da428aa9e33b
[upstream "origin"]
	# kein Git-Remote: ein normales git push kommt nicht dorthin
	url = git@github.com:x/a.git
```

Die Datei ist eingecheckt. So zieht sie immer mit dem Ordner mit, und Rewrites der Commits können sie nicht verlieren.

Sie bleibt aber im Monorepo und wandert nie ins andere Repository. Das andere Repository muss nicht wissen, dass es irgendwo gevendort wird. Nur so kann ich jedes beliebige Repository vendoren, auch eines, auf das ich keinen Schreibzugriff habe.

Und die URL ist kein Git-Remote. Ein normales `git push` oder der Sync-Knopf einer IDE kann nicht versehentlich das ganze private Monorepo dorthin schicken. Nur `git splice push` geht dorthin, und zwar nur mit dem Ordner.

## Ein normaler Three-Way-Merge genügt

In der Zwischenzeit entwickeln sich beide Seiten weiter. Um sie zusammenzubringen, reicht ein ganz normaler Three-Way-Merge. Als Commits gezeichnet, mit den Dateien des anderen Repos in `lib/`:

![Monorepo-Commits a bis d, HEAD bei d und boundary bei a, dem Klon von k; Upstream-Commits k bis n, theirs bei n; ours ist d Strich, die neu gebauten b Strich und d Strich auf k, das U(boundary) und base ist](before-pull-git-names.drawio.svg)

Die Basis ist `k`, der Commit, den wir zuletzt kopiert haben. Theirs ist `n`. Und ours ist, was das Monorepo seitdem am Ordner gemacht hat: seine Commits `b` und `d`, auf `k` kopiert.

Der Synchronisationspunkt ist die Basis. Git vergleicht unsere und ihre Dateien mit ihr und übernimmt die Änderungen beider Seiten. Wir müssen nicht zwei Historien in Einklang bringen wie bei `git subtree`, es geht nur um Dateiänderungen.

Synchronisieren verschiedene Branches zu verschiedenen Zeiten, kann es am Synchronisationspunkt zu Konflikten kommen. Das ist aber gewünscht, und wir lösen sie so, wie wir es von Git gewohnt sind.
