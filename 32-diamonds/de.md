---
title: "Diamanten"
description: "Zwei Abhängigkeiten teilen sich eine dritte, in verschiedenen Versionen. Ob sie zweimal da sein darf, sehen Paketmanager unterschiedlich. Mit Splices hat jeder Pfad seine eigene Kopie."
topics: [git]
question: "Welche Regel wäre euch lieber: eine Version für alle, oder jedem seine eigene?"
docs: ../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/README.md
---

Zwei eurer Abhängigkeiten, `a` und `b`, hängen beide von `c` ab. Im Abhängigkeitsgraphen ist das ein Diamant.

Spannend wird es, wenn `a` `c` 1.x will und `b` `c` 2.x:

```text
       app
      /   \
     a     b
      \   /
        c
```

Darf `c` zweimal da sein? Paketmanager antworten unterschiedlich:

```text
npm, Yarn  ja: in einem eigenen node_modules-Ordner
Cargo      einmal pro Major-Version: 1.x und 2.x
Go         einmal pro Modulpfad: c/v2 ist ein anderes Modul
pip        nein: eine Version pro Umgebung, sonst ein Fehler
Maven      nein: die nächste Deklaration gewinnt, still
Gradle     nein: die höchste Version gewinnt
Nix        ja: jede Version hat ihren eigenen Store-Pfad
```

Zwei Versionen haben ihren Preis. In Rust sind ein Typ aus `c` 1.x und derselbe Typ aus `c` 2.x verschiedene Typen, und der Compiler sagt so etwas wie „expected `Foo`, found `Foo`“. Eine Version hat auch ihren Preis: Jemand muss sie wählen. pip lässt euch wählen, Maven und Gradle wählen für euch.

## Mit Splices

Splices haben nichts zu wählen: Jeder Pfad enthält seine eigene Kopie. Im Szenario Diamond der Dokumentation haben beide Apps und das Monorepo `c` eingespleißt. Nach einem Fix im `c/` des Monorepos unterscheiden sich die Kopien:

![Der Baum: das Monorepo bei f; a/ bei a1, mit c/ bei c1 darin; b/ bei b1, mit c/ bei c1 darin; c/ bei c1, dann f', durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/03-diamond/diamond-pushed-c.drawio.svg)

Ohne ihre `.splice` verglichen, zeigen es die Ordner:

```console
$ git diff --stat HEAD:c HEAD:a/c -- ':!.splice'
 file.txt | 1 -
 1 file changed, 1 deletion(-)
```

Splices sind also wie npm: so viele Versionen wie Pfade. Was ein Paketmanager in seinem Resolver entscheidet, überlassen Splices dem, der pullt. Die Kopien auf eine Version zu bringen, ist ein Pull für jede.
