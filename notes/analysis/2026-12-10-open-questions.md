---
kind: analysis
title: Open questions on pq-orbit at 30c8fc45e, the largest being fork-choice weights while justification is before the upgrade and whether large pools can register in time
status: draft
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethereum/consensus-specs#5982, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-attesting-set-alternatives.md
updated: 2026-12-11
---

## Question

Which questions about pq-orbit are still open at the spec head, which need an owner's decision, and which need
more analysis? Each item names the record that holds its evidence.

## Method

Collected from the "Open questions" sections of the records listed in
[design-overview](2026-12-10-design-overview.md), deduplicated, and grouped by who has to act. Status is as of
30c8fc45e. This record stays `draft` while questions remain; an answered question moves into the record it belongs
to, and the line here is removed.

## Result

### Decisions for the owners

| Question | Options | Evidence |
| --- | --- | --- |
| How fork choice weighs votes of epoch F while the justified checkpoint is before F | Accept the documented gap; target membership at justified balances (latest recommendation, on a trial branch); an upgrade that activates only once an epoch shortly before it is finalized | [upgrade-boundary](2026-12-10-upgrade-boundary.md) §3 |
| Which upgrade-boundary trials to land | Fast-confirmation code guard; PTC IGNORE guard for votes cut from Heze's window; PTC equivocation handling; attester and proposer seed domains; keeping Heze's proposers for F; ignoring builder bids for F; skipping weighting at the end of F; slashed members staying seated | [upgrade-boundary](2026-12-10-upgrade-boundary.md), [client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md) |
| Whether departed core balance should fund only freed seats, with consolidation weighted 4/3 in the weak subjectivity period | Lowers the stated period by about 0.3 days and makes it a true bound | [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md) |
| Which stake the weak subjectivity period protects when slashed core seats refill outside churn | The spec assumes all stake slashed in the period counts; keeping slashed members seated until exit is the alternative | [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md), [core-entry-and-churn](2026-12-10-core-entry-and-churn.md) |
| A separate slashing limit per block | 128 signatures and 64 slashings within the 1,024 cap, decided in principle and on a trial branch, not in the spec; at one slashing a block, slashing a third of the core by unique-data pairs takes about 7 hours | [networking-and-block-limits](2026-12-10-networking-and-block-limits.md) |
| `AttestationData` items per block | Keep the inherited 8, raise to 32 for four-slot catch-up blocks, or follow upstream's 16 | [networking-and-block-limits](2026-12-10-networking-and-block-limits.md) |
| Whether `process_slashings` measures against the core | One line; a third of the core would then be slashed in full | [core-only-finality](2026-12-10-core-only-finality.md) |
| Deposit front-running after the fork | Keep it an accepted risk under EIP-8205 preregistrations, or adopt an address-match-or-refund rule | [keys-and-registration](2026-12-10-keys-and-registration.md) |
| An incentive to merge to 8,192 | Without one, the core's share of stake and its Nakamoto coefficient depend on who merges | [maxeb-8192](2026-12-10-maxeb-8192.md), [nakamoto-coefficient](2026-12-10-nakamoto-coefficient.md) |
| An owner-only way to raise an existing validator's cap after the fork | Dropped with the 0x02 switch raise; could return gated to the withdrawal address | [maxeb-8192](2026-12-10-maxeb-8192.md) |

### Spec text to correct or add

- The note on `process_attesting_set_update` says caches keyed by the seed stay correct. Two equivocating blocks
  share a seed while one can carry a slashing that changes the set, so the seed half looks false; either correct the
  note or change the seed ([client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md)).
- The `XMSSSignatures` SSZ limit (about 248 MB) bounds nothing; it could be tightened to the cap
  ([networking-and-block-limits](2026-12-10-networking-and-block-limits.md)).
- Missing test vectors at 30c8fc45e: carried Heze votes or totals at the end of F; the core-entry budget reading the
  total after effective-balance updates; a block pushed over the cap by slashing signatures
  ([client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md)).
- A cross-fork `gossip_validation` test format, the only kind of vector that reaches the cache traps.
- The weak subjectivity guide should say which stake counts toward its threshold.

