---
title: "Motivation"
description: "Manchmal muss ein Ordner in einem Monorepo zugleich ein eigenes Repository sein: ein öffentliches Projekt in einem privaten Monorepo, eine vendorte Bibliothek, Teams mit eigener CI."
topics: [git]
question: "Hattet ihr schon mal eine ähnliche Situation? Musstet ihr euch zwischen einem Monorepo und getrennten Repositories entscheiden?"
---

Ich liebe Monorepos.

## Im Monorepo versioniere ich alles gemeinsam

Mein ganzer Code liegt an einem Ort, ein Commit kann mehrere Projekte auf einmal ändern, und ich teste sie alle zusammen.

![Das Monorepo mit den Ordnern accounting, app, tools und website; ein Commit, gestrichelt umrandet, umfasst sie alle](everything-in-one-place.svg)

Wenn ein Monorepo möglich ist, ist es fast immer die beste Wahl. Es hält die Komplexität gering, und viele Probleme verschwinden von selbst. Mehrere Projekte leben problemlos im selben Repository, und alle Teams haben Zugriff auf alle Projekte. Aber es gibt Situationen, in denen das leider nicht geht.

## Problem 1: Öffentlicher Ordner im privaten Repo

![Das private Monorepo, mit Schloss, mit den Ordnern accounting und tools; tools ist mit dem öffentlichen tools.git verbunden, mit Auge, wo Issues, Pull Requests und Mitwirkende dazukommen](public-folder-in-a-private-monorepo.svg)

Ich mache zum Beispiel "Plain Text Accounting": Meine Buchhaltung liegt im selben Repository wie ihre Auswertung. Jetzt möchte ich den Quellcode von meinen Auswertungen als Open-Source-Werkzeuge veröffentlichen. Natürlich nicht das ganze Monorepo, nur die Ordner mit öffentlichem Quellcode.

Den Quellcode einmalig auf GitHub zu veröffentlichen, reicht nicht. Leute eröffnen Issues und Pull Requests, ein Bot aktualisiert die Abhängigkeiten. Diese Commits müssen zurück ins Monorepo, wo ich weiter an den Werkzeugen arbeite, neben allem anderen.

## Problem 2: Der Bugfix muss upstream

![Der Ordner vendor/lib im Monorepo geht in meinen Fork lib-fork.git, von dort als Pull Request nach lib.git, das nicht mir gehört](fix-goes-upstream.svg)

Andersherum: Meine App nutzt eine Bibliothek, die jemand anderes pflegt. Ich finde einen Fehler darin und will ihn beheben. Also kopiere ich den Quellcode der Bibliothek in mein Monorepo, behebe den Fehler dort und teste den Bugfix zusammen mit meiner App.

Dann soll der Bugfix upstream. Das Repository der Bibliothek gehört mir nicht, also muss der Bugfix zuerst auf einen Branch in meinem Fork, als Commit der Bibliothek ohne den Code meiner App. Von dort kann ich einen Pull Request eröffnen.

## Problem 3: Jedes Team will seine eigene CI

![Ein Unternehmen mit den Ordnern team-a, team-b und team-c, jeder verbunden mit seinem eigenen Repository mit eigener CI](every-team-its-own-ci.svg)

Einige Freunde von mir arbeiten in großen Unternehmen mit vielen Teams. Sie wollen nicht in einem Monorepo arbeiten, weil sie getrennte CI-Pipelines haben wollen. Würde das ganze Unternehmen in einem Monorepo arbeiten, gäbe das ein ziemliches Durcheinander, und die Teams würden sich in der CI gegenseitig blockieren.

## Workaround: zwei Orte aktuell halten

![Das Monorepo mit app/ und dem Paket project 1.2, und project.git mit seiner CI, src/ und README.md; jedes hat einen eigenen Commit, gestrichelt umrandet, und ein Release geht von project.git zum Paket im Monorepo](two-repositories-to-maintain.svg)

Die Ursache ist in allen drei Fällen dieselbe: Ein Commit umfasst immer das ganze Repository. Die Grenze des Repositories stimmt aber nicht immer mit der Grenze des Projekts überein, das ich unabhängig synchronisieren möchte. Der übliche Workaround hält das Projekt deshalb in einem eigenen Repository, außerhalb des Monorepos. Ich klone es separat, und ins Monorepo kommen nur seine Releases.

Damit muss ich aber immer zwei Orte aktuell halten statt einem. Eine Änderung an der App und am Projekt braucht zwei Commits, und zusammen testen kann ich sie erst nach einem Release.

In allen drei Fällen hätte ich am liebsten das Beste aus beiden Welten: Ich kann im Monorepo arbeiten oder im Repository des einzelnen Projekts, und die Änderungen fließen in beide Richtungen.
