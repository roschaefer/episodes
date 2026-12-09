---
title: "Git Submodules"
description: "Ein Submodul hinzuzufügen und zu committen schreibt an sechs Stellen. Der Commit speichert einen Zeiger, nicht die Änderung, und der Rest ist Zustand, den Klone und Worktrees auf unterschiedliche Weise teilen."
topics: [git]
question: "Habt ihr schon mal Git-Submodule benutzt, und wie war eure Erfahrung damit?"
docs: ../git-splice/docs/05-comparisons/01-git/01-git-submodule.md
---

Git hat eine eigene Implementierung von verschachtelten Repositories: Submodule.

## Submodule: Repositories im Repository

So beschreibt sie die Manpage:

```console untested
$ man git-submodule
NAME
     git-submodule - Initialize, update or inspect submodules

DESCRIPTION
     Inspects, updates and manages submodules.
```

„Submodul“ – das klingt nach dem richtigen Konzept. Aber leider ist die Anwendung ziemlich fehleranfällig. Wir schauen uns mal an, woran das liegt.

## Jedes Beispiel läuft in einer Sandbox

Also bauen wir uns mal ein Beispiel:

```console untested
# git-splice.roschaefer.de/docs/getting-started/sandbox In einer Sandbox ausprobieren
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 05-comparisons/01-git/01-git-submodule
```

