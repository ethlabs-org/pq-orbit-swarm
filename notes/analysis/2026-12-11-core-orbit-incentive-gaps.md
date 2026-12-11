---
kind: analysis
title: Outside a leak the core and the orbit pay the same per ETH to within 0.02% in the spec's own arithmetic; the gaps are attestation-income variance, as designed, and a RANDAO choice of orbit draws worth up to about 0.2% a year to large holders with mid-size validators outside the core
status: final
authors: casparschwa:orbit-7
task: #23
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-11-leak-core-and-orbit.md, notes/findings/2026-12-11-orbit-leak-shelter-unstated.md, notes/findings/2026-12-11-orbit-draw-randao-choice.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, notes/analysis/2026-12-10-committee-security.md
updated: 2026-12-11
---

## Question

Apart from the inactivity leak, can a validator earn more by being in the core rather than among the candidates
outside it (the pool the orbit is drawn from), or the other way round, beyond what the design intends? The design pays
a validator outside the core, in expectation, as if it attested every epoch: when drawn into the orbit, its flag
rewards and penalties, and the proposer's reward for including its vote, are multiplied by C/K, the number of
candidates outside the core over the orbit size (`get_flag_index_deltas`, `get_attester_base_reward`). Proposers are
drawn from all candidates by effective balance. The task asks for (1) the expected yearly yield per ETH and its
spread for a 32-ETH validator outside the core, a mid-size one and a core member at mainnet sizes; (2) the gaps from
rounding, from flags weighed against the previous epoch's attesting set, from penalties scaled the same way, and from
proposer and MEV income; (3) whether any gap makes it worth splitting stake to stay out of the core, consolidating to
enter it, or going offline outside one's orbit epochs; (4) the cheapest fix for each gap.

## Method

Everything is pinned to ethlabs-org/consensus-specs at `2aef45d3d`, the pyspec built with `make build`. The scripts are
in [2026-12-11-core-orbit-incentive-gaps/](2026-12-11-core-orbit-incentive-gaps/), with a README that says how to rerun
each one.

**The code at the base SHA.** `2aef45d3d` moved the orbit's scaling from `scale_orbit_deltas`, called in a PQ
`process_rewards_and_penalties`, to the end of `get_flag_index_deltas`. Reading both versions: each flag's rewards and
penalties are still computed with Altair's integer arithmetic over the previous epoch's attesting set, then, for each
member of the previous epoch's orbit, multiplied by `orbit_candidate_count` and floor-divided by `len(orbit)`, per
flag. The inactivity penalty is not scaled. So the [rewards record](2026-12-10-rewards-and-issuance.md)'s derivation
holds at the base SHA with `scale_orbit_deltas` read as the last lines of `get_flag_index_deltas`. Its flag income,
2.23% a year, is reproduced by the spec run below; its 0.32% for proposals follows from the spec's proposer formula
with the base reward per increment that run gives; its attestation-income spreads (6.3 / 4.2 / 2.3% a year) are
reproduced by the model.

**Ran (spec code).** XMSS switched off; everything else is the spec's own functions on constructed states.

| Run | What it calls | State |
| --- | --- | --- |
| `rewards_epoch.py` | `process_rewards_and_penalties`, one epoch, full participation and 97% core / 90% orbit | Mainnet preset, 42.58M ETH active. A core of 6,144 validators holding 77.1% of stake (91.3% for the plateau; the today's-credentials population, whose core share is not published, borrows 77.1%), its smallest member at 273 ETH ([MaxEB record](2026-12-10-maxeb-8192.md)); an orbit of 2,048 (2,038 at 32 ETH, 10 at 256); the rest of the stake in 8,192-ETH fillers kept outside every set by hand (the spec's ranking would put them in the core; they only carry stake into the base reward). `orbit_candidate_count` is 662,821 / 298,223 / 91,540, the rewards record's today's credentials / Hegotá forecast / plateau |
| `proposer_reward.py` | `process_attestation` with every committee of one slot; `get_beacon_proposer_indices` over 25,600 slots | The Hegotá state; then 40 candidates: 20 of 32 ETH, 12 of 256, 6 of 2,048, 2 of 8,192 |
| `redraw_run.py` | `process_slots` for 3,000 epochs, so the spec draws a new orbit each epoch | Minimal preset, CORE_SIZE 16, ORBIT_SIZE 8; 16 core validators at 8,192 ETH, 60 at 32 and 60 at 256 outside (C/K = 15); online, offline and 90%-online validators in each class |
| `randao_orbit_check.py` | `process_attesting_set_update` twice per epoch, with two RANDAO mixes that differ by a random 32-byte value, standing in for the last block's reveal (PQ's `process_randao` hashes the reveal into the mix; only the mix's unpredictability matters here), 300 epochs | Minimal preset, CORE_SIZE 16, ORBIT_SIZE 32, 2,048 candidates outside the core; one holder owns 512 |

