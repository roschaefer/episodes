---
title: "Updates als Diff"
description: "Das Update eines Paketmanagers ändert eine Version und einen Hash im Lockfile. Ein Pull ändert die Dateien der Abhängigkeit, und das ist ein Diff, den man reviewen kann."
topics: [git]
question: "Würdet ihr den Diff eines Abhängigkeits-Updates reviewen? Bis zu welcher Größe?"
docs: ../git-splice/docs/07-design/07-going-forward/02-package-managers.md
---

Eine Abhängigkeit zu aktualisieren heißt, neuem Code zu vertrauen. Wie viel von diesem Code zeigt euch das Update?

Wenn ein Paketmanager `c` aktualisiert, sieht ein Reviewer das im Lockfile:

```text
-  "version": "1.2.3",
-  "integrity": "sha512-Xa1…",
+  "version": "1.2.4",
+  "integrity": "sha512-Qm7…",
```

Der Hash sagt, dass das Archiv das ist, das die Registry hat. Er sagt nicht, was drin ist.

Mit Splices bringt ein Pull die Commits der Abhängigkeit als Dateien ins Monorepo. Ein Update ist ein Diff wie jede andere Änderung, und vor dem Pull zeigt `log`, welche Commits er bringen wird. Hier aus dem Szenario Diamond der Dokumentation:

```console
$ git splice log --graph c a/c b/c
===  a/c (main)
> 2f685c3 (T) c fix  (Test <test@example.com>)
o 0bfc154 (R) c seed  (Test <test@example.com>)
===  b/c (main)
> 2f685c3 (T) c fix  (Test <test@example.com>)
o 0bfc154 (R) c seed  (Test <test@example.com>)
```

## Was ein Release-Archiv verbirgt

2024 wurde die [Hintertür in xz-utils](https://en.wikipedia.org/wiki/XZ_Utils_backdoor) von einem Build-Skript eingeschaltet, das nur in den Release-Archiven lag, nicht im Git-Repository. Wer aus dem Repository gebaut hat, hat es nicht ausgeführt. Fairerweise: Die Payload selbst lag im Repository, versteckt in Testdateien. Diffs zu reviewen fängt nicht alles.

Aber ein Splice kommt aus dem Repository, nicht aus einem Archiv, das jemand daraus gebaut hat. Und eine lokale Änderung an einer Abhängigkeit kann sich auch nicht verstecken: `status` zeigt den Splice als seinem Upstream voraus.
