---
kind: analysis
title: The leak still restores two thirds of the core as in Heze, but outside the core an offline validator pays only flag penalties, about 30 to 400 times less than in the core over 1 to 14 days, so multi-day outages are cheaper below the core's cut
status: final
authors: casparschwa:orbit-3
task: #22
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: ethlabs-org/consensus-specs@2bd5af7172e96eff235714486e67532d2408b818, ethlabs-org/consensus-specs@fe973d4be3a8ca4e1ba3f51cf855e028fd165eca, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-10-spec-rationale-beacon-chain.md, ethlabs-org/consensus-specs@968fe4d994b3c914702c9f47aaa6f0a014361ded
updated: 2026-12-11
---

## Question

Does the inactivity leak treat core and orbit validators so differently that it changes where validators want to be,
or what the leak achieves? Four parts: (1) the stake an offline validator loses per day of non-finality in the core,
in the orbit pool and outside the attesting set, at mainnet sizes; (2) whether that makes staying out of the core the
better choice for a validator with poor uptime or in a correlated outage; (3) whether, and how fast, the leak restores
two thirds of the core's stake when core entry is frozen; (4) options that close any gap, with their cost.

## Method

**Read** at `2aef45d3d`:
[beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md)
(`get_eligible_validator_indices`, `get_flag_index_deltas`, `process_justification_and_finalization`,
`update_core`, `get_core_entry_budget`, `is_core_entry_frozen`, `process_epoch`), and the inherited
`process_inactivity_updates` (Altair), `get_inactivity_penalty_deltas` (Bellatrix), `is_in_inactivity_leak`
(phase0) and `process_effective_balance_updates` (Electra). No later fork modifies the inherited four.

**Ran** (scripts in [2026-12-11-leak-core-and-orbit/](2026-12-11-leak-core-and-orbit/)):