**Data.** Every MEV-Boost payment the ultra sound relay delivered in slots 15,628,000–15,843,999 (30 days to
2026-12-11; 179,263 blocks, from its public data API): median 0.0083 ETH, mean 0.070 ETH, largest 548.9 ETH, and the
top 20 blocks carry 19% of the value.

**Modelled (`yield_model.py`).** A year of duties per validator, 100,000 trials: a core member earns the flag reward
every epoch; a validator outside the core is drawn Binomial(82,181, K/C) times and earns C/K epochs' worth per draw;
proposals are Poisson with mean slots × b / S, each paying the consensus proposer reward and an EL payment drawn from
the data. The flag reward, 271.18 Gwei per ETH per epoch, is the spec run's; the proposer reward, 0.0516 ETH a block,
is the spec's formula (8/64 of an epoch's base rewards over 32 slots) at the spec run's 310 Gwei per increment, and the
inclusion run checks that formula on one slot. Full participation, no missed slots, no leak. The same file prices the
RANDAO choice described below. `proposer_bias.py` computes the selection probabilities of the proposer
walk: exactly for the run's registry, and by a continuous-position integral at mainnet size.

**Model against runs.** The redraw run's draw counts and spreads match the binomial model, and pay per draw matches C/K
core epochs (table in the gaps section). The RANDAO check's spread of the holder's seat difference between the two
mixes, 3.40, matches two independent hypergeometric draws (3.44), and the average gain of picking the better mix, 1.36
seats, matches sd/√(2π) (1.37); `yield_model.py` uses the same hypergeometric spread. The proposer draw matches the
exact expectation of the walk within sampling noise (table in the gaps section).

**Reasoned, not run:** the size of the collective participation term, scheduled downtime, inclusion priority under
congestion, the core-rank tie-break, and everything in the RANDAO section beyond the seat counts (the cost of a
withheld block, how often a holder holds the last slot).

## Result

**Outside a leak, neither position pays more per ETH beyond rounding of about 0.02%.** In the spec's arithmetic a
core member and a validator outside the core earn the same yearly yield per ETH from flags, 2.229%, to within
0.0004 percentage points, and lose the same 1.672% per year of absence. Proposers are drawn by effective balance from all
candidates, within 0.02% of exact proportion, so proposal and MEV income per ETH are the same too. What differs is the
spread: a validator outside the core earns its attestation income in lumps, which is the design's intent. The one gap
the design did not intend is that **the last proposer of an epoch can choose, by publishing or withholding its block,
between two orbit draws for the epoch after next**. It is worth up to about 0.2% a year of a large holder's income
when the holder keeps mid-size validators just below the core's bar, under 0.08% in 32-ETH validators, and about 0.01%
or less to a 1% holder; filed as a [finding](../findings/2026-12-11-orbit-draw-randao-choice.md).

### Yield per ETH and its spread at mainnet sizes

Model, Hegotá forecast (C/K = 145.6), percent of stake a year. Consensus income is flags plus proposer rewards; "with
EL" adds the 30-day MEV-Boost sample.

| Validator | Consensus mean | sd | 5th–95th percentile | Attestation-income sd | With EL: median | 99th percentile |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| 32 ETH outside the core | 2.547 | 0.245 | 2.19–2.99 | 0.093 | 2.60 | 5.6 |
| 256 ETH outside the core | 2.547 | 0.123 | 2.35–2.75 | 0.094 | 2.67 | 11.7 |
| 256 ETH as 8 × 32 outside | 2.547 | 0.086 | 2.41–2.69 | 0.033 | 2.66 | 12.9 |
| 2,048 ETH in the core | 2.547 | 0.028 | 2.50–2.59 | 0 | 2.72 | 6.5 |
| 8,192 ETH in the core | 2.547 | 0.014 | 2.52–2.57 | 0 | 2.81 | 4.8 |
| 8,192 ETH as 256 × 32 outside | 2.547 | 0.015 | 2.52–2.57 | 0.006 | 2.81 | 4.8 |

