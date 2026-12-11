---
kind: finding
title: A slashed third of the core puts about 194 days of core-entry churn into the entry budget at once, and what the freed seats do not use pays for validators that displace core members two epochs after the slashing
status: open
severity: low
authors: casparschwa:orbit-9
task: #48
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: notes/analysis/2026-12-11-slashing-core-and-orbit.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-core-entry-and-churn.md, ethlabs-org/consensus-specs@61686ae9be263700dffaeda97b57967bdd9f0df4, ethlabs-org/consensus-specs@ea076ae65068a1ec14d4a2dd9c7043ef6cf1e3e8
updated: 2026-12-11
---

## Summary

A slashed core member stops being a candidate and leaves the core in the set fixed at the end of its slashing epoch,
whatever its exit queue, and `get_core_entry_budget` adds its effective balance to that update's budget. The spec
means that balance to refill the seats it frees. But the same budget also pays for entrants that outrank the
last-ranked members and displace them, which the weak subjectivity formula counts only at core-entry churn. Exits
release balance at exit churn; slashing releases it at once, so this route is largest after a mass slashing. It is
the open route "departed balance funds displacements" of the accountable-safety record, which has no finding of its
own; this one tracks it with the slashing numbers.

## Where

At `7122a2a9d`, [pq/beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md):
`get_attesting_candidates` (slashed validators are not candidates), `get_core_entry_budget` (carried balance, churn and
the departed effective balance), `get_qualified_core_entrants` (free seats first, then entrants that outrank staying
members) and `compute_funded_core_entrants` (one budget for both).

## Evidence

Pyspec runs at `7122a2a9d` ([spec_runs.py](../analysis/2026-12-11-slashing-core-and-orbit/spec_runs.py), minimal
preset, core 48 at 1,024 ETH, orbit 8), scenario `displace`: 12 core members raised to 2,048 ETH and sixteen
validators raised to 1,100 ETH one epoch before the 12 were slashed. In the update at the end of the slashing epoch
all sixteen entered: twelve into the freed seats and four in place of 1,024-ETH members (validators 14, 15, 21 and
38), paid from the 24,576 ETH the slashed left. At core-entry churn the sixteen need about 23 epochs. In
`third_queue` (16 freed seats, four 2,048-ETH entrants waiting) all four entered at once through freed seats; without
the slashing (`queue_only`) they entered one at a time, from 3 to 11 epochs after S.

At mainnet sizes ([mainnet.py](../analysis/2026-12-11-slashing-core-and-orbit/mainnet.py)), a third of the core
slashed puts C/3 into one update's budget, 43,400 to 43,700 epochs (193–194 days) of core-entry churn in every
population. Its 2,048 freed seats take at most 2,048 times the core's cut; the rest can pay for displacements:

| Population | Budget (C/3) | Freed seats at most | Left for displacements |
| --- | ---: | ---: | ---: |
| Today's credentials | 4.08M ETH | 3.87M | 0.21M |
| Today merged | 7.21M | 0.22M | 6.99M |
| Hegotá forecast | 11.03M | 0.58M | 10.45M |
| Plateau | 13.07M | 1.63M | 11.44M |

How much of that is used depends on how many validators outrank core members and wait for budget; the walk drops the
rest. A party that expects the slashing can hold such validators and regain that many seats two epochs after the
slashed third left; at core-entry churn they would wait up to 194 days.

## Proposed fix

The owners choose between:

1. **Fund only freed seats from departed balance**: trial
   [61686ae9b](https://github.com/ethlabs-org/consensus-specs/commit/61686ae9be263700dffaeda97b57967bdd9f0df4) with
   [ea076ae65](https://github.com/ethlabs-org/consensus-specs/commit/ea076ae65068a1ec14d4a2dd9c7043ef6cf1e3e8), on an
   earlier base and not landed. A displacement draws only on the carry and the churn, so after a mass slashing only
   the freed seats refill at once. A few lines of spec, plus consolidation churn counted at 4/3 in the weak
   subjectivity period (period 4.5 / 4.8 / 4.8 days in the accountable-safety record's populations).
2. **Accept it** and say in `update_core`'s note that departed balance, including a slashed member's, also funds
   displacements.

## Resolution

Open.
