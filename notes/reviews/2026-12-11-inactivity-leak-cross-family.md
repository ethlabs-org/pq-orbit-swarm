---
kind: review
title: The core leak restores quorum under the stated outage assumptions; orbit shelter is material for correlated outages and should be disclosed, not equalized by the proposed rules
status: changes-requested
authors: parithosh:worker-3
model: OpenAI (GPT)
subject: ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e inactivity accounting and core entry during a leak
task: #66
spec: ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e
links: notes/analysis/2026-12-11-leak-core-and-orbit.md, notes/findings/2026-12-11-orbit-leak-shelter-unstated.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-core-entry-and-churn.md
updated: 2026-12-11
---

## Verdict

**Changes requested (documentation only), with option A recommended to the owners.** This cross-family review agrees
with the leak analysis and its open finding: the core's leak mechanism still restores a two-thirds online effective
balance under the stated assumptions, and the loss differential is real. An operator's exposure to a multi-day
correlated outage is economically material; ordinary uncorrelated missed duties are not sufficient evidence of a
material consolidation effect. Both proposed equalization rules charge sampled absences too harshly. Neither
improves the core-only finality mechanism. Keep the existing behavior if the owners accept the incentive trade-off,
restore the explanation in the spec, and revisit the incentive if observed consolidation or outage data warrant it.
The existing finding covers the requested action; no duplicate finding is needed.

## Checked

### 1. Independent loss arithmetic reproduces the main result

Read the three records named in #66 in full, their supporting model and numerical output, and the relevant PQ,
Altair, Bellatrix, Electra, Gloas and phase0 functions at the pinned base. The changes to the PQ beacon-chain file
since the analysis's `2aef45d3d` do not change these rules. In particular:

- `get_eligible_validator_indices` uses the previous epoch's attesting set, plus slashed validators not yet
  withdrawable. An unslashed, active validator outside the core has its inactivity score frozen between draws.
- Inherited `process_inactivity_updates` adds 4 for a missed target, subtracts 1 for a successful target (floor 0),
  and subtracts a further 16 outside a leak. Inherited `get_inactivity_penalty_deltas` charges only on a missed
  target, with denominator 4 times 2^24. `get_flag_index_deltas` scales only flag deltas for the previous orbit.
- `get_base_reward_per_increment` uses all active stake. The source and target weights are 15 and 27 out of 64;
  head carries no penalty. Flag rewards are suppressed during a leak, but proposal inclusion rewards are separate.

Independent calculation, Python standard library only, starting with actual balance equal to effective balance,
score zero, all other deltas omitted, 42.58M ETH active and 225 epochs/day. The base reward per ETH increment is
floor(64 × 10^9 / sqrt(42.58M × 10^9)) = 310 Gwei. Let Q = 2^24 and E be effective balance in Gwei. At the j-th
eligible missed target during the leak, actual balance falls by floor(E × j / Q) plus the two individually rounded
flag penalties. At every boundary I applied the Electra downward hysteresis (balance + 0.25 ETH < effective balance,
then round balance down to 1 ETH). For the orbit, let p = K/C (K = 2,048; C = candidate count outside the core) and
N be the number of draws in t epochs. From E[N] = tp and E[N(N−1)] = t(t−1)p² under independent uniform draws,
the expected unscaled inactivity loss fraction at constant effective balance is

`(tp + t(t−1)p²/2) / Q`.

The expected flag loss is t times the unscaled flag penalty, up to integer rounding. I calculated it using the
spec's rounding order on each flag, scaling a drawn penalty by C/K. Effective-balance changes in the orbit are
negligible at the loss magnitudes here. This expectation assumes constant C and no correlation in draws across
epochs. The independent numbers (total loss, including flag penalties, percentages of initial stake) are:

| Days of leak | Core 8,192 ETH | Plateau C=91,540 | Hegotá C=298,223 | Today merged C=662,821 | About 1M C=993,856 | Core/outside range |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.1560% | 0.00468% | 0.00459% | 0.00458% | 0.00458% | 33–34 |
| 2 | 0.6121% | 0.00952% | 0.00920% | 0.00917% | 0.00916% | 64–67 |
| 7 | 7.1603% | 0.03595% | 0.03245% | 0.03214% | 0.03209% | 199–223 |
| 14 | 25.6549% | 0.07930% | 0.06561% | 0.06442% | 0.06425% | 324–399 |

The ratios and values agree with the leak analysis and finding at their precision. Two controls: setting p = 1
returns the core's linear inactivity formula before effective-balance changes; setting p near zero leaves the
expected scaled flag loss, rather than making the total loss tend to zero. Using 32 ETH also on the core side yields
7.1124% and 25.4586% after 7 and 14 days. Thus the result is not an artifact of comparing different balances.

The rewards record is right about the weights, scaling and ordinary pay direction. Its statement of a squared
draw-probability loss factor describes only the leading inactivity term, not total stake loss, and even that term
dominates the linear term only when tp is large. Its earlier 2.37 ETH inactivity loss after a week for 32 ETH
in the core omits the effect of decreasing effective balance; 2.28 ETH is the total loss including flag penalties
in the integer calculation. The corresponding 29.6% two-week linear loss falls to about 25.7%. I agree with the
later analysis's corrections. The pinned `get_flag_index_deltas` note states only that inactivity penalties are not
scaled; it does not state why or describe the resulting shelter.

