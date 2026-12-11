---
kind: analysis
title: Orbit pay scaled by pool over orbit size and weights 15/26/15/8 keep every candidate's expected pay and total issuance on today's curve
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethlabs-org/consensus-specs@2bd5af7172e96eff235714486e67532d2408b818, ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@6ece4b7bb46878364564bfba8528c0cb104136f3, ethlabs-org/consensus-specs@cf229747eaf8424d2b26a0a2f5a34e2b04272f9e, ethlabs-org/consensus-specs@6a1619b433320f25002455f1b5e4faad15f01ecb, ethlabs-org/consensus-specs@1f4db4e4f0aa980ae7137c941da0de3a8d5aaf4b, ethlabs-org/consensus-specs@d7bf14425f2fdc3c8660312a5f0c42647027f1e9, ethlabs-org/consensus-specs@613c2731b1b628b2378683d36da1854f73db39fd, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-attesting-set-alternatives.md
updated: 2026-12-11
---

## Question

Only the attesting set (a core of 6,144 plus an orbit of 2,048 drawn each epoch) attests, but every active
validator holds stake. How is each validator paid so that being outside the core is neither a discount nor a
bonus, how is the sync committee's reward weight reassigned now that sync committees are gone, and what does the
inactivity leak charge a validator outside the core?

## Method

- Read the reward path at `30c8fc45e` in
  [beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md):
  the incentivization weights, `get_base_reward_per_increment`, `get_attester_base_reward`,
  `process_rewards_and_penalties`, `scale_orbit_deltas`, `get_flag_index_deltas`, `get_eligible_validator_indices`
  and the proposer reward in `process_attestation`.
- An independent replay on the minimal preset of the two reward commits, with the core and orbit redrawn epoch to
  epoch, comparing issuance at full participation with the base-reward formula.
- Income figures computed here from the formulas, at 42.58M ETH of active stake (mainnet slot 15,836,224 on
  2026-12-09, less the stake that cannot register) and three candidate populations from our earlier consolidation
  forecast, with every class that can register registered and owners' `0x02` stake merged to 8,192 ETH at the fork:
  668,965 candidates (today's credentials, no further conversion), 304,367 (77.5% of stake in `0x02`, the Hegotá
  forecast) and 97,684 (93%, the plateau). Consensus-layer issuance only; execution-layer fees are left out.
- A Monte Carlo model of the inactivity leak for one validator outside the core (100,000 trials per case), drawn
  with probability K/C each epoch, where K = 2,048 and C is the number of candidates outside the core, at C/K = 46,
  148, 349 and 7: the plateau and Hegotá forecast of the 2026-12-05 snapshot (about 100k and 310k validators), all
  720,543 validators of that snapshot as they are, and a combined bad case. Altair inactivity with Bellatrix's
  quotient.

## Result

### Decision

