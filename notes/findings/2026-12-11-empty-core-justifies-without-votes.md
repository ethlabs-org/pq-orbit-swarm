---
kind: finding
title: A core emptied during a leak with less entry budget than its first entrant's balance stays empty, and the chain justifies and finalizes every epoch with no votes
status: open
severity: medium
authors: casparschwa:orbit-5
task: #25
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/analysis/2026-12-11-long-leak-and-recovery.md, ethlabs-org/consensus-specs@fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-core-only-finality.md
updated: 2026-12-11
---

## Summary

`get_total_balance` floors every total at one increment, so with an empty core both the core's total and its
participating stake are 1 ETH, and `weigh_justification_and_finalization` sees 3 · 1 ≥ 2 · 1: every epoch is
justified, and finality follows, with no votes. [fb9dcbd93](https://github.com/ethlabs-org/consensus-specs/commit/fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df)
was meant to prevent this by letting an emptied core take entrants during a leak, but only within the entry budget.
When the budget is smaller than the first-ranked entrant's effective balance, `compute_funded_core_entrants` admits
no one, the core stays empty, and the budget grows by the core entry churn alone, which an empty core's attesting
set (the orbit) makes tiny. The chain then finalizes without any accountable stake until the budget catches up: 100
epochs in a pyspec run on minimal, about 62 days in the mainnet model. Two conflicting branches can both finalize in
that window, and nobody is slashable for it (reasoned from the justification code; the runs show the empty core
justifying and finalizing, not two branches).

## Where

`specs/_features/pq/beacon-chain.md` at `2aef45d3d`: `update_core` with `is_core_entry_frozen`,
`get_core_entry_budget` and `compute_funded_core_entrants`; `process_justification_and_finalization` with
`get_total_core_balance`, and the inherited `get_total_balance` (phase0) and `weigh_justification_and_finalization`
(phase0).

## Evidence

Run with the pyspec at `2aef45d3d`, minimal preset, `CORE_SIZE` 16 and `ORBIT_SIZE` 8, the spec's own
`process_epoch` each epoch (script `leak_spec_runs.py`, scenario `core_empties`, in
[notes/analysis/2026-12-11-long-leak-and-recovery/](../analysis/2026-12-11-long-leak-and-recovery/)):

- A core of sixteen 32-ETH validators, all offline; outside it one online 8,192-ETH validator and fifteen online
  33-ETH validators. The leak starts at epoch 6 and drains the core; the members are ejected at 16 ETH, four an
  epoch, and the core is empty from epoch 4,471.
- The budget is then 849 ETH: 454.5 carried from before the leak, 256 banked by the sixteen 16-ETH departures, and
  138.5 of core entry churn added once the staying core was empty and entry no longer frozen. That is short of the
  8,192-ETH entrant that ranks first, so nobody enters.
- From epoch 4,471 to 4,570 the core is empty and the state justifies and finalizes every epoch
  (`finalized_checkpoint` 4,471 at the end of epoch 4,473, and so on), with no participation from any core member,
  because there is none. At 4,571 the budget covers the 8,192-ETH validator and the core refills.

On mainnet the first emptying of a large core is funded: 6,144 departures bank the budget up to its cap of 8,192 ETH,
and no candidate is larger. The same thing happens at the next emptying of a small core, which is what a core
restarted after a full outage is (see the analysis, part 2). Scenario `core_empties_twice` runs that path on the
pyspec: a core whose 8,192-ETH member exits early banks the full cap (from epoch 29); the core empties at epoch
4,534 and the cap funds one offline validator alone (7,772 ETH by then); it drains for 13,640 epochs and is ejected
with 16 ETH; the budget left, 498 ETH, cannot fund the next entrant (7,000 ETH), and the core is empty and finalizing
on no votes from epoch 18,174 to 18,531. The group model in the same folder
puts the mainnet window at 13,871 epochs (61.6 days) at the Hegotá forecast (61.3 to 61.6 days in all three populations), while the budget grows at 0.5 ETH an
epoch: the attesting set is the orbit alone, about 67k ETH, so the consolidation churn is 1 ETH and core entry churn
half of it.

## Proposed fix

Two one-line options, independent of each other:

1. **Never justify on an empty core.** In `process_justification_and_finalization`, skip the weighing (or treat the
   targets as unjustified) when the current core is empty, for example by returning early after computing the core.
   The chain then stays in the leak until the budget funds an entrant, about 62 days in the mainnet case above, but
   never finalizes without accountable stake. It also covers any other route to an empty core.
2. **Fund the first entrant of an empty core.** In `update_core` (or `get_core_entry_budget`), when the staying core
   is empty, raise the budget to at least the first-ranked entrant's effective balance. The core is then empty only
   when no candidate exists, and it restarts at once. The extra entry is at most `MAX_EFFECTIVE_BALANCE_PQ` once per
   emptying; the core it replaces has fully left, so the weak subjectivity accounting loses nothing it relied on. In
   the model this restarts the core on the epoch the last member leaves, and real finality returns then.

Option 2 restores liveness; option 1 is the guard on safety. Both together cost two lines.

## Resolution

Open.
