---
kind: finding
title: The correlation penalty weighs every slashing against the attesting set's stake, so slashings outside the core cost 1.1 to 3.5 times mainnet's rate, and the spec does not say so
status: open
severity: low
authors: casparschwa:orbit-9
task: #48
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: notes/analysis/2026-12-11-slashing-core-and-orbit.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-10-core-only-finality.md
updated: 2026-12-11
---

## Summary

`process_slashings` is inherited unchanged, but its total, `get_total_active_balance`, now sums the current epoch's
attesting set because PQ redefines `get_active_validator_indices`. Slashed stake counts in full whatever its
position, while the total counts only the core and orbit. For a third of the core this is what makes the penalty full,
which accountable safety needs. For a correlated slashing among validators outside the core, which carry no finality
weight, it charges all active stake over attesting stake times mainnet's rate: 3.45 with today's credentials, 1.96
today merged, 1.28 at the Hegotá forecast and 1.08 at the plateau. No PQ text says so: `process_slashings` is not
listed as modified, and the core-only finality record calls this total "documented" although the spec has no note on
it.

## Where

At `7122a2a9d`: `process_slashings` (Electra) reads `get_total_active_balance` (phase0) over the redefined
`get_active_validator_indices` in
[pq/beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md),
whose note names `get_total_active_stake` for all active stake but not the totals that change with it.

## Evidence

Pyspec run at `7122a2a9d` ([spec_runs.py](../analysis/2026-12-11-slashing-core-and-orbit/spec_runs.py), scenario
`outside`, minimal preset, core 48, orbit 8): 1,280 ETH slashed among validators in neither the slashing epoch's set
nor the next one's lost 7.62% of their stake to the correlation penalty, against 6.17% if the total were all active
stake. In `third`, a third of the core lost 99.90% at its processing epoch against 84.5% with all active stake as
the total.

At mainnet sizes (42.58M ETH active, [mainnet.py](../analysis/2026-12-11-slashing-core-and-orbit/mainnet.py)), the
loss for a correlated slashing outside the core, against today's 15% and 30%:

| Population | Attesting set T | 5% of all stake slashed | 10% slashed | Full loss from |
| --- | ---: | ---: | ---: | ---: |
| Today's credentials | 12.34M | 51.8% | 100% | 9.7% of all stake |
| Today merged | 21.70M | 29.4% | 58.9% | 17.0% |
| Hegotá forecast | 33.14M | 19.3% | 38.5% | 25.9% |
| Plateau | 39.30M | 16.3% | 32.5% | 30.8% |

## Proposed fix

The owners choose between four totals. The numbers are the loss for a third of the core slashed / for 5% of all stake
slashed outside the core, Hegotá forecast (today's credentials in brackets):

1. **The attesting set** (today; keep it and state it): 100% / 19.3% (100% / 51.8%). Note, for example on
   `get_active_validator_indices`: "The churn limits, the builder payment quorum and the correlation penalty of
   `process_slashings` count the attesting set's stake. A third of the core slashed therefore loses its whole
   balance; a correlated slashing outside the core is charged the stake of all active validators over that of the
   attesting set times what it would be charged against all active stake."
2. **All active stake** (a copied `process_slashings` reading `get_total_active_stake`): 86.0% / 15.0% (29.8% / 15.0%),
   counting the slashed third's exits before processing. It weakens the deterrent behind accountable safety to C over
   all active stake at processing, except at the plateau, where it stays 100%.
3. **The core** (the core-only finality record's open question, one line): 100% / 19.3% (100% / 52.1%).
4. **Core slashings against the core, the rest against all active stake**: 100% / 15.0% in every population, but it
   needs a second slashings vector and a record of who was in the core when slashed.

The analysis favours 1 on these numbers: the extra charge falls on stake with no finality weight, and options 2 and
4 cost either the deterrent or new state.

## Resolution

Open.
