---
title: "Ein Baum aus Splices"
description: "Verschachtelte Splices bilden einen Baum. push geht ihn bottom-up durch, damit jeder Eintrag einen Commit nennt, den sein Upstream hat, und ein rekursiver Pull top-down, ein Splice nach dem anderen, und macht aus allem einen Commit."
topics: [git]
question: "Hättet ihr von einem rekursiven Pull lieber einen Commit pro Splice oder einen für den ganzen Baum?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

Verschachtelte Splices bilden einen Baum: das Monorepo an der Wurzel, und unter jedem Splice die Splices darin. Jeder Knoten zeigt den Commit, den der Splice darüber festhält, seinen synchronisierten Commit. Wo ein Splice eigene Commits hat, folgt nach `…` sein R. Schauen wir zu, wie git-splice diesen Baum durchgeht, einmal hinauf und einmal hinunter.

## `git splice push`: bottom-up

Drei Upstreams sind verschachtelt: `a` hat `b` eingespleißt, und `b` hat `c`. Das Szenario Three levels der Dokumentation baut sie, und diese Befehle öffnen es in einer Sandbox:

![Der Baum: das Monorepo bei s; vendor/a/ bei a1; darin b/ bei b1, darin c/ bei c1](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/tree.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/nested-splices/three-levels
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/01-nested-splices/02-three-levels
```

Das Monorepo ändert `vendor/a/b/c/` in `m`:

![Der Baum: das Monorepo bei m; vendor/a/ bei a1, dann gestrichelt m Strich; b/ bei b1, dann ebenso; c/ bei c1, dann ebenso](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/push-before.drawio.svg)

Der Neubau jeder Ebene hat eine Kopie davon, `m'`. Sie ist gestrichelt: Noch hat sie kein Upstream. Der Upstream von `c` bekommt seine Kopie zuerst:

![Der Baum: das Monorepo bei m; vendor/a/ bei a1, dann gestrichelt m Strich; b/ bei b1, dann ebenso; c/ bei c1, dann m Strich, durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/push-pushed-c.drawio.svg)

Dann der Upstream von `b`. Sein `m'` hält das `m'` von `c` als Commit von `c/` fest, und das hat der Upstream von `c` jetzt:

![Der Baum: das Monorepo bei m; vendor/a/ bei a1, dann gestrichelt m Strich; b/ bei b1, dann m Strich, durchgezogen; c/ bei c1, dann m Strich, durchgezogen](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/push-pushed-b.drawio.svg)

Und zuletzt der Upstream von `a`:

![Der Baum: das Monorepo bei m; vendor/a/ bei a1, dann m Strich, durchgezogen; b/ bei b1, dann ebenso; c/ bei c1, dann ebenso](../git-splice/docs/09-scenarios/05-nested-splices/01-nested-splices/02-three-levels/push-pushed.drawio.svg)

Jeder Eintrag nennt einen Commit, den sein Upstream schon hat. Deshalb geht push bottom-up.

## `git splice pull`: top-down

Jetzt in die andere Richtung, in einem breiteren Baum, in einer neuen Sandbox aus dem Szenario A recursive pull der Dokumentation. `a` hat `b`, darin `c`, und `d`:

![Der Baum: das Monorepo bei s; vendor/a/ bei a1; darin b/ bei b1, darin c/ bei c1, und d/ bei d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-0.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull/step-by-step
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-by-step
```

Jeder Upstream entwickelt sich weiter, und der von `a` spleißt ein weiteres Repository bei `e/` ein. Ein rekursiver Pull beginnt oben, mit `vendor/a/`:

![Der Baum: das Monorepo bei pa, blau umrandet; vendor/a/ bei a2, blau umrandet; b/ bei b1 mit c/ bei c1; d/ bei d1; das neue e/ bei e1, blau umrandet](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-a.drawio.svg)

Blau ist, was der Pull hereingeholt hat. `a2` hat `e/` mitgebracht, jetzt ein Splice. Als Nächstes kommt `b/`, in `vendor/a/`:

![Der Baum: das Monorepo bei pb; vendor/a/ bei a2, dann gestrichelt pb Strich; b/ bei b2; c/ bei c1; d/ bei d1; e/ bei e1; alle außer c1 und d1 blau umrandet](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-b.drawio.svg)

Der Pull von `b/` ändert auch den Ordner von `vendor/a/`, also bekommt `vendor/a/` eine Kopie, `pb'`, die sein Upstream noch nicht hat. `c/` liegt in beiden, also bekommen beide eine Kopie:

![Der Baum: das Monorepo bei pc; vendor/a/ bei a2, dann gestrichelt pc Strich; b/ bei b2, dann gestrichelt pc Strich; c/ bei c2; d/ bei d1; e/ bei e1; alle außer d1 blau umrandet](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-c.drawio.svg)

Dann `d/`:

![Der Baum: das Monorepo bei pd; vendor/a/ bei a2, dann gestrichelt pd Strich; b/ bei b2, dann gestrichelt pc Strich; c/ bei c2; d/ bei d2; e/ bei e1; alle blau umrandet](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-d.drawio.svg)

Jeder Schritt war ein eigener Commit: `pa`, `pb`, `pc` und `pd`. Am Ende faltet der Pull sie zu einem zusammen, `p`:

![Der Baum nach dem Falten: ein Pull-Commit p, mit Kopien in jedem aktualisierten Splice](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-folded.drawio.svg)

Ein Commit für den ganzen Baum, und in jedem Splice über einem gepullten eine Kopie davon.
