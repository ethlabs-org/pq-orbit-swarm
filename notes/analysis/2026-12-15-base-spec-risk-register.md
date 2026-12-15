---
kind: analysis
title: No consensus-splitting bug was found in base pq-orbit at ff59f2288, but the drift bound of the new core churn and the weak-subjectivity period it must cover are unproved, the proposer's attestation ordering let 15 distinct-data votes shut out an older slot's core votes, and six proof tasks now target the largest gaps
status: draft
authors: fradamt-agent:base-risk-register
task: -
spec: ethlabs-org/consensus-specs@ff59f22885e060ff0ac2e9e54a54689ec109eb6e
links: ethlabs-org/pq-orbit-swarm#410, ethlabs-org/pq-orbit-swarm#411, ethlabs-org/pq-orbit-swarm#412, ethlabs-org/pq-orbit-swarm#413, ethlabs-org/pq-orbit-swarm#414, ethlabs-org/pq-orbit-swarm#415, ethlabs-org/pq-orbit-swarm#374, ethlabs-org/pq-orbit-swarm#396, notes/findings/2026-12-11-empty-core-justifies-without-votes.md, notes/findings/2026-12-11-slashed-exit-queue-escapes-correlation.md, notes/findings/2026-12-11-slashing-total-outside-core.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, ethlabs-org/consensus-specs@e3f1fbb4a
updated: 2026-12-15
---

## Question

What can still go wrong in the base `pq-orbit` spec (Electra's 2,048 ETH maximum effective balance, no mass
consolidation, the drift-weighted core churn of 5f07d0fe8), ranked by likelihood times impact, what evidence exists for
each risk, and which property proved in EthLib would retire it?

## Method

- A read of `specs/_features/pq` at the SHA above against Heze and Gloas, including every inherited caller of
  `get_active_validator_indices` and `get_total_active_balance`, whose meaning PQ changes to the attesting set.
- An inventory of EthLib `work/fradamt/pq-ring` at 03e430012 from its `PQ-FORK.md`: proved, assumed, open, and stale
  against the spec. At that head EthLib models pq-orbit abe21137e plus the removal of the mass consolidation; the
  Electra cap (c49bb00df), the drift-weighted churn (5f07d0fe8) and the folded finality filter (67c2e66c5) were not yet
  ported (tasks 392, 396 and 403).
- A cross-family review by a GPT-family model, which recomputed every figure below and corrected four of the first
  draft's statements. All its corrections are taken.
- Two small models in this record's folder. `core_update_model.py` copies `compute_core_indices_and_update_churn` with
  stubbed accessors and asserts the displacement and progress properties on 3,000 random runs of 400 updates.
  `crowding_model.py` applies the guide's attestation ordering and the 16-attestation cap. Run each with `python3`.
  Neither is pyspec.
- Scores are likelihood times impact, 1 to 5 each, and are judgement. Nothing here was run in Lean or pyspec.

## Result

**No consensus-splitting bug was found.** The largest gaps are in what is proved, plus one finding in the honest
validator guide.

Figures derived from the spec text:

- **Weak subjectivity.** At a full core (12,582,912 ETH) with a 32 ETH orbit the churn limits are 386 (exit and core
  entry), 256 (activation) and 193 ETH (consolidation), and `compute_weak_subjectivity_period` returns 256 + 947 = 1,203
  epochs. The design bound of task 374, charged on both branches at the capped-ring rates (2,048 ETH an epoch plus
  15,360 ETH once), fits 914 epochs of churn and over 947 guarantees 22.98% of core stake slashable, against the 23.33%
  a 10% decay asks. This is a gap in what is proved, not a shown failure: no run sustains both maxima.
- **Correlation penalty.** It is assessed 4,096 epochs before withdrawability, and a slashing's bucket is cleared
  8,192 epochs after it. A slashed third of a full core takes 10,867 exit epochs at 386 ETH an epoch, so on a fresh
  queue 448,118 ETH of exits ahead of it starts an escape (Gloas at 34.8M ETH: about 1.18M ETH). The penalty divides
  by core plus orbit, so on time it charges 75% of the third when the orbit is all 2,048 ETH validators and 99.5% when
  it is all 32 ETH.
- **Justification without votes.** After the genesis skip the test is `3 * max(I, V) >= 2 * max(I, B)`, with `I` one
  increment, `B` the current core's stake and `V` the voting stake. With no votes it passes exactly when
  `2 * B <= 3 * I`, which for effective balances that are whole increments is `B < 2 * I` (task 412's worker
  corrected the first form). That includes a non-empty core of drained members. No unconditional bound on how long: every candidate can be
  exiting, and the upgrade writes one core for two epochs.
- **Churn door.** The churn limits read the attesting set, so exit churn is 386 to 512 ETH an epoch at a full core.
  Consolidation transfers are dropped while attesting stake is below 33 × 65,536 = 2,162,688 ETH, which is every
  network of 32 ETH validators; a switch to compounding is not gated. A test network needs at least 1,056 attesting
  validators at 2,048 ETH to exercise transfers.