### Outside the consensus specs

- **Registration in time.** Lido's withdrawal vault (9.34M ETH on the snapshot), EigenPods (2.09M), Rocket Pool
  (0.45M) and smaller upgradeable contracts each need a working EIP-8483 path by the fork; each that misses is exited
  whole ([keys-and-registration](2026-12-10-keys-and-registration.md)).
- **Forced withdrawals.** Whether pool contracts handle a mass exit withdrawable at F + 2^14 epochs; Lido's oracle
  processes about 9,435 newly exited validators a day against 152,382 in one epoch.
- **Distributed validators** have no leanXMSS key generation yet, so their keys cannot register.
- **Leaf state.** No standard format carries XMSS leaf state between clients or machines; on devnets, every client
  could reuse a leaf after a data wipe.
- **#5976's execution-layer change.** If skipping the proof of possession for consolidation entries misses the Heze
  freeze, the shared-key fallback needs its own Heze change ([maxeb-8192](2026-12-10-maxeb-8192.md)).
- **EIP-8148 in Hegotá.** If scheduled, its clamp and fork-time rewrite of 0x02 credentials must leave in-range bytes
  alone.
- **Beacon API `dependent_root` for epoch F's duties.** Validator clients refetch duties only when it changes, and
  F's duties depend on F−1's last block.
- **Chunked block propagation and mesh degree 4.** The propagation simulations that pass the 1,024-signature worst
  block assume both; neither is specified anywhere.
- **New builders after the fork.** At 30c8fc45e no builder can join after the fork. Builder entry with EIP-8205
  builder preregistrations landed on `pq-orbit` afterwards, from
  [b98ed259c](https://github.com/ethlabs-org/consensus-specs/commit/b98ed259cbebf51954a08db3216d89f891a5e791) to
  [bda788d40](https://github.com/ethlabs-org/consensus-specs/commit/bda788d4083c74cf06d86acf4c46eed105f319e9), the
  head of `pq-orbit` on 2026-12-10; it is not yet covered by these records.

### More analysis needed

- The late-block race at F's second slot, which no weighting rule closes.
- Answered: the core tie-break mismatch while J < F is removed by the at-upgrade checkpoint states every weighting
  option builds on, in a run ([upgrade-boundary](2026-12-10-upgrade-boundary.md) §4).
- The cross-upgrade accountable safety bound (2C − H)/3, inferred and never run; and how much stake escapes slashing
  because BLS evidence from Heze's last epochs cannot be processed after F.
- The departed-balance worst case for the weak subjectivity period, not recomputed at 30c8fc45e.
- Committee security with RANDAO bias, runs of attacker slots, Gloas payload nodes, vote splitting and entity
  grouping, all unmodelled and each raising reorg rates; the PTC walk on fork-day populations of the core plus orbit.
- Nakamoto cells where the core's cut falls inside a tie, recomputed with the orbit-seed tiebreak; fresher entity
  labels.
- Whether the fork-day population reaches the forecasts; with today's credentials at the 2,048 cap the core holds
  12.3M ETH.
- Whether orbit seats known an epoch ahead let pool nodes sleep between seats, and whether one subnet without
  validators (about 0.52 MB a slot for every node) holds up, which was not simulated on its own.
- Whether to tell pools and smoothing pools about the monthly income spread of small validators (8–22%).

### Later forks

- Raising `CORE_SIZE` toward every candidate once leanVM aggregation lands, then deleting the orbit; lowering it
  would need a trim in that fork's upgrade, since `update_core` never shrinks the core.
- Whether the orbit returns to fork choice if aggregation makes it large.
- Stake-weighted committee draws, which would make per-slot risk independent of MaxEB.
- Plain stake-weighted sampling, if consolidation is observed with the threshold at 8,192 signers below about
  3,000 ETH.
- Recovering 0x00 stake with a Lamport signature over its withdrawal key, which needs nothing from this fork.

## What it means for the spec

The owner decisions above are the spec work left before review. Each becomes a task or a decision record in this
repository when taken up.

## Open questions

This record is the list.