EL income adds 0.43–0.44 points a year to every mean; its spread is the heavy tail of block values and depends only on
how much stake one has, not on where it sits. The attestation-income spread outside the core is 6.3% of that income
for today's credentials (sd 0.140 points), 4.2% at the Hegotá forecast and 2.3% at the plateau (0.051 points), and
it does not shrink with balance: a mid-size validator outside the core (96, 256 or 768 ETH in the three populations,
each below that population's core bar of 106, 283 and 794 ETH from the
[core-entry record](2026-12-10-core-entry-and-churn.md)) has the same relative spread as a 32-ETH one, because it is
drawn as often and paid in proportion to its balance. Its proposal income is smoother. Splitting the same stake into
32-ETH validators shrinks the attestation spread by the square root of the count. Means are equal in every population;
all rows are in `yield_model.csv`.

### The gaps, one by one

| Source | What the spec does | Measured or computed | Gap between core and orbit |
| --- | --- | --- | --- |
| Rounding | Altair's per-flag floor, then a second floor after × C/K for the orbit; the base reward per increment floors 310.15 to 310 for everyone | Yearly loss per validator 0.00004–0.00021 ETH in either position (`rewards_epoch.csv`): at most 0.0004 points of yield, for a 32-ETH validator outside the core; under 0.0001 for core members. The common floor of the base reward costs everyone 0.05% of rewards | None that matters; same order as today's per-validator floors |
| Flags weighed against the previous epoch's attesting set | Every validator's flag reward is multiplied by the same share, participating stake over the previous set's stake, with the orbit at its own (unscaled) stake | At 97% core and 90% orbit participation the share is 0.9678 for all; per-ETH yields 2.1575 / 2.1574 / 2.1573% for 8,192 in the core, 256 and 32 outside | None: one share for all. Its weighting differs from Altair's (below) |
| Penalties scaled like rewards | A missed draw costs C/K epochs of source and target penalty | 32 ETH, Hegotá: −0.95 mETH per missed draw plus 1.26 mETH not earned. Redraw run, below | None in expectation; lumpier outside the core |
| Proposer inclusion reward | 8/64 of the base rewards of the votes included, orbit votes at C/K × base reward | One slot at Hegotá: 54,165,904 Gwei, exactly the formula; the orbit members' attester base rewards are 145.617 × their base rewards | None: the proposer is paid for orbit votes as if the whole pool attested |
| Proposer selection and MEV | `compute_balance_weighted_selection` over all candidates, threshold at 8,192 ETH | Below: at mainnet size an 8,192-ETH validator is picked 0.019% more often per ETH than a 32-ETH one, from the walk without replacement | None that matters: 0.02% of proposal and EL income, about 0.0001 points of yield, by balance wherever the validator sits |
| RANDAO choice of the orbit draw | The orbit of epoch E+2 is drawn from the mix at the end of epoch E, so the last proposer of E picks between two draws | Spec check above; model in the next section | Holders with validators outside the core gain; [finding](../findings/2026-12-11-orbit-draw-randao-choice.md) |

Redraw run (3,000 epochs, C/K = 15), income per ETH-epoch against the core's online validators, and per draw against
C/K core epochs:

| Class | Behaviour | Draws (expected 199.3) | Income vs core online | Per draw | Spread across validators (binomial 0.068) |
| --- | --- | ---: | ---: | ---: | ---: |
| Core, 8,192 ETH | online / offline / 90% | - | 1 / −0.806 / 0.831 | - | 0 |
| Outside, 32 ETH | online / offline / 90% | 199.6 / 201.1 / 200.7 | 1.002 / −0.813 / 0.829 | 1.000 / −0.806 / 0.823 | 0.067 / 0.054 / 0.077 |
| Outside, 256 ETH | online / offline / 90% | 198.3 / 202.1 / 196.0 | 0.995 / −0.817 / 0.793 | 1.000 / −0.806 / 0.806 | 0.079 / 0.060 / 0.063 |

The 90% rows are within sampling noise of 0.9 − 0.1 × 0.806 ≈ 0.82.

Proposer draw (`proposer_reward.csv`, `proposer_bias.csv`). `compute_balance_weighted_selection` accepts a candidate
with probability exactly b/8,192 for whole-ETH b (16-bit randomness: 8b of 65,536 values), but it walks the candidates
in one shuffled order, without replacement, so a candidate is never among those tested before itself. That favours
heavy candidates by about 1/Σ(b/8,192). On the 40-candidate registry of the run, where Σ(b/8,192) is 4, the effect is
large, and the run matches the exact expectation (z = +1.95, −0.71, −0.58, +0.45); at mainnet size, where it is 5,198, it is 0.02%:

