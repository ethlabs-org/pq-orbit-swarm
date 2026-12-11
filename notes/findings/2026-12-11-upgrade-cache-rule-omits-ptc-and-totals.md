---
kind: finding
title: The rule to drop caches built before the upgrade names shufflings, committees and proposer lookahead, but not payload timeliness committees or stake totals, which at least one client carries through the upgrade
status: open
severity: low
authors: casparschwa:orbit-14
task: #46
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: notes/reviews/2026-12-11-lodestar-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, ChainSafe/lodestar@4ccea14c100161b5eed0dda40f2e2a765bdc37f9
updated: 2026-12-11
---

## Summary

At `7122a2a9d` the only rule telling a client to throw away what it computed for the upgrade epoch before
the upgrade is one sentence in validator.md. It names "shufflings, committees or proposer lookahead". It
does not name the payload timeliness committees of F and F+1 or the stake totals of F (the total active
balance and the base reward derived from it). The upgrade changes both.

Client-traps found that every client carries some per-epoch cache through its upgrades, and that the cache
traps rest on ports, since no vector reaches them. Lodestar, reviewed against this SHA, carries both
omitted kinds. So the rule a port would follow leaves two known traps unstated. This is wording, not
behaviour: the state transition is right, and the risk is a client that keeps a stale cache in good faith.

## Where

At `7122a2a9d`:

- [validator.md L207–L210](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L207-L210):
  "A client computes duties for these epochs from the upgraded state, see `upgrade_to_pq`, and drops any
  shufflings, committees or proposer lookahead it computed for them before the upgrade."
- [fork.md L43–L49](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L43-L49)
  says what the upgrade recomputes, but gives no rule for client caches.
- The two omitted kinds change at the upgrade:
  - The PTC window is cut to the first `PTC_SIZE_PQ` members of each entry
    ([fork.md L561–L562](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L561-L562)).
  - Validators that did not register are exited
    ([`compute_validators`, fork.md L270](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L270-L314)),
    which changes `get_total_active_stake`
    ([beacon-chain.md L1409–L1423](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1409-L1423)).
  - Every total read from the attesting set changes, through the sets the upgrade writes
    ([fork.md L466–L483](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L466-L483)).

## Evidence

By reading Lodestar at `4ccea14c10`; the full trace is in the
[Lodestar review](../reviews/2026-12-11-lodestar-client-review.md), §1, §2 and §7.

- **The epoch cache crosses the fork unchanged.** Lodestar's epoch cache is the same object before and
  after a fork upgrade
  ([stateCache.ts L214](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/stateCache.ts#L214)).
- **Its PTC view for F and F+1 stays at 512 members.** Its TS PTC view comes from the pre-fork epoch
  transition whenever that transition computed one, which it does at every fork after Gloas
  ([epochCache.ts L739–L752](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L739-L752)).
  A port that drops "shufflings, committees or proposer lookahead" keeps that 512-member view, and accepts
  PTC positions 32 to 511 that the spec rejects.
- **Its total for F comes from the Heze state.** The total and both base rewards for F are set at the end
  of F−1 from the Heze state
  ([epochCache.ts L697–L714](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L697-L714)).
  Two-totals ran this case: a node that carries the total and one that rebuilds it split at the upgrade
  epoch.
- **Other clients carry the same kinds.** Client-traps trap 3 names a 512-member PTC view in Lighthouse's
  node and Lodestar's JS path. Trap 5 lists carried totals in Teku, Lighthouse, Prysm, Lodestar and Nimbus.

No vector checks either kind: client-traps notes that no consensus-test format crosses the fork in gossip
validation.

## Proposed fix

One sentence in validator.md L207–L210: "... and drops any shufflings, committees, payload timeliness
committees, proposer lookahead, and totals of stake or rewards derived from the registry, that it computed
for them before the upgrade." A matching note on `upgrade_to_pq` in fork.md would put the rule where a
state-transition implementer reads.

Cost: wording only, no behaviour change. It does not replace a gossip-validation vector across the fork,
which client-traps lists as an open question.

## Resolution

Open.
