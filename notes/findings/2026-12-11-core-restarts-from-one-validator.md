---
kind: finding
title: A core emptied by a full-core outage restarts with one validator, which alone finalizes for about 72 days, and regrows by one seat every 70 to 73 days because core entry churn has no floor
status: open
severity: medium
authors: casparschwa:orbit-5
task: #25
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/analysis/2026-12-11-long-leak-and-recovery.md, notes/findings/2026-12-11-empty-core-justifies-without-votes.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, ethlabs-org/consensus-specs@ded0319a712e475e2fe21a33473ff10299a91ce5
updated: 2026-12-11
---

## Summary

If every core member stays offline through a leak, the leak ejects them all, by about day 66 for 8,192-ETH members.
Entry is frozen while any member stays, so the core does not refill as it shrinks. When the last member leaves, the
banked budget (capped at `MAX_EFFECTIVE_BALANCE_PQ`, [ded0319a7](https://github.com/ethlabs-org/consensus-specs/commit/ded0319a712e475e2fe21a33473ff10299a91ce5))
admits one 8,192-ETH validator. That validator alone justifies and finalizes, and ends the leak. After that the
core grows only by core entry churn, half the consolidation churn computed on the attesting set, which is now one
validator plus the orbit, about 75k ETH: 0.5 ETH an epoch. The next 8,192-ETH entrant needs about 16,000 epochs. In the
mainnet model the core holds 1 seat for the first 72 days after finality returns and 6 or 7 seats a year later. Finality
rests on 8,192 to 24,576 ETH of slashable stake in that year (with one validator every conflicting finalization
needs its vote; with seven, each needs five, so at least three overlap), and the weak subjectivity period is 258 to 272
epochs. Online stake outside the core, 9.8M ETH at the Hegotá forecast, cannot help: it enters at that same churn.

## Where

`specs/_features/pq/beacon-chain.md` at `2aef45d3d`: `update_core`, `is_core_entry_frozen`, `get_core_entry_budget`,
`get_core_entry_churn_limit` (`get_consolidation_churn_limit(state) // 2`, which counts only the attesting set,
through `get_total_active_balance`); `specs/_features/pq/weak-subjectivity.md`, `compute_weak_subjectivity_period`.

## Evidence

- Pyspec, minimal preset, `CORE_SIZE` 16, `ORBIT_SIZE` 8 (`leak_spec_runs.py`, scenario `core_empties`, in
  [notes/analysis/2026-12-11-long-leak-and-recovery/](../analysis/2026-12-11-long-leak-and-recovery/)): with the whole
  core offline the core empties at epoch 4,471 by ejection and restarts from the budget with the top-ranked candidate
  outside it, an 8,192-ETH validator. Minimal's churn quotients are 1/2,048 of mainnet's, so its churn is 2,048 times
  larger and the rest refills within 5 epochs; the mainnet rate comes from the model.
- Group model at mainnet sizes (`leak_model.py mainnet`, part C; checked against the pyspec runs in the same folder),
  the whole core offline, 50 online 8,192-ETH validators waiting outside it:

  | Population | Last member leaves | Seats 30 / 90 / 180 / 365 days after finality returns | Stake a year later | WS period |
  | --- | ---: | --- | ---: | ---: |
  | Hegotá forecast | day 66.3 | 1 / 2 / 3 / 6 | 49,152 ETH | 258 → 270 epochs |
  | Plateau | day 66.8 | 1 / 2 / 3 / 7 | 57,344 ETH | 258 → 272 epochs |
  | Today's credentials | day 59.5 | 1 / 2 / 3 / 7 | 57,344 ETH | 258 → 272 epochs |

- Who that validator is: the top-ranked candidate outside the core, largest effective balance first, ties broken by
  the orbit seed of the epoch after next. Several validators at 8,192 ETH tie, so the last proposer of the deciding
  epoch can choose among them by withholding its block, as the core-entry record measured for ordinary ties.
- If that validator is offline, the core stays frozen on it until it is ejected, about 64 more days, and the next
  emptying can be unfunded (the companion finding).
- Reasoned, not run: whoever controls that one validator controls finality, and the last proposer of the deciding
  epoch can bias which tied validator it is.

## Proposed fix

Options for the owners, with the model's numbers at the Hegotá forecast (part E of `leak_model.py mainnet`). All
keep entry frozen during a leak; none changes anything while the core is large, except churn on all active stake.

| Option | Change | Core 30 / 90 days after finality returns | Cost |
| --- | --- | --- | --- |
| Keep | none | 1 seat, 8,192 ETH / 2 seats, 16,384 ETH | Finality on one validator for months |
| Floor on core entry churn | `max(get_consolidation_churn_limit(state) // 2, config.MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA // 2)`, one line | 172 seats, 440k ETH / 6,144 seats, 872k ETH | Never binds at the three populations (their churn is 94 to 304 ETH); adds up to 64 ETH an epoch to the period's delta once the attesting stake falls below 8.4M ETH |
| Churn on all active stake | `get_total_active_stake` instead of the attesting set in the core entry churn | 537 seats, 531k ETH / 6,144 seats, 872k ETH | Changes normal operation slightly: core entry churn rises by the outside stake's share (about 29% at the Hegotá forecast, about 74 ETH an epoch), which shortens the weak subjectivity period by about 4% |
| Rebuild an emptied core | when the staying core is empty, rank the candidates and take `CORE_SIZE` with no budget, as `compute_upgrade_attesting_set` does at the fork | 6,144 seats, 871k ETH at once | An unbudgeted change of the whole core, but only when the previous core has wholly left; a few lines |

The 872k ETH is the 6,144 largest validators left outside the core in the model (the seats cap it, not the 9.8M ETH
outside, most of it in 32-ETH validators); the ejected stake can return only by new
deposits, through the activation churn (at most 256 ETH an epoch), as on mainnet after mass ejections. The floor or the
rebuild brings the number of validators that decide finality back to thousands within days; neither restores stake
faster than deposits do.

## Resolution

Open.
