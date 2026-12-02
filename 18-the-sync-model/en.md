---
title: "The sync model"
description: "A few commits say where a splice stands: the boundary B, the synced commit U(H), the tracked tip T and the rebuild R. One pull and one push move them."
topics: [git]
question: "Which of these commits would you like git-splice to show you more directly?"
docs: ../git-splice/docs/03-concepts/02-sync-model.md
---

A splice's folder has two histories: the monorepo's, where it's a folder, and its upstream's, where it's the whole repository. To say where a splice stands, git-splice names a few commits in both. Let's follow them through one pull and one push.

## Before the pull

![Monorepo commits a to d, upstream commits k to n, and the rebuilt commits b prime and d prime on top of k: U(H) = U(B) = k](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/before-pull.drawio.svg)

H is `HEAD`. B is the boundary, the last sync, where the rebuild starts. U(H) is the synced commit, the upstream commit that `.splice` records, here `k`. T is the upstream branch as we last fetched it. And R is the rebuild: the folder's commits since B, as upstream commits.

## R and T

`status` compares R and T. Both start at `k`. R adds `b'` and `d'`, which a push would send, and T adds `l`, `m` and `n`, which a pull would bring in:

<!-- example: sync-status -->

## After the pull

A pull is a three-way merge: the base is where R and T meet, ours is the folder, theirs is T. The result is one ordinary commit, `e`:

<!-- example: sync-pull -->

![The same graphs after a pull: the pull commit e records n, so U(H) = n; B stays at a, and U(B) = k; R is e prime, a merge of the rebuilt d prime and n](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/after-pull.drawio.svg)

`e` records `n` as the synced commit. But its folder also has `b` and `d`, which aren't pushed yet, so it's no boundary: B stays at `a`. The rebuild of `e` is a merge of `d'` and `n`. Now R contains T: nothing left to pull, three commits to push:

<!-- example: sync-pull-log -->

## After the push

A push sends R. It writes nothing to the monorepo, so `pull --bump` records the pushed commit as the synced commit, in a new commit `f`:

<!-- example: sync-push-bump -->

![After the push and the bump: the bump commit f is H and B, U(H) = U(B) = e prime, and T and R point at e prime too](../git-splice/docs/09-scenarios/01-everyday-sync/01-sync-model/01-after-pull/01-pushed/pushed-and-bumped.drawio.svg)

`f`'s folder is exactly `e'`, so `f` is the new boundary. Everything points at `e'`, and the rebuild has nothing to add.