**Weights: 15 / 26 / 15 / 8 over 64** (source, target, head, proposer; [`2bd5af717`](https://github.com/ethlabs-org/consensus-specs/commit/2bd5af7172e96eff235714486e67532d2408b818), re-decided by the owners on
2026-12-11). Sync committees are removed, so `SYNC_REWARD_WEIGHT` is 0 and its 2 sixty-fourths go one each to the
source and head flags; target stays at Altair's 26. The flags sum to 56 = 64 − 8, so the proposer's inclusion reward
keeps its denominator of 448 and earns exactly 8/64 of the base rewards it includes, and an epoch in which everyone
attests issues the full base reward. The missed-source penalty rises from 14 to 15 sixty-fourths (+7.1%), the
missed-target penalty stays Altair's 26; head carries no penalty, and the inactivity penalty does not use the weights.
The earlier choice, 15 / 27 / 14 / 8 ([`cf229747e`](https://github.com/ethlabs-org/consensus-specs/commit/cf229747eaf8424d2b26a0a2f5a34e2b04272f9e),
2026-12-10), gave the second unit to target instead of head and raised the missed-target penalty to 27.

The freed 2 units spread proportionally over 14 / 26 / 14 / 8 would be 14.45 / 26.84 / 14.45 / 8.26. By squared error
the closest splits give target the first unit by largest remainder and then break a source-head tie, which is how the
earlier choice was made. The owners re-decided for 15 / 26 / 15 / 8, which keeps Altair's target weight and gives
source and head the same weight, as Altair does, at a larger squared error:

| Split | Error against proportional | Squared error | Flags sum |
| --- | --- | ---: | ---: |
| 15 / 27 / 14 / 8 (earlier choice, 2026-12-10) | +0.55 / +0.16 / −0.45 / −0.26 | 0.60 | 56 |
| 14 / 27 / 15 / 8 | −0.45 / +0.16 / +0.55 / −0.26 | 0.60 | 56 |
| 14 / 27 / 14 / 9 | −0.45 / +0.16 / −0.45 / +0.74 | 0.98 | 55 |
| **15 / 26 / 15 / 8 (chosen, 2026-12-11)** | +0.55 / −0.84 / +0.55 / −0.26 | 1.37 | 56 |
| 14 / 28 / 14 / 8 | −0.45 / +1.16 / −0.45 / −0.26 | 1.82 | 56 |

**How each validator is paid.**

| Piece | Rule | Function |
| --- | --- | --- |
| Base reward | Over all active stake, in the attesting set or not, so a change of the attesting set changes no one's base reward | `get_base_reward_per_increment` |
| Core member | Altair flag rewards and penalties, every epoch | `get_flag_index_deltas` |
| Orbit member | Its flag rewards and penalties for the epoch it attested, multiplied by `orbit_candidate_count / len(orbit)`, the number of validators outside the core it was drawn from over the orbit size | `scale_orbit_deltas` |
| Flag share | Participating stake of the previous epoch over the stake of the previous epoch's attesting set, the set it was drawn from | `get_flag_index_deltas` ([`6a1619b43`](https://github.com/ethlabs-org/consensus-specs/commit/6a1619b433320f25002455f1b5e4faad15f01ecb)) |
| Proposer | 8/64 of the base rewards of the flags it includes, with an orbit attester's base reward multiplied by the same factor | `get_attester_base_reward` ([`1f4db4e4f`](https://github.com/ethlabs-org/consensus-specs/commit/1f4db4e4f0aa980ae7137c941da0de3a8d5aaf4b)) |
| Proposer draw | From all candidates by effective balance, in the attesting set or not | `get_beacon_proposer_indices` |
| Inactivity penalty | Unscaled; charged only to the epoch's attesting set (and slashed validators not yet withdrawable) | inherited, through `get_eligible_validator_indices` |

**Issuance stays on the curve.** A validator outside the core is drawn with probability K/C each epoch and paid C/K
times an epoch's flag reward when drawn, so in expectation it is paid as an attester with the same record. Summed
over all candidates, expected flag issuance is 56/64 of the base rewards of all active stake, and the proposer's 8/64
on top, which is Altair's curve. Measured on the replay: a full-participation epoch issues 64/64 of the base reward
less rounding (−12 Gwei of 318.6M in the core; −21 to −47 Gwei of 170M to 271M in the orbit).

Three fixes were needed to get there:

- With Altair's 14 / 26 / 14 / 2 / 8 and the sync share simply unpaid, a full epoch issued 432/448 of the curve,
  about 61.7/64, and proposers earned 54/448 instead of 8/64. The weight change restores both.
- Weighing the previous epoch's participants against the current epoch's attesting set (the inherited
  `get_total_active_balance`) let the participation share exceed 1 when a heavy orbit member was replaced by a light
  one, even with no exits. With the weights alone, full participation missed the curve by +4.08 / +1.00 / −3.66 /
  +2.40% from epoch to epoch on the replay. Mainnet has the same mismatch only through churn.
- Without scaling the proposer's reward for orbit attesters, proposers were underpaid for orbit votes, by the share
  of stake outside the core.

**Income: core, orbit and the earlier reserve.** Computed at 42.58M ETH active, full participation, consensus layer
only: attestation flags pay 2.23% a year and proposals 0.32%, 2.55% in total.

| Position | Expected consensus-layer income | Duties and risk |
| --- | --- | --- |
| Core member | 2.55%/yr | Attests every epoch; slashable |
| Orbit candidate (outside the core) | 2.55%/yr in expectation | Attests when drawn; proposes; slashable; must stay online |
| Earlier design, registered reserve validator (9/10 attestation pay, proposes) | about 2.33%/yr | Proposes; no attestation duty |
| Earlier design, unregistered reserve validator (9/10 attestation pay, no proposals) | about 2.01%/yr | None |
| This design, unregistered at the fork | 0 | Exited at the fork |

**Orbit income is lumpy.** The expectation is exact; the timing is not. Draws per period are binomial, so the spread
of attestation income over a period is about 1/√(draws):

| Population (candidates) | Outside the core | Drawn every | Draws a month | Spread over a month | Spread over a year | Penalty for one missed draw, 32 ETH |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Today's credentials (668,965) | 662,821 | 324 epochs (1.44 d) | 21 | 22% | 6.3% | 0.0021 ETH |
| Hegotá forecast (304,367) | 298,223 | 146 epochs (0.65 d) | 47 | 15% | 4.2% | 0.0009 ETH |
| Plateau (97,684) | 91,540 | 45 epochs (0.20 d) | 153 | 8% | 2.3% | 0.0003 ETH |

A missed draw costs C/K times one epoch's source and target penalty, the same multiple as the reward, so a validator
that misses a share q of its draws loses what a core validator missing q of its epochs loses, in expectation.
Proposal income is equally lumpy for core and orbit, as on mainnet today.

**The inactivity leak drains only the core.** Justification counts only the core's target votes
([`613c2731b`](https://github.com/ethlabs-org/consensus-specs/commit/613c2731b1b628b2378683d36da1854f73db39fd); see
[core-only-finality](2026-12-10-core-only-finality.md)), so the orbit cannot hold up finality and the leak has
nothing to heal there. During a leak flag rewards are not paid; flag penalties (scaled for the orbit) and the
inactivity penalty apply. The inactivity score of a validator outside the core moves only in epochs it is drawn, and
it is charged only then, so over a stall it loses about (K/C)^2 of what a core validator loses, not K/C. From the
model, a week-long stall with the validator offline from its start, 32 ETH:

| | Core | Outside the core, C/K = 46 | C/K = 148 |
| --- | ---: | ---: | ---: |
| Inactivity leak | 2.37 ETH | 1.2 mETH | 0.13 mETH |
| Flag penalties (scaled) | about 10 mETH | about 10 mETH | about 10 mETH |

The owners kept the leak unscaled. The spec's rewards note states the (K/C)^2 effect.

### Where the orbit scale is applied, and why it stays in two places

At `pq-orbit` 6ece4b7bb an orbit validator's flag rewards and penalties are multiplied by C / K, where C is
`orbit_candidate_count` and K is `len(orbit)` = min(`ORBIT_SIZE`, C), in two places:

- `get_flag_index_deltas` scales after the inherited Altair division: its final loop does
  `rewards[index] * count // len(orbit)`, and the same for penalties ([L1862–1898](https://github.com/ethlabs-org/consensus-specs/blob/6ece4b7bb46878364564bfba8528c0cb104136f3/specs/_features/pq/beacon-chain.md#L1862-L1898)).
- `get_attester_base_reward` scales the base reward used for the proposer's reward, where the product stays small
  ([L1523–1532](https://github.com/ethlabs-org/consensus-specs/blob/6ece4b7bb46878364564bfba8528c0cb104136f3/specs/_features/pq/beacon-chain.md#L1523-L1532)).

**Rejected: one place.** `get_flag_index_deltas` could take its base reward from `get_attester_base_reward` and drop the
final loop: about 6 lines shorter, and only rounding changes, by at most about C / K gwei per orbit validator per epoch.
But the scale would then sit inside the inherited uint64 product `base_reward * weight * unslashed_participating_increments`.
Worst case (computed with the target weight of 27 then in force; with 26 every numerator below is 26/27 as large, which
moves no conclusion): the whole supply staked (about 120M ETH), the orbit validator at 8,192 ETH, `TIMELY_TARGET_WEIGHT` 27,
`ORBIT_SIZE` 2,048, every other candidate at a minimum balance m, and participating increments capped by the attesting
set's stake, (`CORE_SIZE` + `ORBIT_SIZE`) × 8,192 ETH:

| Minimum candidate balance m | Numerator with the scale inside | Against 2^64 |
| --- | --- | --- |
| 32 ETH | 5.0e18 | 3.7× headroom |
| 16 ETH (ejection balance) | 1.0e19 | 1.8× headroom; overflows from about 408M ETH staked |
| 8 ETH or less | 2.0e19 and up | overflows |

With the scale after the division, as specified, the same numerator is about 2.7e15, roughly 6,750× under 2^64, and the
scaled final value `reward * C` about 4.8e12. At today's scale (36M ETH in 32-ETH validators) the one-place version's
numerator would be about 1.5e18, only 13× headroom. Balances below 16 ETH are reachable: a validator ejected during an
inactivity leak stays active, and so a candidate, while it waits in the exit queue, and its balance keeps falling. An
overflow raises in the spec's uint64 arithmetic and wraps in clients.

Dividing by `WEIGHT_DENOMINATOR` before multiplying by the increments would gain 64× (about 115× headroom at 16 ETH in the
worst case), but it rewrites the inherited Altair formula and still overflows for candidates near 1 ETH.

**Decision (fradamt, 2026-12-11):** keep the two-place scaling; no spec change.

### Alternatives and why they lost

| Alternative | What it was good at | What killed it | Could it come back? |
| --- | --- | --- | --- |
| Keep Altair's weights and leave the sync share unpaid | No constant changes | Issuance at 61.7/64 of the curve and proposers off 8/64 | No |
| 15 / 27 / 14 / 8 (the earlier choice, 2026-12-10) | Smallest squared error against a proportional split, with 14 / 27 / 15 / 8 | Re-decided on 2026-12-11 for 15 / 26 / 15 / 8, which keeps Altair's target weight and penalty and its equal source and head weights | Only by another owner decision |
| 14 / 27 / 15 / 8 (tie toward head) | Head carries no penalty, so the missed-source penalty stays 14 | Same squared error as the earlier choice; set aside with it | It is a coin flip; no evidence favours either |
| 14 / 27 / 14 / 9 (spare unit to the proposer) | Simple | Flags sum to 55, so the proposer denominator and full-epoch issuance change | No |
| Reserve pay: unregistered or unseated validators stay active at 9/10 of an attester's attestation pay, with no attestation duty (the previous design, `pq-fast/gloas-min`) | Missing the deadline cost about a fifth of consensus-layer income, not the stake | Duty-free pay at 9/10 of the 56/64 that attestation flags carry, 78.75% of an attester's consensus-layer income (91.25% for a registered reserve validator, which also proposed), made a risk-free product unless effective balances were frozen and entry closed. The orbit gives the same people full expected pay for real duties. Removed with the reserve on 2026-12-09 ([`d7bf14425`](https://github.com/ethlabs-org/consensus-specs/commit/d7bf14425f2fdc3c8660312a5f0c42647027f1e9)) | See [keys-and-registration](2026-12-10-keys-and-registration.md) |
| Credit every validator every epoch as if it attested and charge misses per seat (a "credit everyone" rule from the earlier seats designs) | Smooth income; an absent validator still pays for its misses | It belonged to the seats designs, which the core and orbit replaced; scaling the orbit's own flag deltas gives the same expectation with inherited code | No |
| Scale the orbit's leak by C/K: score changes and penalty both multiplied, and a drawn miss charged on its score less the extra raise (`pq-fast/gloas-min-ring-orbit-leak` on ethlabs-org/consensus-specs, about +12/−4 lines) | An offline validator outside the core loses what a core validator loses, in expectation; scores mean the same inside and outside the core | With core-only finality the orbit cannot stall finality, so scaling charges pool validators the core's quadratic leak for stake that cannot restore it. Its price is a lumpy loss: in a week-long stall the worst 1% of offline validators outside the core lose 1.9 to 4.4 times what a core validator loses. Scaling both sides plainly makes one missed draw cost C/K squared times a core miss (2.7 ETH for a 2,048-ETH validator at C/K = 148) | Yes, if the orbit ever carries finality weight |
| Flag share against the current epoch's attesting set (inherited) | No change | Overpays when the orbit redraw lowers the current set's stake | No |
| Base reward over the attesting set only | One total for everything | Every redraw of the orbit would change every validator's base reward, and per-ETH issuance would follow the attesting stake rather than all stake | No |

## What it means for the spec

- `scale_orbit_deltas` and `get_attester_base_reward` must use the `orbit_candidate_count` stored with the set the
  attestation belongs to, not a fresh count; the set stores it for that reason.
- Clients that cache the active total, or carry precomputed totals across the fork, must use two totals: the
  previous epoch's attesting set for flag shares and all active stake for the base reward. See
  [client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md).
- At the end of the fork epoch the previous epoch's attesting set is empty, so its total floors at one increment.
  Nobody is paid for it because the upgrade carries no participation that counts; only slashed validators, slashed in
  Heze or during the fork epoch, take their usual penalty. See [upgrade-boundary](2026-12-10-upgrade-boundary.md).
- The constants changed, so formal models of the reward arithmetic must be rerun with them. The largest flag
  numerator is back to about 5.17·10^15 with target at 26, about 3,560 times below 2^64.

## Open questions

- Unscaled, the leak shelters stake below the core: an offline validator outside the core risks about (K/C)^2 of a
  core validator's stall loss. That pulls against consolidation into the core. Is it worth a rule?
- Should a monthly income spread of 15 to 22% for small validators be stated to stakers and pools, whose accounting
  (smoothing pools, oracles) may assume steady attestation income?
- The proposer's 8/64 is still paid during a leak, as on mainnet; no PQ-specific analysis looked further.
