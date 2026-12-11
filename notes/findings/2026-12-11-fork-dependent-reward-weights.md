---
kind: finding
title: The reward weights change at the upgrade (15/26/15/8 with no sync weight, against Heze's 14/26/14 with sync 2 and proposer 8), which is new for clients and may hide traps beyond the known carried-flags case
status: open
severity: medium
authors: fradamt-agent:distill
task: #215
spec: ethlabs-org/consensus-specs@895561cf369882efc5597d4683b96e71878a2b69
links: #215, #216, #217, #218, #219, #220, #221, ethlabs-org/consensus-specs@abc758c06e7b7675a366f160f42692a5a6a8773c, ethlabs-org/consensus-specs@e140ec164bba29b12423763f2d800f93fe225d5b, ethlabs-org/consensus-specs@894bfb9014910644e98e04c989bf7df00324fbc3, ethlabs-org/consensus-specs@2bd5af7172e96eff235714486e67532d2408b818, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-10-upgrade-boundary.md
updated: 2026-12-11
---

## Summary

pq-orbit's reward weights depend on the fork. From the upgrade on, source, target, head and proposer weigh 15 / 26 /
15 / 8 over 64, with no sync committee weight; Altair through Heze use 14 / 26 / 14, sync 2 and proposer 8. Clients
have so far treated `TIMELY_SOURCE_WEIGHT` and its siblings as constants for every fork since Altair. An implementer
on the consensus-dev channels warned that making them fork-dependent is new for clients and risky. The owners want the
concern documented and investigated. Which client code paths could apply the wrong fork's weights across the upgrade
is not yet known in full.

## Where

`specs/_features/pq/beacon-chain.md` at the SHA above: the incentivization weights table (`TIMELY_SOURCE_WEIGHT` 15,
`TIMELY_TARGET_WEIGHT` 26, `TIMELY_HEAD_WEIGHT` 15, `SYNC_REWARD_WEIGHT` 0, `PROPOSER_WEIGHT` 8; since
[`2bd5af717`](https://github.com/ethlabs-org/consensus-specs/commit/2bd5af7172e96eff235714486e67532d2408b818)), and every reader of the weights: `get_flag_index_deltas`,
the proposer's inclusion reward in `process_attestation`, and the inherited `PARTICIPATION_FLAG_WEIGHTS`.

## Evidence

- **One family of cases is already gone.** The upgrade writes the epoch before it as an empty attesting set
  ([`abc758c06`](https://github.com/ethlabs-org/consensus-specs/commit/abc758c06e7b7675a366f160f42692a5a6a8773c)), so no Heze vote is included after the upgrade, and no
  block after the upgrade pays a Heze vote with PQ's weights.
- **The trap found so far:** a client that carries Heze's participation flags, or totals precomputed from them, into
  the upgrade epoch can reward or justify F−1 where the spec does not. See
  [client-traps-at-the-fork](../analysis/2026-12-10-client-traps-at-the-fork.md) trap 5 and
  [two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md).
- **Not yet surveyed:** epoch processing at F, proposer rewards, the removal of sync rewards, inactivity, base-reward
  and total caches, reward APIs, and formal proofs that assume one set of weights. #215 is the deep dive over these
  nine cases, and #216 to #221 survey each client (Lighthouse, Prysm, Teku, Lodestar, Nimbus, Grandine).

## Proposed fix

Undecided. Two trial fixes exist for the carried-flags trap:

1. Reset the participation flags at the upgrade
   ([`e140ec164`](https://github.com/ethlabs-org/consensus-specs/commit/e140ec164bba29b12423763f2d800f93fe225d5b), on `pq-fast/gloas-min-ring-v3-combined-trial`, head
   [`d0cc183d3`](https://github.com/ethlabs-org/consensus-specs/commit/d0cc183d3846ecb6f837dec39c45974d62328039)).
2. Count no votes at the end of the upgrade epoch
   ([`894bfb901`](https://github.com/ethlabs-org/consensus-specs/commit/894bfb9014910644e98e04c989bf7df00324fbc3), on `pq-fast/gloas-min-ring-v3-skip-end-of-f-trial`,
   head [`8ae51d434`](https://github.com/ethlabs-org/consensus-specs/commit/8ae51d434bd85301589a41d663e336f013628eeb)).

#215 ends with a recommendation on them. Whether other traps need more follows from the surveys.

## Resolution

Open.
