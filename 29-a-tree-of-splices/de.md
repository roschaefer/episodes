---
title: "Ein Baum aus Splices"
description: "Verschachtelte Splices bilden einen Baum. push geht ihn bottom-up durch, damit jeder Eintrag einen Commit nennt, den sein Upstream hat, und ein rekursiver Pull top-down, ein Splice nach dem anderen, und macht aus allem einen Commit."
topics: [git]
question: "Hättet ihr von einem rekursiven Pull lieber einen Commit pro Splice oder einen für den ganzen Baum?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

Verschachtelte Splices bilden einen Baum: das Monorepo an der Wurzel, und unter jedem Splice die Splices darin. Jeder Knoten zeigt den Commit, den der Splice darüber festhält, seinen synchronisierten Commit. Wo ein Splice eigene Commits hat, folgt nach `…` sein rebuild. Schauen wir zu, wie git-splice diesen Baum durchgeht, einmal hinauf und einmal hinunter.

## `git splice push`: bottom-up

Ein Baum aus vier Upstreams: `a` hat `b` eingespleißt, darin `c`, und dazu `d`. Das Szenario A failed push below der Dokumentation baut ihn, und diese Befehle öffnen es in einer Sandbox:

![Der Baum: das Monorepo bei s; vendor/a/ bei a1; darin b/ bei b1, darin c/ bei c1, und d/ bei d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-0.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull/failed-push-below Szenario: ein gescheiterter Push weiter unten
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-below
```

Das Monorepo ändert `vendor/a/b/c/` in `m1`. Jeder Neubau darüber hat eine Kopie davon, `m1'`, gestrichelt: Noch hat sie kein Upstream:

![Der Baum: das Monorepo bei m1; vendor/a/ bei a1, dann gestrichelt m1 Strich; b/ bei b1, dann ebenso; c/ bei c1, dann ebenso; d/ bei d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-before.drawio.svg)

```console
$ echo "c in the monorepo" >>vendor/a/b/c/file.txt &&
>   git commit -q -am "m1: c in the monorepo"
```

Inzwischen bekommt der Upstream von `c` einen Commit von jemand anderem, `c2`. `push --all` geht bottom-up und beginnt bei `c`. Dessen Upstream lehnt den Push ab, denn er ist kein Fast-Forward. Dort hält der rekursive Push an: `push --all` pusht die Splices über `c` gar nicht erst, nur `d`, das nichts damit zu tun hat:

![Der Baum, unverändert: das Monorepo bei m1; vendor/a/, b/ und c/ jeweils mit dem gestrichelten m1 Strich; d/ bei d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-before.drawio.svg)

```console
$ git splice push --all
To $UPSTREAM-c.git
 ! [rejected]        30bd30abe9a17ddfcf3e4f0626dedab790bc0e07 -> main (fetch first)
error: failed to push some refs to '$UPSTREAM-c.git'
!!   vendor/a/b/c: push failed
!!   vendor/a/b: not pushed, since vendor/a/b/c below it failed
ok   vendor/a/d: nothing to push
!!   vendor/a: not pushed, since vendor/a/b/c below it failed
!!   Failed: vendor/a/b/c vendor/a/b vendor/a
```

Ein Push auf einen ausdrücklich genannten Splice ist aber nicht rekursiv. Pushe ich `b` allein, gelingt das, obwohl `c` darin nicht gepusht ist. Dann hält der Upstream von `b` `c/` bei `m1'` fest, einem Commit, den der Upstream von `c` nicht hat:

![Der Baum nach dem Push von vendor/a/b: das m1 Strich von b/ ist durchgezogen, das von c/ gestrichelt, denn der Upstream von c hat es nicht; vendor/a/ wurde nicht gepusht](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/failed-push-pushed-b.drawio.svg)

```console
$ git splice push vendor/a/b
ok   vendor/a/b: pushed e879cb1 to main
```

Deshalb geht push bottom-up: Jeder Eintrag soll einen Commit nennen, den sein Upstream schon hat.

## `git splice pull`: top-down

Jetzt in die andere Richtung, mit demselben Baum, frisch gebaut in einer neuen Sandbox aus dem Szenario A recursive pull der Dokumentation:

![Der Baum: das Monorepo bei s; vendor/a/ bei a1; darin b/ bei b1, darin c/ bei c1, und d/ bei d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-0.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull/step-by-step Szenario: ein rekursiver Pull, Schritt für Schritt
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

Jeder Schritt war ein eigener Commit: `pa`, `pb`, `pc` und `pd`. Am Ende faltet der Pull sie zu einem zusammen, `p`: ein Commit für den ganzen Baum, und in jedem Splice über einem gepullten eine Kopie davon, `p'`. `status` zeigt, was davon noch nicht gepusht ist:

![Der Baum nach dem Falten: ein Pull-Commit p, mit Kopien in jedem aktualisierten Splice](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/step-folded.drawio.svg)

```console
$ git splice status
On branch main

  ahead 1     vendor/a
  ahead 1     vendor/a/b
  up to date  vendor/a/b/c
  up to date  vendor/a/d
  up to date  vendor/a/e
```