- `spec_runs.py` builds a state with the pyspec at `2aef45d3d` (`make build`, uv 0.13.14) and drives it through a leak
  with the spec's own epoch processing, minimal preset, `CORE_SIZE` 48 and `ORBIT_SIZE` 8 overridden as the PQ tests do.
  256 validators: a core of 48 at 1,024 ETH, 208 candidates outside it (scale 208 // 8 = 26), one of them with
  compounding credentials. Offline from genesis: 17 core validators (35.4% of core stake) and 40 outside the core;
  everyone else sets all three flags in every epoch it is in the attesting set (flags written to
  `current_epoch_participation`, no blocks). At epoch 50 the compounding validator's balance is set to 2,048 ETH, so
  it outranks every core member while the leak runs. At every epoch boundary, for every validator, it compares the
  spec's balance, inactivity score and effective balance with `model.py`'s epoch step fed the same inputs. 1,757
  epochs, about 4 minutes on one core; per-epoch summary in `spec_run_minimal.csv`. A run of 80 epochs on the mainnet
  preset with the same overrides (`--preset mainnet --epochs 80`, about 5 minutes; `spec_run_mainnet.csv`) repeats the
  comparison through 74 leak epochs.
- `model.py` restates the spec's effect on one validator in integer Gwei, effective-balance hysteresis included.
  With `--perturb-count`, the model is fed one candidate more than the spec's `orbit_candidate_count`; the comparison
  then fails 84 times in 30 epochs, so it does catch a wrong orbit scale.
- `mainnet.py` uses the model at 42.58M ETH active (base reward 310 Gwei per ETH per epoch, as in the rewards record),
  an orbit of 2,048 and four counts C of candidates outside the core: 91,540 (plateau, C/K = 44.7), 298,223 (Hegotá
  forecast, 145.6), 662,821 ("today, merged", 323.6) from the rewards and core-entry records, and 993,856 (about 1M
  validators, as in the task, 485.3). Draw counts outside the core are binomial and handled exactly; only the uptime
  table (part 2) is Monte Carlo, 2,000 trials per cell, seed fixed. Output in `mainnet_output.txt`, about 20 seconds.

To rerun: in a consensus-specs clone at `2aef45d3d` after `make build`,
`.venv/bin/python <folder>/spec_runs.py`; anywhere, `python3 <folder>/mainnet.py`.

**Reasoned**, not run: the incentive reading in part 2 (who can choose a position, and what it costs them), the
assumptions of the bound on core entry during a leak in part 3 (its number is computed), and the costs of the options in part 4 beyond their simulated losses.

## Result

### The issue's reading holds, with two additions

| Claim in the task | At `2aef45d3d` |
| --- | --- |
| Only the previous epoch's attesting set is eligible for score updates and penalties | Holds, plus slashed validators not yet withdrawable, as before PQ (`get_eligible_validator_indices`) |
| A core validator leaks every epoch it is offline | Holds while it is in the core |
| Outside the core, a validator leaks only in epochs it is drawn, its score growing only then | Holds; its score also does not decay between draws: it is frozen, not reset |
| The inactivity penalty is not scaled by the orbit factor | Holds: `get_flag_index_deltas` scales only the three flag deltas, at its end; the inherited `get_inactivity_penalty_deltas` is unchanged |
| Justification counts the core only | Holds (`process_justification_and_finalization`) |
| Core entry is frozen during a leak | Holds for a non-empty staying core (`is_core_entry_frozen`); the budget banks departures up to `MAX_EFFECTIVE_BALANCE_PQ` |

On the run every claim showed: the 2,048-ETH validator outranked the whole core from epoch 51 and stayed out for the
rest of the leak, about 1,625 epochs, while the frozen budget gained no churn. It entered at epoch 1,680, in the third
set fixed after the leak ended, once three epochs of core entry churn covered its 2,048 ETH, and displaced an offline
member then at 933 ETH. The core held 48 members throughout. Across 449,536 validator-epochs the model matched the
spec exactly, and across 20,224 on the mainnet preset.

The spec no longer says how much less the orbit leaks. The PQ `process_rewards_and_penalties` note said it from
[#5982](https://github.com/ethereum/consensus-specs/pull/5982)'s first commit (51253d7c7) until
[fe973d4be](https://github.com/ethlabs-org/consensus-specs/commit/fe973d4be3a8ca4e1ba3f51cf855e028fd165eca) shortened
it to "Inactivity penalties are not scaled"; `2aef45d3d` moved that sentence into `get_flag_index_deltas`.

### 1. Per day of non-finality, an offline core validator loses 0.16% on the first day and 3.1% on the fourteenth; outside the core, 0.0046% a day

The leak charges an offline core validator EB · score / 2^26 each epoch with its score rising by 4, so the charge grows
with time and the loss is about t²/2^25 at first, then slows as the effective balance falls. An offline validator
outside the core pays, in expectation, the same flag penalties as in the core (scaled by C/K when drawn, 42/64 of
the base reward a draw at this record's pin, 41/64 since 2bd5af717), and an inactivity charge only on its n draws, n(n+1)/2^25 of its stake. A validator that is
not drawn in an epoch pays and earns nothing that epoch, and its score stays where it was.

Offline from the leak's first epoch, share of stake lost (8,192 ETH in the core, 32 ETH outside; the share hardly
depends on size: 7.112% for a 32-ETH core validator at 7 days):

| Days of leak | Core, lost by then | Core, lost that day | Outside, expected (Hegotá) | Outside, 99th percentile (Hegotá / 1M) | Core / outside, expected (Hegotá) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.156% | 0.156% | 0.0046% | 0.015% / 0.030% | 34 |
| 2 | 0.612% | 0.456% | 0.0092% | 0.024% / 0.040% | 67 |
| 7 | 7.160% | 1.844% | 0.0325% | 0.057% / 0.079% | 221 |
| 14 | 25.655% | 3.095% | 0.0656% | 0.101% / 0.129% | 391 |
| 21 | 48.648% | 3.280% | | | |

Outside the core, flag penalties are nearly all of it: they are 0.0046% a day in every population, and the
inactivity part over 14 days is 0.015% at the plateau, 0.0015% at the Hegotá forecast and 0.00016% at 1M. The
ratio core/outside is therefore 33 to 399 over 1 to 14 days across the four populations (33–34 at 1 day, 324 at the
plateau to 399 at 1M at 14 days), not
(C/K)², which would be 2,000 to 235,000. Inside the core, flag penalties are the same 0.0046% a day, 0.064% of stake
after 14 days against the leak's 25.6%. Core losses in this record include flag penalties unless said otherwise.

### 2. Staying out of the core is the cheaper position for multi-day outages, and changes nothing for sporadic downtime

Outside a leak both positions are paid and penalized the same in expectation (rewards record). In a leak, an offline
validator outside the core pays only what it pays offline on any day, while a core validator pays the leak. For an
outage that lasts the whole leak:

| Outage and leak | Core | Outside the core (Hegotá / 1M) |
| --- | ---: | ---: |
| 1 day | 0.156% | 0.0046% / 0.0046% |
| 2 days | 0.612% | 0.0092% / 0.0092% |
| 4 days | 2.406% | 0.0185% / 0.0183% |
| 7 days | 7.160% | 0.0325% / 0.0321% |

As a yearly expectation, against 2.55%/yr of consensus income, the core's extra charge for one such leak every Y years:

| Leak | Once a year | Once in 5 years | Once in 10 years |
| ---: | ---: | ---: | ---: |
| 1 day | 0.151%/yr (5.9% of income) | 0.030%/yr (1.2%) | 0.015%/yr (0.6%) |
| 2 days | 0.603%/yr (23.6%) | 0.121%/yr (4.7%) | 0.060%/yr (2.4%) |
| 4 days | 2.387%/yr (93.6%) | 0.477%/yr (18.7%) | 0.239%/yr (9.4%) |
| 7 days | 7.128%/yr (279.5%) | 1.426%/yr (55.9%) | 0.713%/yr (28.0%) |

Poor uptime that is not one long outage barely matters. With each epoch offline independently with probability q
during a leak caused by others, a core validator's score rises 4 per miss and falls 1 per hit, so below q = 0.2 it
stays near zero: over 7 days the core's inactivity charge is 0.0014% at q = 0.1, 0.021% at 0.2, 0.28% at 0.3 and 1.39%
at 0.5; outside the core, under 0.001% in each case (Monte Carlo). Flag penalties add q · 0.032% over 7 days in either
position.

So, reasoned from these numbers: a risk-neutral operator who expects a correlated, multi-day outage at some point, a
client bug or an infrastructure failure, pays less outside the core. The protection is larger than the table shows,
because core-only finality means an outage outside the core cannot start a leak at all, while the same stake in the
core can, if it is a third of the core. What it costs to stay out is income variance (monthly spread 8 to 22%, rewards
record) and keeping every validator below the core's cut: 106 ETH today merged, 283 ETH at the Hegotá forecast,
794 ETH at the plateau (core-entry record). A validator already in the core cannot leave quickly: it leaves only by
being outranked within the entry budget, or by exiting, and during a leak nothing enters. The choice is therefore made
ahead of time, at consolidation: holders weighing a merge above the cut gain lower variance and accept the leak.

What the protocol loses is economic, not liveness. Validators that expect outages leaving the core makes the core
more reliable. But the core is the 6,144 largest validators, so less consolidation means a smaller core stake, the
stake that finality and the weak subjectivity period rest on: 21.6M ETH in the "today, merged" population against
39.2M at the plateau (core-entry record). How strongly the saving moves consolidation (0.015–0.7%/yr for one leak in ten years) was not
measured.

### 3. The leak still restores two thirds of the core, at Heze's speed for the same offline share of the core

The leak drains offline core stake; it needs no entry. With entry frozen, the online core stake is constant and the
offline side shrinks as on any Altair-style chain. Epochs of leak until 3 · online ≥ 2 · total, every core validator
the same size, offline from the leak's start (exact, with effective-balance steps and flag penalties):

| Offline share of core stake | 8,192 ETH | 2,048 ETH | Days | Linear rule t = √(f · 2^25) |
| ---: | ---: | ---: | ---: | ---: |
| 0.34 | 996 | 998 | 4.4 | 993 |
| 0.40 | 3,103 | 3,101 | 13.8 | 2,896 |
| 0.50 | 4,818 | 4,817 | 21.4 | 4,096 |
| 0.60 | 6,068 | 6,068 | 27.0 | 4,730 |
| 0.75 | 7,750 | 7,748 | 34.4 | 5,288 |
| 0.90 | 9,842 | 9,848 | 43.7 | 5,629 |

The linear rule, the one behind the records' 29.6% two-week loss, ignores that the penalty falls with the effective
balance; it is close below 0.4 and 15–43% short from 0.5 up. The continuous form t = √(−2^25 · ln((1 − x)/(2x)))
is within 6 epochs of the exact count.

Checked against the spec: on the minimal run (x = 17/48, base reward 8,566 Gwei per ETH), the model predicts 1,668
leak epochs; the spec justified at the end of epoch 1,675 after leaking from the end of epoch 6, 1,670 leak epochs,
the two extra being justification's lag (it reads the previous epoch's target votes, weighed with effective balances
from the boundary before). Finality held for the 80 epochs run after it, with the 2,048-ETH entrant in the core.

Freezing entry costs little speed. A bound with reasoned assumptions, computed in `mainnet.py`: if entry were allowed
and every entrant displaced offline stake one for one at core entry churn (T / 131,072 an epoch, T the attesting
set's stake, taken here as the core's, about 0.3% less), half the core offline would recover in 4,334 epochs
(19.3 days) instead of 4,818 (21.4), the same in every population.

Two differences from Heze, neither a gap in what the leak achieves:

- The share that matters is of the core, not of all stake. An outage of 20% of all stake, all of it in a core that
  holds half the stake, leaks under pq-orbit and does not under Heze. This is core-only finality's accepted trade.
- After the leak, offline core validators keep their seats unless an entrant outranks them. After a leak with half
  the core offline, they still hold about half their stake. Members well above the cut keep their seats; those near it
  (a 106-ETH member keeps about 53 ETH against today's 106-ETH bar) fall below it and are displaced at core entry
  churn. On Heze the
  active set has no cap and activations slowly dilute them. Finality sits near two thirds until they return, exit, or
  more leaking drains them. Ejection at 16 ETH comes late: 35 days for a core validator at 106 ETH, 56 days at
  1,892 ETH (the bar with today's credentials at the 2,048 cap), both after the 21 days that half the core offline needs.

### 4. Each option that equalizes the leak overcharges intermittent downtime

| Option | Always offline, 7 days, outside / core: mean (1st–99th percentile) | Intermittent downtime, 7 days, outside / core | One missed draw in a leak | Cost |
| --- | --- | --- | --- | --- |
| **A. Keep the inherited leak, and state the shelter in the spec** | 5×10⁻⁴ (plateau) to 7×10⁻⁶ (1M) | at most a few hundredths at every q | 0.000006% | One note sentence |
| **B. Scale the orbit's leak** ([968fe4d99](https://github.com/ethlabs-org/consensus-specs/commit/968fe4d994b3c914702c9f47aaa6f0a014361ded): score changes and penalty × C/K, a miss charged on its score less the extra raise) | 1.00 (0.37–1.97) plateau; 1.00 (0.10–2.92) Hegotá; 1.00 (0.00–5.32) 1M. At 1 day the 99th percentile is 4.3× (plateau) to 28× (1M) | 13× (plateau) and 26× (Hegotá) at q = 0.1; 5–8× at 0.2; 1.0–1.1× at 0.5 | C/K times a core miss, 0.0003–0.003% | About +12/−4 spec lines; no state |
| **C. Sticky miss**: outside the set, keep scoring and charging every epoch with the status seen at the last draw | 0.95 (0.76–1.00) plateau; 0.83 (0.33–1.00) Hegotá; 0.57 (0.00–0.99) 1M; it starts at the first draw | 44× (plateau) and 108× (Hegotá) at q = 0.1; 9–17× at 0.2 | Charged as offline until the next draw: 0.012% (plateau), 0.13% (Hegotá), 0.62% (today merged), 1.4% (1M) of stake | A per-validator bit of the last draw's status (about 125 KB at 1M), and inactivity updates and penalties over every candidate each epoch, as Heze does over every active validator; about +20 lines (estimate) |

Ratios for B and C compare like with like (no effective-balance decrease on either side). The intermittent column is
the part-2 Monte Carlo, inactivity only, set against the core's loss at the same q.

The reason is the same for both: one draw is evidence for C/K epochs, and the leak is quadratic in consecutive missed
epochs, so charging a sampled miss as C/K misses in a row overcharges whoever is offline only some of the time. B
matches the core only for a validator that is offline throughout, and then with a wide tail; C nearly matches it
there, with a tight tail, but charges a single missed draw in a leak about as much as a core validator pays for a
whole day offline (Hegotá) or three days (1M). Neither changes what the leak achieves, which depends on the core alone.

## What it means for the spec

- No rule is wrong for what the leak is for: it drains the core, and the core alone decides finality.
- Decided (owner ruling, @fradamt, 2026-12-11): validators outside the core stay sheltered from the leak, and the
  spec gets no note; these records document it. The finding
  [orbit-leak-shelter-unstated](../findings/2026-12-11-orbit-leak-shelter-unstated.md) is an accepted risk and quotes
  the ruling. Options B and C (equal expected leak for the always-offline, paid for with a 2–28× tail or a 13–108×
  overcharge of intermittent downtime, and C with new state) are not taken; the cost kept is the consolidation
  incentive in part 2.
- No better design exists in this frame. The chain observes a validator outside the core only when it is drawn, about
  once every C/K epochs, so a rule that charges it the core's expected leak must count one missed draw as about C/K
  epochs offline: the heavy single-miss charge that B and C pay for. Capping that charge only splits the difference
  between the shelter and the overcharge.
- Earlier records, to correct when next touched (no spec action):
  - [rewards-and-issuance](2026-12-10-rewards-and-issuance.md) and
    [core-only-finality](2026-12-10-core-only-finality.md) give the gap as (K/C)². That is the inactivity part over a
    long leak; including the flag penalties both positions pay, the core loses 33× (1 day) to 324–399× (14 days) more.
    The inactivity part is also larger than (K/C)² for leaks shorter than about 2C/K epochs, where n(n+1) is
    dominated by n.
  - Both give a core validator's two-week loss as 29.6%; with the effective balance falling, the inactivity part is
    25.6% (25.7% with flag penalties).
  - The rewards record says that under the scaled leak "an offline validator outside the core loses what a core
    validator loses, in expectation". That holds; in addition, for a validator offline only part of the time
    (q = 0.1 to 0.2) it charges 5 to 26 times the core.
  - The rewards record says "the spec's rewards note states the (K/C)^2 effect"; at `2aef45d3d` it does not (removed in fe973d4be).
  - [spec-rationale-beacon-chain](2026-12-10-spec-rationale-beacon-chain.md) writes the factor as
    "(orbit size)² / (candidate count)"; it is (orbit size / candidate count)², and with flag penalties the ratio
    above.

## Open questions

- How much a 0.015–0.7%/yr expected saving (one leak of 1 to 7 days in ten years), against higher income variance, moves consolidation decisions; and whether
  large operators would split or hold back validators below the cut for it.
- The minimal run used one offline share; restoration at other shares rests on the model, which matched it.
