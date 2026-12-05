---
title: "Zyklen"
description: "a hängt von b ab, und b von a. Manche Paketmanager erlauben das, manche verweigern es, und für Nix ist es unmöglich. Ein Splice, der sich selbst enthält, würde sich endlos verschachteln."
topics: [git]
question: "Habt ihr schon mal einen Abhängigkeitszyklus gebraucht? Oder wurde das Design besser, als ihr ihn aufgelöst habt?"
docs: ../git-splice/docs/09-scenarios/05-nested-splices/04-cycle/README.md
---

`a` hängt von `b` ab, und `b` von `a`: ein Zyklus. Meistens ist das ein Designfehler, aber es kommt vor, zum Beispiel zwischen einer Bibliothek und ihren Test-Helfern.

Paketmanager gehen unterschiedlich damit um:

```text
npm     installiert ihn; Node bricht den Zyklus zur Laufzeit,
        mit halb gefüllten Exports eines Moduls
Cargo   verweigert ihn, "cyclic package dependency",
        außer eine der Kanten ist eine dev-dependency
Go      erlaubt Zyklen von Modulen in der go.mod,
        verweigert Zyklen von Paket-Importen
Nix     kann ihn nicht einmal ausdrücken
```

Nix ist der spannende Fall. Es benennt jedes Paket nach einem Hash über alles, was hineingeht, auch über die Hashes seiner Abhängigkeiten. Damit der Hash von `a` den von `b` enthält, muss `b` zuerst existieren, also kann `b` den von `a` nicht enthalten. Bei Git ist es genauso: Ein Commit nennt seinen Parent beim Hash, also kann kein Commit sein eigener Vorfahre sein.

## Mit Splices

Ein Splice verweist nicht per Hash auf seinen Upstream, er enthält eine Kopie seiner Dateien. So kommt ein Zyklus hinein: Im Szenario Cycle der Dokumentation spleißt der Upstream von `vendor/a/` das Monorepo ein.

```text
M ---> A
^      |
+------+   der Upstream von A spleißt M bei i/ ein
```

Also enthält das Monorepo eine Kopie von sich selbst, von einem früheren Commit, und darin wieder `vendor/a/`. Die wiederholte Id zeigt es:

```console
$ git grep 'id = ' -- '*/.splice' | tr '\t' ' '
vendor/a/.splice: id = 224f2c2563d3b6f7
vendor/a/i/.splice: id = 0ceff458bb3bb1f7
vendor/a/i/vendor/a/.splice: id = 224f2c2563d3b6f7
```

Jeder Pull davon würde eine Ebene tiefer verschachteln. Nix und Git schließen Zyklen durch Hashing aus. Ein Splice umgeht das durch Kopieren, also muss git-splice Zyklen selbst verweigern. Das tut es noch nicht; der Plan ist, dass `clone`, `merge` und `pull` eine `.splice` mit der Id einer darüber verweigern.
