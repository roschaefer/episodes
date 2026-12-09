---
title: "Ein Konflikt im rekursiven Pull"
description: "Ein rekursiver Pull hält beim ersten Merge-Konflikt an, in dem Splice, in dem er auftritt. Ist er gelöst und committet, macht derselbe Befehl dort weiter."
topics: [git]
question: "Sollte ein rekursiver Pull beim ersten Konflikt anhalten, oder erst alle anderen Splices pullen und die Konflikte am Ende sammeln?"
docs: ../git-splice/docs/03-concepts/04-nesting.md
---

Ein rekursiver Pull geht den Baum top-down durch, ein Splice nach dem anderen. Was passiert, wenn einer davon einen Merge-Konflikt hat?

## Der Baum

Derselbe Baum wie zuvor. Diesmal hat das Monorepo in `m1` selbst `vendor/a/` und `b/` darin geändert, orange umrandet, und die Upstreams von `a` und `c` haben dieselben Zeilen geändert. Das Szenario A recursive pull der Dokumentation baut ihn, und diese Befehle öffnen es in einer Sandbox:

![Der Baum: das Monorepo bei m1, orange umrandet; vendor/a/ bei a1, dann gestrichelt m1 Strich, orange umrandet; darin b/ bei b1, dann ebenso, mit c/ bei c1 darin; und d/ bei d1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-before.drawio.svg)

```console untested
# git-splice.roschaefer.de/docs/scenarios/nested-splices/recursion/recursive-pull Szenario: ein rekursiver Pull
git clone https://github.com/roschaefer/git-splice.git
cd git-splice
nix develop -c just sandbox 09-scenarios/05-nested-splices/05-recursion/01-recursive-pull
```

## Der Pull hält an

Der Pull beginnt oben, bei `vendor/a/`. Dort trifft `a2` auf die Änderung des Monorepos, `m1'`: ein Konflikt, rot umrandet. Der Pull hält an, und die Splices darunter sind noch nicht gepullt:

![Der Baum wie zuvor, ohne Farben, und a2, rot umrandet, nach dem m1 Strich von vendor/a/: zusammengeführt gibt es einen Konflikt](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-a-conflicts.drawio.svg)

```console
$ git splice pull --recursive vendor/a
ok   vendor/a fetched (main moved 764d9c4..6d12ed8)
ok   vendor/a/b fetched (main moved f815a3c..be68b59)
ok   vendor/a/b/c fetched (main moved 8c169b6..94cad5e)
ok   vendor/a/d fetched (main moved 2c64d15..36c850e)
Auto-merging vendor/a/file.txt
CONFLICT (content): Merge conflict in vendor/a/file.txt
!!   vendor/a: conflict
     resolve it, then:
     git commit
     or to give up:
     git cherry-pick --abort
!!   vendor/a: pull failed
ok   vendor/a/e fetched
!!   Not pulled yet: vendor/a/b vendor/a/b/c vendor/a/d
     resolve the conflict, then:
     git commit
     and re-run pull
!!   Failed: vendor/a
```

Ich löse den Konflikt wie in jedem Merge und committe. Damit ist der Pull von `vendor/a/` fertig: Er steht jetzt bei `a2`, mit `pa'` obendrauf, und `a2` hat `e/` mitgebracht. `b/` und `c/` sind noch nicht gepullt:

![Der Baum: das Monorepo bei pa, blau umrandet; vendor/a/ bei a2, blau umrandet, dann gestrichelt pa Strich; darin b/ bei b1, dann gestrichelt m1 Strich, mit c/ bei c1 darin; d/ bei d1; und das neue e/ bei e1, blau umrandet](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-a-resolved.drawio.svg)

```console
$ printf 'a seed\na in the monorepo\na upstream\n' \
>     >vendor/a/file.txt &&
>   git add vendor/a/file.txt &&
>   git commit -q --no-edit
```

## Derselbe Befehl macht weiter

Dann starte ich denselben Pull noch einmal. `vendor/a/` hat nichts mehr zu pullen, also geht es darunter weiter, bis zum nächsten Konflikt, hier in `c/`:

![Der Baum: das Monorepo bei pb; vendor/a/ bei a2, dann gestrichelt pb Strich; b/ bei b2, dann gestrichelt pb Strich; c/ bei c1, dann gestrichelt b2 Strich, und c2, rot umrandet: c/ hat einen Konflikt; d/ bei d1; und das neue e/ bei e1](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-c-conflicts.drawio.svg)

Nach dem dritten Lauf ist der ganze Baum gepullt, und wie immer macht der Pull daraus einen Commit, `p`:

![Der Baum: das Monorepo bei p, dem einen Commit für den ganzen Pull; vendor/a/ bei a2, dann gestrichelt p Strich; b/ bei b2, dann ebenso; c/ bei c2, dann ebenso; d/ bei d2; e/ bei e1; alle blau umrandet](../git-splice/docs/09-scenarios/05-nested-splices/05-recursion/01-recursive-pull/tree-pulled.drawio.svg)