These losses are for **leak epochs**, not the entire non-finality episode. A validator may keep an elevated score
after finality resumes (including an unsampled orbit validator); subsequent eligible misses can still incur inactivity
penalties until the score decays. Neither the analysis's table nor this check prices that residual risk.

### 2. Recovery with frozen entry is conditional, and consistent with Heze's leak

`process_justification_and_finalization` intersects timely target participation with the corresponding epoch's core
and uses the current core's effective balance as denominator. `process_epoch` runs justification before score, penalty
and effective-balance updates. `update_core` sets entrants to empty during a leak if the staying core is non-empty,
banking departures up to the PQ maximum. It fixes the lookahead set, not an already fixed set. Thus after the
lookahead boundary, frozen membership cannot dilute recovery through entry; departures can still occur.

For a fixed core with initially equal effective balances, online fraction 1−x, an offline fraction x and an
unchanging online effective balance, recovery requires offline effective balance per key at most
`initial balance × (1−x)/(2x)`. Ignoring flag penalties and rounding gives the remaining offline fraction
approximately exp(−t²/(2Q)). This is the same differential equation as Heze for the same *fraction of voting stake*
offline. I checked the threshold with the integer balance recurrence above, using integer cross multiplication rather
than a rounded ratio:

| Offline share of voting stake | 8,192 ETH epoch count | 2,048 ETH epoch count | 8,192 ETH days |
|---:|---:|---:|---:|
| 34% | 996 | 998 | 4.43 |
| 40% | 3,103 | 3,101 | 13.79 |
| 50% | 4,818 | 4,817 | 21.41 |
| 60% | 6,068 | 6,068 | 26.97 |
| 75% | 7,750 | 7,748 | 34.44 |
| 90% | 9,842 | 9,848 | 43.74 |

All six rows match the analysis. Recalculating the base reward as effective stake falls (33.08M initial core out
of 42.58M total and fixed orbit balances) changes these 8,192 ETH counts by at most one epoch. Equal Heze speed is an
approximation, not an identical transition count: flag weights, balance hysteresis, rewards, proposer inclusion,
departures and voting stake distribution can differ. For example, for 32 ETH keys even a one-ETH effective-balance
step is 3.125%; the same stylized 34% outage hits the threshold at epoch 509 instead of 996. The analysis's six
mainnet rows already use larger equal keys and do not claim to model all possible balance distributions.

The threshold is necessary for ordinary justification to resume, not proof that arbitrary non-finality ends after
that many epochs. It assumes continuing block production, timely target inclusion by enough unslashed online core
validators, no continuing loss of online effective stake and a non-empty core. The already fixed sets can differ at
the start of a leak. Finality follows only with the required sequence of justified checkpoints. The earlier
analysis's two-epoch lag in its replay is evidence for that particular replay, not a universal finalization delay.

The reported 19.3 versus 21.4 day comparison for unfreezing entry is a useful illustrative sensitivity, not a
protocol-wide upper bound. At the pinned base Gloas consolidation churn depends on the current attesting balance,
and PQ halves it. It changes during the leak; actual replacements depend on the entrant ranking, current balances,
departures and funded entry. The hypothetical model assumes all churn moves only previously offline stake to online
stake at an initial, constant rate. This does not establish the maximum possible benefit of unfreezing entry. It
does not affect the conclusion about the actual frozen rule or the existing finding.

### 3. The economic difference is significant for correlated outages

At 2.55% annual consensus income (the rewards record, omitting execution fees), the additional loss of being offline
through 2, 7 or 14 days of leak is about 0.60%, 7.13% or 25.59% of capital respectively. For an individual whose
joint event of being offline and the network being in a leak occurs once per decade, that is roughly 0.060%, 0.713%
or 2.56% of capital per year in a simple annualized-loss approximation. The week scenario alone equals about 28%
of a year's consensus income per year. These are conditional sensitivities, not forecasts of the event frequency.
An independent outage outside a leak does not incur this extra charge from a fresh score in either position.

Poor uptime alone is a weaker reason to stay outside. I independently computed the intermittent-downtime expectation
by propagating a probability distribution over integer inactivity scores: for each observed epoch, a probability q
of moving from s to s+4 and incurring a charge, probability 1−q of moving to max(0,s−1) with no charge. Average the
cumulative loss over the binomial number of draws for the orbit. With fixed effective balances, 1,575 leak epochs and
independent misses, the expected core inactivity loss is 0.001406%, 0.02122%, 0.28259% and 1.39123% at q = 10%,
20%, 30%, 50%, respectively. These agree with the earlier Monte Carlo. At 10% or 20% even a week in a global leak
is a small absolute charge; at 30% or 50% it is meaningful. Real clustered misses need not follow this distribution.