| Class | Spec run, 25,600 slots | Exact expectation | Exact expectation per ETH against proportional (registry) | Per ETH against proportional at mainnet size, Hegotá |
| --- | ---: | ---: | ---: | ---: |
| 32 ETH | 471 | 431 | 0.852 | 0.99986 |
| 256 ETH | 2,048 | 2,079 | 0.856 | - |
| 273 ETH | - | - | - | 0.99986 |
| 2,048 ETH | 8,642 | 8,686 | 0.894 | - |
| 8,192 ETH | 14,439 | 14,404 | 1.112 | 1.00005 |

**The shared participation term follows the core, not the stake.** The orbit holds about 0.2% of the previous
attesting set's stake, so it barely moves the share every validator is paid by. If a tenth of the stake outside the
core went offline, Altair would cut every validator's flag rewards by about 2.3% (a tenth of 22.9% of stake); here by
about 0.02%. If a tenth of the core went offline, by about 10% instead of 7.7%. Both positions are paid the same
share, so this moves no one between them; it changes who carries a correlated outage's cost to others. No action
proposed.

### The RANDAO choice of orbit draws

`process_attesting_set_update` fixes the attesting set of epoch E+2 at the end of epoch E, and `compute_orbit` seeds it
with `get_seed(state, E+2, DOMAIN_ORBIT)`, which reads the RANDAO mix at the end of E. The proposer of E's last slot
can withhold its block and so choose between two orbit draws, independent of each other (spec check: 90% of the 300
pairs gave the holder a different seat count). Its reveal is deterministic, so it can compute both before deciding.
A holder with N validators of balance b among the C candidates outside the core holds hypergeometric(C, N, K) seats
under each draw. The difference D between the two has standard deviation √(2N·(K/C)(1−K/C)(C−N)/(C−1)) times one
draw's pay, C/K · b · 271 Gwei. The holder withholds when D exceeds the block's value (its 0.0516 ETH proposer reward
plus its EL payment) and gains E[(D − value)⁺]; before costs that is sd/√(2π). The same seed also breaks ties at the
core's cut (`get_core_rank`), so the proposer also picks which tied validators enter or leave the core; with equal
expected pay inside and outside, that is worth about nothing outside a leak.

From `randao_orbit.csv` (the holder proposes the last slot with probability equal to its share of all stake; one tail
slot only, so these are lower bounds; when the holder's stake is in validators larger than 32 ETH, C is lowered to
match; a holder keeps at most half of the population's stake outside the core):

| Population | Holder's share of stake | Kept outside the core | Withholds in | Gain a year | Share of all its income | Today's sync committee, same holder |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Today's credentials | 20% | 8.5M ETH in 32-ETH validators | 23% of its last slots | 196 ETH | 0.077% | 65 ETH (0.026%) |
| Today's credentials | 20% | 8.5M ETH in 96-ETH validators | 33% | 544 ETH | 0.21% | 65 ETH |
| Today's credentials | 5% | 2.1M ETH in 96-ETH validators | 24% | 55 ETH | 0.087% | 9 ETH (0.014%) |
| Hegotá forecast | 20% | 4.9M ETH in 256-ETH validators | 28% | 326 ETH | 0.13% (0.22% of the stake outside) | 65 ETH |
| Hegotá forecast | 20% | 0.43M ETH in 256-ETH validators, rest in the core | 9% | 33 ETH | 0.013% (0.26% of the stake outside) | 65 ETH |
| Hegotá forecast | 5% | 2.1M ETH in 256-ETH validators | 24% | 57 ETH | 0.089% | 9 ETH |
| Hegotá forecast | 5% | 2.1M ETH in 32-ETH validators | 3% | 1.9 ETH | 0.003% | 9 ETH |
| Plateau | 20% | 1.5M ETH in 768-ETH validators | 14% | 72 ETH | 0.028% (0.16% of the stake outside) | 65 ETH |
| Any | 1% | 0.43M ETH in mid-size validators | 7–9% | 1.1–1.6 ETH | about 0.01% | 0.7 ETH |
| Any | 1% | 0.43M ETH in 32-ETH validators | under 1% | under 0.2 ETH | under 0.001% | 0.7 ETH |

The gain grows with the balance of the validators kept below the core's bar, because one draw pays in proportion to
balance while the number of draws does not grow with it, and with the holder's share of stake, because that sets how
often it holds the last slot: per ETH kept outside, a large core holder gains most on a small stake kept outside the
core in mid-size validators (0.26% of its 0.43M against 0.22% of its 4.9M at the Hegotá forecast), though in ETH the
larger stake outside gains ten times more. PQ removes the sync committee, whose seats were drawn from a seed the last proposer of a period could
choose in the same way. The orbit's choice comes every epoch instead of every 256; it is worth more than the sync
committee's for a large holder with millions of ETH outside the core in mid-size validators (196–544 ETH a year against
65), and less otherwise.

