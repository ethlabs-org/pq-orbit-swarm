---
kind: analysis
title: While any part of the core stays online, a weeks-long leak shrinks the core little and ends as on Heze; a core that goes wholly offline is ejected by about day 66, restarts with one validator that alone finalizes, regrows one seat about every 72 days, and can finalize with no votes
status: final
authors: casparschwa:orbit-5
task: #25
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/findings/2026-12-11-empty-core-justifies-without-votes.md, notes/findings/2026-12-11-core-restarts-from-one-validator.md, notes/analysis/2026-12-11-leak-core-and-orbit.md, notes/findings/2026-12-11-orbit-leak-shelter-unstated.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-upgrade-boundary.md, ethlabs-org/consensus-specs@fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df, ethlabs-org/consensus-specs@ded0319a712e475e2fe21a33473ff10299a91ce5
updated: 2026-12-11
---

## Question

What does the chain look like after days or weeks without finality, and does it recover cleanly? During a leak no
validator enters a non-empty core, so the core only shrinks, while justification counts the core alone. Five parts:
(1) how the core's size and stake evolve under plausible exit and ejection rates, and whether a small remainder of the
core can end up deciding finality; (2) what happens when the core empties, which lets entry resume; (3) how fast the
core refills once finality returns, and who is in it; (4) the weak subjectivity period through all of this; (5)
anything that leaves the chain stuck or lets a small group finalize. Per-validator incentives during a leak are
[task #22's record](2026-12-11-leak-core-and-orbit.md); this one stays at the level of the chain.

## Method

**Read** at `2aef45d3d`: `update_core`, `is_core_entry_frozen`, `get_core_entry_budget`,
`get_qualified_core_entrants`, `compute_funded_core_entrants`, `get_displaced_core_validators`,
`get_core_entry_churn_limit`, `process_justification_and_finalization` and `get_total_core_balance` in
[beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md);
`compute_weak_subjectivity_period` in
[weak-subjectivity.md](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/weak-subjectivity.md);
and the inherited `get_total_balance`, `weigh_justification_and_finalization`, `process_registry_updates` (ejection
at `EJECTION_BALANCE`), `compute_exit_epoch_and_update_churn` and `get_exit_churn_limit` (Gloas).

**Ran**, scripts in [2026-12-11-long-leak-and-recovery/](2026-12-11-long-leak-and-recovery/):

- `leak_spec_runs.py` drives the pyspec built at `2aef45d3d` (`make build`, uv 0.13.14) through four scenarios on the
  minimal preset, `CORE_SIZE` 16 and `ORBIT_SIZE` 8 overridden as the PQ tests do. Each epoch, online members of the
  epoch's attesting set get all three flags, offline ones none, and `process_epoch` runs; no blocks. Exits other than
  ejections start with `initiate_validator_exit`, as a full-exit request would. Everything else is the spec's code.
  Runs take 2 to about 40 minutes each on one core; outputs are the `*.log` and `*.csv` files.
  An `ORBIT_SIZE` of 4 failed: once the attesting set had fewer members than the 8 slots, a slot committee was empty
  and `compute_ptc` failed its assertion `total > 0`. On mainnet the orbit alone puts 64 validators in each slot, so
  this is a property of the test size only.
- `leak_model.py` re-implements, per group of identical validators, the rules above (scores, penalties, hysteresis,
  ejection through the exit queue, justification and finalization bits, `update_core` with its budget and frozen
  branch, the period). `python3 leak_model.py compare <scenario> <csv>` replays a pyspec scenario and compares them
  epoch by epoch and lists the epochs where the core's size or the leak flag changes (below; output in
  `compare_output.txt`, whose "largest differences" for the two emptying runs only reflect a few epochs' offset).
  `python3 leak_model.py crosscheck` compares its leak length with #22's `model.py`, which
  it imports from that record's folder; they agree within 2 epochs at offline shares 0.34 to 0.90. `python3
  leak_model.py mainnet` prints the mainnet tables, kept as `mainnet_output.txt` (about 45 minutes, standard library
  only); the crosscheck's output is `crosscheck_output.txt`.
- Mainnet populations: stylized cores matching the core stake, seat count and smallest member of the earlier records
  (Hegotá forecast: 33.66M ETH, smallest 283 ETH; plateau: 39.87M, 794; today's credentials at the 2,048 cap: 12.25M,
  1,891), and groups outside the core matching their candidate counts and expected orbit stake (about 67k, 83k and
  90k ETH). The balance classes are invented; the leak's stake dynamics depend on them only through when members reach
  the ejection balance. Offline validators outside the core leak in expectation (drawn with probability K/C), as #22
  found exactly. One epoch is 6.4 minutes, 225 a day.
- Further simplifications of the model: ties in effective balance are broken by group order, and a tied entrant never
  displaces an incumbent (the spec breaks ties by a per-epoch hash, so tied candidates rotate through the core within
  the budget); balances outside the core are fixed; there are no deposits, consolidations, withdrawals or proposer
  rewards. Ties matter only for rotation among equal balances, which none of the mainnet tables depends on.
- The column "if every validator counted" is run with the same model, the whole active set made the core
  (`all_count`): a counterfactual of how Heze counts, with pq-orbit's churn, not a model of Heze.

**Reasoned**, not run: the fork-choice and safety consequences of an empty core,
the weak subjectivity reading in part 4, and the fixes' costs beyond their modelled numbers.

### The model against the pyspec

| Scenario (minimal) | Pyspec | Model |
| --- | --- | --- |
| `half_offline`: 16 × 2,048 ETH, 8 offline | leak from epoch 6; finality back at 4,702 with all 16 seats, 24,576 ETH | identical at all 123 compared epochs |
| `two_thirds_offline`: 8 × 2,048 and 4 × 40 offline, 4 × 2,048 online; two 8,192-ETH validators wait outside | 40-ETH members ejected at 5,328 (12 seats); finality back at 6,708; seats refilled 6,724 to 6,745 | same ejection, finality and refill epochs; carry within 255 ETH |
| `core_empties`: 16 × 32 ETH, all offline; one online 8,192 ETH outside | ejected 4,468 to 4,471; core **empty** 4,471 to 4,570 and finalizing; 8,192 ETH enters at 4,571 | empty 4,468 to 4,577 and finalizing; enters at 4,578 |
| `core_empties_twice`: 15 × 32 ETH and one 8,192 ETH whose exit starts at epoch 10, all offline; outside, an offline 8,192 ETH ranked first, an online 7,000 ETH second, 62 online 33 ETH | carry at the cap from epoch 29; restart at 4,534 with the offline validator alone (7,772 ETH after its orbit draws); it is ejected and the core is **empty** 18,174 to 18,531 and finalizing; the 7,000-ETH validator enters at 18,532 | restart at 4,532; empty 18,196 to 18,579 and finalizing; entry at 18,580 |

The differences are timing of a few epochs where churn matters: the model uses the orbit's expected stake, while in
the pyspec the churn jumps with whether a large validator is drawn into the orbit (on minimal, 8 of 16 or 64).

## Result

### 1. With part of the core online, the core keeps its seats and the online part ends the leak as on Heze

How long the leak lasts for a given offline share of the core is #22's table: 21.4 days at half the core offline,
34.4 at three quarters, 43.7 at nine tenths, with frozen entry costing about 2 days of the 21.4. This model gives the
same numbers within 2 epochs (crosscheck above); the table below counts days from genesis, so its figures can be
0.1 day above #22's. What the chain looks like when finality returns, nobody exiting voluntarily, the
whole offline share offline from the start:

| Offline share of core stake | Hegotá forecast: seats / core stake at return (online) | Departed seats | WS period at return | Plateau: stake at return | Today's credentials: stake at return | If every validator counted (counterfactual), Hegotá / today's |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 0.34 | 6,144 / 33.32M (22.22M) | 0 | 1,148 epochs | 39.47M | 12.13M | no leak / no leak |
| 0.50 | 6,144 / 25.24M (16.83M) | 0 | 1,134 | 29.90M | 9.19M | 12.5 days / no leak |
| 0.75 | 6,144 / 12.62M (8.41M) | 0 | 1,084 | 14.95M | 4.59M | 26.0 days / no leak |
| 0.90 | 5,453 / 5.05M (3.37M) | 691 | 1,032 | 5.98M | 1.83M | 31.8 days / no leak |
| 0.99 | 3,922 / 0.50M (0.34M) | 2,222 | 393 | 0.59M | 0.18M | 35.3 days / no leak |

- **The core shrinks in seats only by ejection, which comes late.** A member is ejected once its effective balance
  reaches 16 ETH: about 43 days for a 283-ETH member, 56 days at 1,891 ETH, 64 days at 8,192 ETH. Up to three quarters
  offline, finality returns first and every seat is kept; at nine tenths the smallest offline class goes (691 seats at
  the forecast, none at the plateau, whose smallest members hold 794 ETH).
- **Voluntary exits are capped by the exit churn, which all validators share.** If online core members took the
  whole exit churn (about 1,029 ETH an epoch at the forecast) from the first epoch, half the core offline would leak
  27.8 days instead of 21.4, and finality would return with 5,371 seats and 15.74M ETH (10.50M online) instead of
  6,144 and 25.24M. Exits cannot shrink the core fast: at most about 0.7% of the forecast core a day.
- **Slashed members leave at once**, outside the exit queue, as the core-entry record describes; nothing above rests
  on slashings.
- **Who decides finality** is the online part of the core, so the remainder is small only when nearly all of the core
  is offline: 3.37M ETH at nine tenths, 0.34M at 99%, with a third of the core's stake, 1.68M and 0.17M ETH, slashable
  for conflicting finalization. This is the same shape as Heze's leak, with one difference: the share that matters is
  the core's, and online stake outside it cannot count. At the forecast, a 99% core outage leaves about 10M ETH online
  outside the core, which Heze's rules would count from the start (35 days); pq-orbit finalizes with the 0.34M inside.
  With today's credentials the core is 28% of active stake, so no core outage alone would stall Heze at all. Both are
  the accepted trade of core-only finality, quantified.

### 2. A core that goes wholly offline empties by ejection, restarts with one validator, and can finalize with nobody

When no core member is online, nothing ends the leak until the whole core is ejected. At the forecast the first
ejection is on day 43.4 and the last member leaves on day 66.3 (plateau 66.8; today's credentials 59.5). Entry is
frozen until the staying core is empty, and the departures bank the budget to its cap, 8,192 ETH.

- **The restart is one validator.** On the epoch the last member leaves, the cap funds the top-ranked candidate
  outside the core, an 8,192-ETH validator if any exists. The next entrant does not fit, so the core of the epoch
  after next is that one validator. Entry freezes again, since the staying core is no longer empty and the leak is
  still on; if it is online it justifies alone, finalizes, and ends the leak. **One validator holding 8,192 ETH then
  decides finality**; any conflicting finalization needs its vote, so its 8,192 ETH is all that is slashable, chosen by effective balance and, among tied 8,192-ETH validators, by
  the orbit seed, which the last proposer of the deciding epoch can steer by withholding its block.
- **It regrows one seat about every 72 days.** Core entry churn is half the consolidation churn on the attesting set,
  now one validator plus the orbit, about 75k ETH: 0.5 ETH an epoch. With 50 online 8,192-ETH validators waiting (for
  example targets of consolidations that completed during the leak), the model has 1 seat for 72 days after finality
  returns, 2 at 90 days, 3 at 180 and 6 at a year (49,152 ETH; 7 at the plateau, where two conflicting
  finalizations need 5 of 7 votes each, so at least 3 validators, 24,576 ETH, are slashable). Without waiting 8,192-ETH validators
  the seats fill faster with smaller ones, but the stake grows at the same 0.5 ETH an epoch. Filed as
  [a finding](../findings/2026-12-11-core-restarts-from-one-validator.md).
- **If the restarted validator is offline, the chain finalizes with no votes.** It stays the whole core, frozen, until
  it is ejected about 64 days later, departing with 16 ETH. The budget left is what remained after it entered plus
  16 ETH, short of the next entrant, so nobody enters. With an empty core, `get_total_balance` floors both the core's
  total and its target stake at 1 ETH, and 3 · 1 ≥ 2 · 1 justifies every epoch. At the forecast, with a 7,000-ETH
  validator next in rank, the model's core is empty and finalizing for 13,871 epochs (61.6 days) while the budget
  grows at 0.5 ETH an epoch. On minimal the pyspec shows the same on the first emptying already, since sixteen small
  departures cannot bank 8,192 ETH: 100 epochs of an empty core finalizing (`core_empties`). `core_empties_twice`
  runs the mainnet path on the pyspec: the banked cap restarts the core with one offline validator, which drains for
  13,640 epochs and is ejected, and the core is then empty and finalizing for 358 epochs, until the budget reaches the
  7,000-ETH entrant.
  [fb9dcbd93](https://github.com/ethlabs-org/consensus-specs/commit/fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df) was meant
  to rule this out but funds entrants only within the budget. Filed as
  [a finding](../findings/2026-12-11-empty-core-justifies-without-votes.md).
- Reasoned: an empty core also has no fork-choice weight (fork choice counts the core only), so the head follows
  proposer boost alone, and two branches can each finalize their own checkpoints with nobody slashable.

### 3. After finality returns, seats refill at the entry churn and stake hardly at all

Offline members coming back as finality returns, 50 online 8,192-ETH validators waiting outside:

| Population, offline share | Seats freed | Seats refilled after | Core stake at return → +30 / +180 / +365 days |
| --- | ---: | ---: | --- |
| Hegotá, 0.75 | 0 | - | 12.62M → 13.21M / 13.27M / 13.35M |
| Hegotá, 0.90 | 691 | 68.6 days | 5.05M → 5.33M / 5.77M / 5.81M |
| Hegotá, 0.99 | 2,222 | over a year | 0.50M → 0.54M / 0.70M / 0.99M |
| Plateau, 0.99 | 1,430 | over a year | 0.59M → 0.63M / 0.84M / 1.19M |
| Today's credentials, 0.90 | 0 | - | 1.83M → 1.93M / 2.48M / 3.29M |
| Today's credentials, 0.99 | 2,040 | over a year | 0.18M → 0.20M / 0.28M / 0.40M |

- The carry gives one 8,192-ETH entrant at once, then the core entry churn takes over, and it is computed on the
  shrunken attesting set: at 5M ETH it is about 38 ETH an epoch, at 0.5M about 4.
- **Who enters first**: the largest validators outside the core, so waiting 8,192-ETH validators take freed seats one
  at a time and hold back every smaller entrant behind them (`compute_funded_core_entrants` stops at the first entrant
  it cannot fund). That is the 68.6 days at nine tenths: 691 seats wait behind 50 large entrants. In the
  `two_thirds_offline` run the two waiting 8,192-ETH validators took the first two freed seats and two 33-ETH
  validators the last two, which then rotated among tied candidates every epoch.
- **Drained members keep their seats** unless an entrant outranks them; those that fall below the largest outsiders
  are displaced at the entry churn. Their stake comes back only through top-ups (deposits, at the activation churn of
  128 to 256 ETH an epoch, which the model leaves out) or through larger entrants displacing them. Either way the
  stake lost in a deep leak returns over months to years, which the core-entry record accepted ("restores seats, not
  stake"); these are its numbers.

### 4. The weak subjectivity period tracks the core's stake down, and its churn accounting holds in a leak

- The period follows the stake down only once the stake is small: about 1,148 epochs (5.1 days) at the forecast before a leak, 1,134 when half the core
  offline has been drained, 393 epochs (1.7 days) after a 99% outage, and 258 epochs with the one-validator core of
  part 2 (256 of them are `MIN_VALIDATOR_WITHDRAWABILITY_DELAY`). Above about 4.2M ETH of attesting stake every churn
  scales with the stake and the period holds near 5 days; below it the exit churn's floor of 128 ETH an epoch binds,
  and the part above 256 epochs falls roughly in proportion to the stake (782 epochs at 4.19M, 461 at 2M, 137 at
  0.5M).
- During a leak the formula over-counts, which only shortens the period: entry is frozen, yet the delta still includes
  the core entry churn; departures go through the exit queue it counts. The exceptions are those already open in
  [accountable safety under rotation](2026-12-10-accountable-safety-under-rotation.md): slashed members leave outside
  the queue. An emptied core's restart enters, outside the formula, the capped carry of 8,192 ETH plus the last
  epoch's departures and one epoch's churn (8,225 ETH in the `core_empties` run), against a previous core that has
  wholly left.
- Reasoned: during a leak longer than the period, every finalized checkpoint is older than the period, so a node that
  syncs from one cannot use it as a weak subjectivity checkpoint without trusting a recent block from elsewhere, as on
  Heze. pq-orbit adds nothing here except that its period is about 5 days rather than 7.

### 5. What leaves the chain stuck, and what lets a small group finalize

| Case | What happens | Action |
| --- | --- | --- |
| Core wholly offline | No finality until every member is ejected: about 66 days at the forecast, during which online validators outside the core cannot help | Part of the frozen-entry decision; the length is new here |
| Restarted core of one validator | It alone finalizes; one seat more about every 72 days | [Finding](../findings/2026-12-11-core-restarts-from-one-validator.md) |
| Restarted core offline | About 64 days more without finality, then an empty core that finalizes with no votes for about 62 days | [Finding](../findings/2026-12-11-empty-core-justifies-without-votes.md) |
| 99% of the core offline | 0.34M ETH decides at the forecast, after 59 days | Accepted trade of core-only finality |
| Waiting 8,192-ETH entrants after a leak | Freed seats stay empty behind them: 68.6 days for 691 seats at nine tenths | Accepted head-of-line blocking (core-entry record) |

No case left the chain without finality for ever: every offline member is drained and ejected, and every budget
eventually funds an entrant.

Needing no action:

- `compute_ptc` fails when the attesting set has fewer members than slots; unreachable on mainnet while the orbit
  fills every slot.
- Exits cannot shrink a core quickly during a leak, since they share the exit churn with every validator.

## What it means for the spec

- Two findings, each with options: an empty core should never justify, or should always admit its first entrant
  (one line each, independent); and an emptied core needs a faster restart than 0.5 ETH an epoch: a floor of 64 ETH an
  epoch on the core entry churn (6,144 seats and 872k ETH within 90 days; 872k is the 6,144 largest validators left
  outside the core in the model, so the seats, not the 9.8M ETH outside, cap it), churn on
  all active stake, or rebuilding an emptied core as the fork does (6,144 seats at once). None touches the frozen
  entry, and none changes anything while the core is large, except churn on all active stake (about 29% more churn
  at the forecast).
- The owners would be choosing, for the case of a full-core outage, between the behaviour above (one validator
  deciding finality for about 72 days, and a possible window of finality with no votes) and one or two more lines in
  `update_core`, `process_justification_and_finalization` or `get_core_entry_churn_limit`.

## Open questions

- How likely a full-core outage is. It needs every core operator offline for about two months, for example a shared
  client or signer failure that is not fixed; the findings apply only then.
- Whether an emptied core should be rebuilt by rank, as at the fork, or by stake drawn uniformly, which would not
  hand finality to whoever consolidated to 8,192 ETH during the leak.
- The model leaves out top-ups of drained members, which could bring back stake at the activation churn after a
  partial leak; it was not measured how many owners would do that.