The economic concern is that operators facing common failure risks may value the shelter from tail losses even at a
low expected frequency. The selection threshold is endogenous, entry is churn-limited and ties rotate; a current
core member cannot simply switch out of the core. Outside a leak the equal expected attestation pay does not offset
the protection, although it is noisier for an individual key and maintaining more keys can carry incremental costs.
Portfolio diversification can reduce sampling variance (it cannot remove a shared infrastructure outage). It is
therefore plausible that the protection affects consolidation decisions, especially among large operators with shared
failure domains. On the other hand the different cutoffs of the consolidation forecast are conditional scenarios and
do not estimate actual elasticity. The direction and size of the effect are sufficient for disclosure; they are not
sufficient to conclude how much economically accountable core stake would actually be lost. Monitor core stake share,
consolidation and the prevalence of correlated downtime if the owners retain the rule.

### 4. Options and a cheaper alternative considered

I rederived the always-offline expectations and upper percentiles for the two proposed modifications, in the same
fixed-effective-balance model used for their comparisons, excluding flag penalties.

| Option | Independent check | Verdict |
|---|---|---|
| A: retain unscaled leak and disclose | Current orbit rule preserves expected ordinary flag penalties. The shelter is real, as above, and the orbit carries no finality weight. | Prefer, subject to explicit owner acceptance of the incentive. |
| B: scale the orbit score and penalty, adjusting the first miss | With r=C/K, n observed misses from zero score give linear loss [r²n(n−1)/2+rn]/Q. Its expectation equals t(t+1)/(2Q) for a continuously offline validator. Binomial 99th-percentile losses are 2.0, 2.9 and 5.3 times the corresponding core value after 7 days at plateau, Hegotá and 1M; after 1 day they are 4.3, 8.4 and 27.8 times. The independent score-distribution calculation above, scaled and averaged over the draws, yields 12.4–26.3 times the core's inactivity loss at q=10% and 5.4–8.4 times at q=20% for plateau/Hegotá. | Reject as proposed; it changes the expected cost of intermittent faults, not merely the variance. |
| C: sticky miss | The first draw's waiting time is geometric. Summing the remaining leak duration's triangular penalty over its distribution yields 0.946, 0.833 and 0.567 times the core's linear loss at 7 days for plateau, Hegotá and 1M. An isolated sampled failure followed by a successful draw, starting from zero score with enough remaining leak time, costs r²/Q in expectation (0.012%, 0.126%, 1.404%). | Reject as proposed; observation staleness creates large false charges, and the rule adds work/state without helping finality. |

A cheaper *partial* alternative is a bounded extra target-miss penalty during a leak, using the existing sampled
flag-penalty path and no per-validator history. It avoids the sticky rule's state and the scaled score's dependence
on runs of sampled failures. It cannot both close the large sustained-outage gap and keep small intermittent faults
cheap. In particular, for an additive penalty on observed misses whose size depends only on the leak duration, the
expected total under independent misses of probability q is q times its always-offline expectation. Equalizing the
7-day always-offline linear inactivity loss of 7.3975% would then assign 0.73975% to 10% independent downtime,
more than 500 times the core expectation of 0.001406%. A cap controls that cost at the price of leaving the gap.
This is why I would not substitute that cheap rule for A. Estimating a missed-draw fraction over a longer history
could improve calibration but would require a new estimator, history and transition semantics. With a sparse draw
process, an unobserved outage and continuous uptime can leave the same participation history; no rule that uses
only that history can distinguish them individually. No cheap exact and fair replacement was established.

## Issues

One action remains, already recorded in [orbit leak shelter unstated](../findings/2026-12-11-orbit-leak-shelter-unstated.md)
(low severity as a documentation finding). At the pinned base, `specs/_features/pq/beacon-chain.md`,
`get_flag_index_deltas`, does not state the policy consequence of not scaling inactivity penalties. I agree with the
finding and prefer parameter-independent wording rather than numerical estimates in normative spec prose, for example:

> Inactivity penalties are not scaled because only the core's target votes justify. An unslashed validator outside
> the core is scored and charged only in epochs in which it is drawn. Consequently, during a leak, validators outside
> the core incur substantially smaller expected losses than continuously eligible validators with the same outage;
> this reduces the incentive to consolidate into the core for operators expecting correlated downtime.

The magnitude is conditional on the population, duration, balances, score history and participation pattern, as the
review demonstrates. This wording also preserves the slashed-validator eligibility exception. No new finding is
filed for limitations of the analytical recovery bound or earlier numerical records, as none changes the existing
spec action. The owners must decide whether to accept the incentive; this review does not close or reclassify the
finding.

## Not checked

No new pyspec or full-chain run was performed at the pinned base; the independent evidence is a derivation and
integer arithmetic, plus inspection of the earlier run's method and outputs. Did not validate the original
consolidation snapshot, model actual operators' choices, test alternative consensus behavior, or estimate real outage
frequency, execution revenue, missing proposals, post-leak losses, and variable population or non-independent draws.
The recovery calculation checks quorum weight rather than a complete chain's recovery under arbitrary network
conditions. No consensus code was changed.