Übrigens: Ihr könnt das Beispiel selbst ausführen. Diese Befehle öffnen eine Sandbox mit dem Submodul und dem Monorepo, und jeder Befehl gibt aus, was ihr hier seht. Wie das geht, steht in der [Dokumentation von git-splice](https://git-splice.roschaefer.de/docs/getting-started/sandbox/#any-page-in-a-sandbox).

Das Beispiel baut ein Monorepo und ein weiteres Repository mit 30 Commits.

## `git submodule add` klont ein zweites Repo

Wir fügen das andere Repository als Submodul zum Monorepo hinzu:

```console
$ git submodule add \
>   https://git.example.com/lib.git vendor/lib
Cloning into '$COMPARISON/monorepo/vendor/lib'...
done.
```

### Sechs Stellen, nur zwei im Commit

Das Hinzufügen und Committen schreibt an insgesamt sechs Stellen. Vier davon sind lokaler Zustand und werden nicht mitgecommittet. Der Commit selbst legt zwei Einträge an: die Datei `.gitmodules` und `vendor/lib` mit dem Modus `160000`:

```console
$ git commit -m "add lib as a submodule"
[main 5fc3d06] add lib as a submodule
 2 files changed, 4 insertions(+)
 create mode 100644 .gitmodules
 create mode 160000 vendor/lib
```

## Der Commit speichert nur einen Zeiger

Schauen wir uns den Baum des Commits und die `.gitmodules` genauer an:

```console
$ git ls-tree -r --abbrev=7 HEAD
100644 blob 02c4ddb	.gitmodules
100644 blob bab081f	app/main.txt
160000 commit bafd496	vendor/lib
$ cat .gitmodules
[submodule "vendor/lib"]
	path = vendor/lib
	url = https://git.example.com/lib.git
```

- Im Commit des Monorepos steht am Ordnerpfad des Submoduls nur ein sogenannter Gitlink mit der ID des ausgecheckten Commits des Submoduls. Den Commit selbst speichert das Monorepo nicht.

- Im Wurzelverzeichnis befindet sich eine weitere Datei, die `.gitmodules`. Sie gibt dem Submodul einen Namen, speichert den Ordnerpfad zum Submodul sowie die Upstream-URL, ähnlich wie bei einem `git remote`.

Außerdem gibt es noch [vier weitere Stellen](https://git-splice.roschaefer.de/docs/comparisons/git/git-submodule/#where-a-submodule-keeps-its-state), an denen Git ein Submodul ablegt. Aber nur die beiden oben genannten landen im Commit.

## Fehler 1: Was zusammengehört, liegt getrennt

Kohäsion ist ein Fachbegriff aus der Softwareentwicklung. Robert C. Martin fasst sie im Common Closure Principle so: Was sich gemeinsam ändert, gehört zusammen. Submodule teilen eine Änderung auf zwei Commits in zwei Repositories auf.

Weil das Monorepo nur die Commit-ID des Submoduls speichert, sieht es die Dateien des Submoduls nicht. Wenn ich zum Beispiel eine Datei innerhalb und eine außerhalb des Submoduls ändere:

```console
$ echo "fix" >>vendor/lib/src/parse.txt
$ echo "call parse()" >>app/main.txt
```

### `git status` sieht nur den Ordner des Submoduls

`git status` zeigt die geänderte Datei im Monorepo, aber im Submodul nur den Ordner. Welche Datei darin geändert wurde, bleibt verborgen:

```console
$ git status --short
 M app/main.txt
 m vendor/lib
```

### Eine Änderung, zwei Commits

Für diese eine Änderung brauche ich zwei Commits in zwei Repositories. Erst den Bugfix *f* im Submodul, dann *b* im Monorepo, der nichts weiter speichert als den neuen Zeiger auf *f*:

![Die Commits a und b des Monorepos in einer Reihe. Darunter die Commits l und f des Submoduls, jeweils unter dem Monorepo-Commit, der sie speichert](../git-splice/docs/05-comparisons/01-git/git-submodule-fix.drawio.svg)

### Ein vergessener Push bricht den Klon

Das hat Folgen. Ich kann zum Beispiel das Monorepo pushen und den dazugehörigen Commit vom Submodul vergessen. Dann bekommen meine Kollegen beim Klonen einen Fehler:

```console
$ git init -q --bare ../origin.git && git push -q ../origin.git main
$ git clone -q --recurse-submodules ../origin.git ../colleague
fatal: remote error: upload-pack: not our ref a6152f5cee8b2bfd6b5dfc7bbb2bf5d8a7562325
fatal: Fetched in submodule path 'vendor/lib', but it did not contain a6152f5cee8b2bfd6b5dfc7bbb2bf5d8a7562325. Direct fetching of that commit failed.
```

### Git schaut nicht ins Submodul

Auch andere Befehle wie `git log`, `git grep` oder `git blame` schauen nicht über die Grenze des Submoduls, weil das Monorepo nur den Zeiger kennt. Die Historie einer Datei im Submodul ist im Monorepo leer, obwohl das Submodul sie kennt. `git grep` findet die Zeilen der Bibliothek nur mit `--recurse-submodules`, und `git blame` kennt die Datei gar nicht:

```console
$ git log --oneline -- vendor/lib/src/parse.txt
$ git -C vendor/lib log --oneline -1 -- src/parse.txt
a6152f5 fix parse()
$ git grep -c line
app/main.txt:40
$ git grep --recurse-submodules -c line
app/main.txt:40
vendor/lib/src/parse.txt:30
$ git blame vendor/lib/src/parse.txt
fatal: no such path 'vendor/lib/src/parse.txt' in HEAD
```

### Der Pfad steht zweimal

Und warum steht der Pfad des Submoduls noch einmal in `.gitmodules`? Der Gitlink liegt doch schon an diesem Pfad:

```text
monorepo/
├── .gitmodules      Pfad: vendor/lib
├── app/
│   └── main.txt
└── vendor/
    └── lib          Hier ist der Pfad implizit
```

## Fehler 2: Keine Isolation zwischen Worktrees

„Geteilter, veränderlicher Zustand ist die Wurzel allen Übels“ – das ist eine bekannte Falle in der Programmierung, und Submodule laufen direkt hinein.

Submodule legen auch globalen Zustand außerhalb des Worktrees ab, zum Beispiel in der `.git/config` des Monorepos. Diese Datei teilen sich alle Worktrees. Ich nutze oft mehrere Worktrees, um parallel zu arbeiten, zum Beispiel `feature`:

```console
$ git worktree add -q ../feature -b feature && ls -A ../feature/vendor/lib
$ cd ../feature
```

### Eine Änderung gilt für alle Worktrees

Ändere ich in einem Worktree die Konfiguration, zum Beispiel die Upstream-URL, dann habe ich sie *in allen Worktrees* geändert:

```console
$ git config submodule.vendor/lib.url \
>   https://git.example.com/lib-fork.git
$ cd ../monorepo && git config submodule.vendor/lib.url
https://git.example.com/lib-fork.git
```

### Git kann den Worktree nicht entfernen

Und wer einen Worktree mit Submodulen wieder entfernen will, bekommt eine gruselige Fehlermeldung:

```console
$ git worktree remove ../feature
fatal: working trees containing submodules cannot be moved or removed
```

Ein klassischer Fall von geteiltem, veränderlichem Zustand. Laut Git-Dokumentation ist die Unterstützung für Submodule in Worktrees unvollständig.

## Was ich will: ein Commit für beide Seiten

Sollte das Monorepo nicht alles mit sich tragen, was es zum Leben braucht? Warum liegt der Zustand eines Submoduls an so vielen verschiedenen Stellen verstreut? Die Dateien des Submoduls könnten doch im Monorepo-Commit stehen, so wie alle anderen Dateien.

Aus dem Monorepo heraus könnte man mit einem einzigen Commit *c* die Dateien des Submoduls und die des Monorepos simultan ändern:

![Die Commits s und c des Monorepos in einer Reihe. Darunter der Commit l der Bibliothek, main zeigt auf l](../git-splice/docs/05-comparisons/01-git/git-submodule-splice-fix.drawio.svg)

Erst wenn ich mich entscheide, den Bugfix zum Repository des Submoduls zu übertragen, würde ich einen Commit dorthin schicken.
