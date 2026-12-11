---
kind: finding
title: Tied validators at the core's cut rotate at a fifth of the churn pace with one tie on each side, and not at all at the 2,048 cap, because the entry budget is dropped whenever the tied entrant loses its tie-break
status: open
severity: low
authors: casparschwa:orbit-4
task: #24
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: ethlabs-org/consensus-specs@6ece4b7bb46878364564bfba8528c0cb104136f3, ethlabs-org/consensus-specs@79afbba74c057ab4efa3b1ec8e7b51bb80163117, ethlabs-org/consensus-specs@98f9ffe58955f986b6bb7b2b2eb850f7c80068bc, ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e, notes/analysis/2026-12-11-core-and-orbit-steering.md, notes/analysis/2026-12-10-core-entry-and-churn.md
updated: 2026-12-11
---

## Summary

The note on `get_core_rank` says ties in effective balance are broken by a per-epoch hash "so tied validators rotate
through the core", and the `BeaconState` note says `core_entry_balance` is "the entry budget kept for waiting core
entrants". When only a few validators on each side share the cut's balance b, and b is above one epoch's core entry
churn c, neither holds fully: in every epoch in which the best tied entrant ranks below the worst tied incumbent, no entrant
qualifies, the walk ends without a blocked entrant, and the carried budget drops to zero although a tied entrant is
waiting. A tied entrant then enters only after n = ceil(b / c) consecutive epochs of winning its pairing. With one
tied validator on each side, rotation runs at 19% of the churn pace at the Hegotá forecast and the plateau, and not at
all at today's 2,048 cap (bar about 1,892 ETH, churn 94 ETH, n = 21: zero swaps in 80,000 model epochs). The
incumbent keeps its seat. Nothing here weakens a bound: a dropped budget only slows entry.

## Where

`specs/_features/pq/beacon-chain.md` at `pq-orbit` 6ece4b7bb46878364564bfba8528c0cb104136f3 (this record was first
written at the `spec` SHA above, where the same logic was split over `get_qualified_core_entrants`,
`compute_funded_core_entrants` and `update_core`; the rewrite into one function changed no result, see Evidence):

- `get_core_rank` ([L1456–1477](https://github.com/ethlabs-org/consensus-specs/blob/6ece4b7bb46878364564bfba8528c0cb104136f3/specs/_features/pq/beacon-chain.md#L1456-L1477)) and its note, the tie-break re-drawn each epoch from
  `get_seed(state, epoch, DOMAIN_ORBIT)`;
- `compute_core_indices_and_update_churn` ([L1659–1711](https://github.com/ethlabs-org/consensus-specs/blob/6ece4b7bb46878364564bfba8528c0cb104136f3/specs/_features/pq/beacon-chain.md#L1659-L1711)): the target core is the top `CORE_SIZE` by
  rank of the core and the non-exiting candidates, and its validators outside the core are the entrants. A tied entrant
  that loses the tie-break is not in the target, so the entrant list is empty, and
  `state.core_entry_balance = budget if len(admitted) < len(entrants) else Gwei(0)` drops the carried budget although
  that entrant is waiting;
- the `BeaconState` note on `core_entry_balance` ([L640–646](https://github.com/ethlabs-org/consensus-specs/blob/6ece4b7bb46878364564bfba8528c0cb104136f3/specs/_features/pq/beacon-chain.md#L640-L646)).

## Evidence

**Re-checked (2026-12-11).** An independent re-check of the rewritten `update_core` found it equivalent to the old
one on 420,579 scenarios (same core, same order, same carried budget), and ran this record's own script with the
published numbers reproduced exactly at `pq-orbit` 3d396fa7aa211340a13948141768e13859c0d17e (before the rewrite),
79afbba74c057ab4efa3b1ec8e7b51bb80163117 and 98f9ffe58955f986b6bb7b2b2eb850f7c80068bc. At 6ece4b7bb, by reading, the
function's cut, walk and carry are unchanged; that commit only stores the core in rank order. The finding stands.

Spec runs, mainnet preset, a full core of 6,144 on constructed states, 400 updates of `process_attesting_set_update`
each, scripts `ties.py` and `ties_model.py` in
[notes/analysis/2026-12-11-core-and-orbit-steering/](../analysis/2026-12-11-core-and-orbit-steering/):

| Tied incumbents / entrants | b (ETH) | c (ETH) | Swaps | Pace c / b over 400 | Updates with the budget dropped |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 / 1 | 283 | 260.5 | 67 | 368 | 200 |
| 1 / 1 | 600 | 265.5 | 29 | 177 | 199 |
| 1 / 1 | 1,000 | 272.0 | 9 | 109 | 212 |
| 2 / 2 | 283 | 260.5 | 162 | 368 | 65 |
| 8 / 8 | 283 | 260.5 | 367 | 368 | 0 |

A worked step from the 1 / 1 run at 283 ETH: an update ends with the budget at 521 ETH, enough for the tied entrant,
but that epoch's hash ranks it below the tied incumbent, so no entrant qualifies, nothing enters, and the next update
starts from 260 ETH. The model of the rule, checked against these runs (66.2 ± 6.3, 28.3 ± 4.4, 13.1 ± 3.2, 166.4 ±
6.8 and 366.8 ± 0.9 swaps), gives swaps as a share of the churn pace with K tied on each side:

| Population (bar, churn) | K = 1 | K = 2 | K = 3 | K = 4 | K = 8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hegotá forecast (283, 252) | 19% | 47% | 70% | 87% | 100% |
| Plateau (794, 299) | 19% | 61% | 84% | 94% | 100% |
| Today at the 2,048 cap (1,892, 94) | 0% | 8% | 53% | 84% | 100% |

Whether the cut is thin after the fork is not known; the bar's rise in the core-entry record (283 to 610 ETH over
1,000 entrants at the Hegotá forecast, 794 to 3,201 at the plateau) suggests about three validators per 1-ETH step near
the bar at the Hegotá forecast and fewer than one at the plateau. A proposer holding the last slot of an epoch can
also choose a mix in which the waiting tied entrant loses, dropping a carry built over the last n epochs.

## Proposed fix

The owners choose between:

1. **Keep the code and narrow the notes.** Say that tied validators rotate at up to the pace of core entry churn when
   many share the cut's balance, more slowly when few do and that balance exceeds one epoch's churn, and that the
   budget is kept only while a qualified entrant waits. No behaviour change; the incumbent advantage at a thin tie
   stays.
2. **Keep the budget at a tie.** In `update_core`, when the walk ends with every qualified entrant funded and the next
   ranked entrant has the same effective balance as the staying member it was paired with, carry the unspent budget,
   capped at that entrant's effective balance. A few lines and one test (a 1 / 1 tie at a balance above the churn,
   where the entrant must enter within a bounded number of epochs). Run on the spec with `update_core` replaced
   (`ties.py ... carry_ties`, not the spec): 135 swaps for 1 / 1 at 283 ETH (spec 67), 77 at 1,000 ETH (spec 9), 326
   for 2 / 2 (spec 162). In the model it brings every case above to 37–100% of the pace, 91% for 1 / 1 at the 2,048
   cap. The carry is at most one entrant's balance, so at most 8,192 ETH where the core-entry bound has it below
   8,192 ETH (plus churn, plus departures): the bound and the weak subjectivity accounting change by less than one
   increment. It adds one more case where budget carries, and
   a proposer's choice of the last mix still picks which tied validator swaps.

A third option, a tie-break seed fixed for several epochs, would keep the same entrant at the head while the budget
builds, but it lengthens how long a ground seed lasts; not run.

## Resolution

Open.