- **Epoch totality.** A flag's participating stake is at most 8,192 × 2,048 ETH = 1.68 · 10^16 Gwei by seat count, and
  the flag numerator at most about 1.81 · 10^18, below 2^64. EthLib's cut of run totality at PQ was caused by the
  8,192 ETH cap, which the base no longer has. Proposer and per-slot committee availability stay real premises: a
  well-formed ring of 31 attesters leaves a slot with no committee, and `compute_ptc` fails.
- **Core update.** A displaced member is never in the target, so every entrant outranks it; some entrant is admitted
  once cumulative churn reaches three maximum effective balances (16 updates at 386 ETH, 48 at the 128 ETH floor), with
  no promise to a particular tied validator. The model found no counterexample; its longest stall was 47 updates.

**Finding from task 414, in the guide.** `validator.md` orders the previous slot's data first and orders by attesters
only within a slot, and `group_single_attestations` skips new data after 16 groups. After one missed slot, 15
one-attester data of the newer slot plus its honest data fill the 16, and the older slot's 192 core votes are left
out with signature capacity unused. Nothing is slashable. A withholding attacker stalls justification from about
18.4% of stake (`(1 - p)^2 < 2/3`). The draft fix e3f1fbb4a adds a rule that each waiting slot's first data comes
before any slot's second data. Residual in the model: when a slot's honest votes are split over two data, the second
data of an older slot is still dropped (72 of 192 in the modelled case); ordering the remaining data by attesters
across slots drops none.

The ranking, highest first:

| Risk | L×I | Evidence | What retires it |
|---|---|---|---|
| Registration falls short at the fork: a small core, large forced exits, liveness resting on enough registered candidates | 16 | Low-registration analysis; upgrade port proved | A threshold in finalized, active, unslashed, non-exiting candidates; upgrade liveness from that count |
| Clients diverge at the upgrade (caches, dependent root, three totals, reward weights) | 16 | Six client reviews; no implementation | Vectors per trap; a test network |
| The guide's attestation ordering drops an older slot's core votes | 16 | Task 414, checked by reading and by model | The guide fix; then a guide-following corollary |
| Quorum drift exceeds what accountable safety assumes under the new churn | 15 | Design argument; bound proved from two open laws under the old rule | Tasks 396, 374, 380, 381 |
| The weak-subjectivity period is not shown to cover the drift | 15 | Figures above | Task 415 |
| A slashed third is slashable but not fully burned | 12 | Figures above; an open finding | A fixed assessment epoch (owners' call), then a retention theorem |
| EthLib trails the spec | 12 | Three behaviour commits unported | Tasks 392, 396, 403 |
| No liveness theorem from PQ | 12 | Per-block and per-epoch lemmas only | Task 414 |
| An epoch transition fails at PQ | 10 | Stage totality proved; run totality cut at PQ | Task 413 |
| A core under two increments justifies with no votes | 10 | Figures above; an open finding | An owners' call on the test; task 412 states the exact floor |
| Economic security: a third of a full core is about 4.19M ETH, seats among tied validators by hash | 10 | Analyses at the 8,192 ETH cap, stale for the base | Refreshed analyses |
| Thin per-slot core committees for fork choice | 9 | Committee analysis at the 8,192 ETH cap | Refreshed analysis |
| Fast confirmation rests on open premises | 9 | Headline proved from named premises | Tasks 350, 390, 404 |
| Narrow churn door and the consolidation gate | 9 | Figures above | Keep the gate; test both sides of it |
| Deposits credited, refunded or dropped only for a listed reason | 9 | Deposit port proved; findings | A deposit ledger theorem (not filed) |
| Issuance above the curve in a bad orbit draw | 9 | Scaling bounds; an unproved issuance premise | A closed-form bound at the Electra cap (not filed) |
| A displacement evicts a better-ranked member | 8 | Hand proof and model | Task 410 |
| A weight reads a vote outside its own core | 8 | Per-function lemmas | Task 412 |
| Core stake leaves without a churn charge | 8 | Charges proved before PQ only | An attribution theorem on the base (not filed; task 400 is its twin) |
| Core entry stalls | 6 | Model | Task 411 |

## What it means for the spec

- Two questions are with the spec owners: fixing the correlation penalty's assessment epoch, and stopping a core with
  under two increments of stake from justifying without votes (either pass zero target balances below two increments,
  or compare raw vote sums against the floored total).
- The guide fix should cover split honest votes, and the ordering has no executable helper, so no test or theorem can
  pin it today.
- The security analyses computed at an 8,192 ETH cap with key merge do not describe the base branch.

## Open questions

- Whether a run can sustain the maximum churn on both branches over the whole weak-subjectivity period.
- The price of the split-vote residual under the draft guide fix.
- Mainnet reachability of a state in which every candidate is exiting.