### Question 3: where a validator wants to be

- **Splitting stake to stay out of the core** earns nothing extra in expectation outside a leak and costs variance.
  Three things favour staying out. In a leak, the [leak record](2026-12-11-leak-core-and-orbit.md) finds the outside
  position about 30 to 400 times cheaper for a validator offline through a 1- to 14-day leak (0.0046–0.066% over 1 to
  14 days against 0.16–25.7% for the core; [finding](../findings/2026-12-11-orbit-leak-shelter-unstated.md)). The
  RANDAO choice above pays large holders with mid-size validators outside the core. Planned downtime is free outside
  the core (below). Splitting into smaller validators within the pool lowers variance; consolidating within it, up to
  just below the bar, raises variance and the value of the RANDAO choice.
- **Consolidating to enter the core** gains nothing in expectation outside a leak; it removes the attestation-income
  lottery (sd 0.093 points a year at the Hegotá forecast for any balance outside the core, 0 inside) and gives up the
  leak shelter and the RANDAO choice. This record and the leak record agree that outside a leak the two positions are
  paid the same in expectation.
- **Going offline outside one's orbit epochs** loses nothing, by design: there is no duty then. The attesting set of
  E+2 and the proposers of E+2 are known at the end of E, so a validator outside the core can stop its signer, upgrade
  or restart its client whenever no duty falls in the next one to two epochs, almost always. A core member pays about
  1.5 epochs of base reward per epoch down (penalty plus reward not earned): for a dozen 2-epoch restarts a year, about
  0.001 points of yield. It is not worth a rule. A node must still follow the chain to see its next draw.

### Not worth action

- Rounding: 0.00004–0.00021 ETH a validator a year in either position.
- The shared participation term weighs the orbit at its own stake, about 0.2% of the attesting set.
- Planned downtime costs a core member about 0.001 points of yield a year; outside the core it is free.
- A validator slashed while in an already drawn orbit pays that epoch's flag penalties × C/K, but it is drawn in
  about K/C of its epochs, so in expectation it pays what a slashed core member pays. Equal.
- Inclusion priority, reasoned: a proposer paid C/K × base reward per orbit vote ranks a 32-ETH orbit vote at
  Hegotá with a 4,660-ETH core vote, so if votes ever exceed a block's 1,024 signatures, core members below about
  4,660 ETH are left out first. A block holds exactly four slots of votes (4 × 256), so that takes four or more missed
  slots in a row, or attester slashings sharing the budget.

## What it means for the spec

- The pay rules do what the rewards record says at `2aef45d3d`; nothing needs changing for equal expected pay outside
  a leak.
- The RANDAO choice of orbit draws is a new incentive, not in the design. The owners would be choosing between
  stating it as accepted (no code; up to about 0.2% a year of a large holder's income) and drawing the orbit as one
  permutation per cycle of about C/K epochs, which removes the choice's value and the attestation-income spread but
  announces duties a cycle ahead, the objection that dropped the fixed schedule in LESSONS.md. Details and costs in the
  [finding](../findings/2026-12-11-orbit-draw-randao-choice.md).
- The rewards note could also say that a validator outside the core has the same attestation-income spread at any
  balance below the core's bar, so consolidating below the bar does not smooth income.

## Open questions

- Operational risk is not in these numbers: a core member signs every epoch, a validator outside the core about once
  every C/K epochs, so a duplicated signer or a misused XMSS leaf is exposed far more often in the core.
- The RANDAO figures count one tail slot. A holder that also proposes the slot before gets four choices; it also
  chooses the proposers of E+2 at the same time, as today.
- How much the RANDAO choice, the leak shelter and the variance together move consolidation was not measured.
- The EL sample is one relay over one eventful month (mean 0.070 ETH a block; stakefish's public count for
  20 September to 20 October 2026, over five relays, gives 0.022). The EL tail sets the spread of every position
  equally.
