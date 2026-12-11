---
kind: analysis
title: Justification, finality and fork choice count only the core; the orbit is paid but carries no consensus weight
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@613c2731b1b628b2378683d36da1854f73db39fd, ethlabs-org/consensus-specs@fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df, ethlabs-org/consensus-specs@b8aec8595bdd56ed534af60e3d4f9534b0b26acb, ethlabs-org/consensus-specs@77470ef41068cf5eaacebfc69e3334333aa192fd, ethlabs-org/consensus-specs@b9cc5af44ab45b7ab5765ef34f42bac7a51295ad, ethlabs-org/consensus-specs@968fe4d994b3c914702c9f47aaa6f0a014361ded, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-attesting-set-alternatives.md
updated: 2026-12-10
---

## Question

pq-orbit's attesting set is a core (the 6,144 largest candidates by effective balance, changing only within churn
limits) plus an orbit (2,048 other candidates drawn uniformly, anew every epoch). Should the orbit's votes count for
FFG justification and finalization, and for LMD-GHOST fork choice, or only the core's? What does each choice cost in
accountable safety, liveness, the inactivity leak, fast confirmation and spec size, and what do orbit votes still do
if they count for neither?

## Method

- Read the rules at the spec head: `process_justification_and_finalization`, `get_total_core_balance`,
  `update_core` and `process_rewards_and_penalties` in
  [beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md),
  `get_fork_choice_indices` and the fast-confirmation overrides in
  [fork-choice.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/fork-choice.md),
  and [weak-subjectivity.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/weak-subjectivity.md).
- Compared against the design before 2026-12-10, in which the orbit's target votes counted for justification at their
  own effective balance, and its head votes counted in fork choice.
- Stake figures come from a model of the beacon state at mainnet slot 15,805,056 (2026-12-05), with key merge to an
  8,192 ETH cap and every leftover 0x01 validator registering. Four populations: the plateau (about 100k validators,
  93% of stake consolidated), the Hegotá forecast (310k, 77.5%), today's credentials unchanged (all 720,543 validators
  of the snapshot as they are, at the 2,048 cap, so 714,399 candidates outside the core and r = 349 of them per orbit
  seat), and a combined bad case (cap 2,048, Lido and EigenPods unregistered). The orbit's expected weight R and the
  overlap X of two orbits come from the same model; "worst pair" is the pair of epochs in a year with the least
  overlap and heaviest orbits, at 6σ.
- The core-only change was first built as a sketch on the earlier design and tested: two epoch-processing tests and a
  fast-confirmation test, each checked to fail on mutants of the rule, plus the full minimal `pq` suite, which failed
  the same inherited test IDs before and after. The leak figures come from a 100,000-trial simulation of one
  validator's inactivity score and penalty.

## Result

### Decision

**Only the core counts, for FFG and for fork choice.** Justification weighs the core's timely target votes of each
epoch against the stake of the current epoch's core
([613c2731b](https://github.com/ethlabs-org/consensus-specs/commit/613c2731b1b628b2378683d36da1854f73db39fd)).
Fork choice, proposer boost, the reorg thresholds and fast confirmation count the core's latest messages only
([b9cc5af44](https://github.com/ethlabs-org/consensus-specs/commit/b9cc5af44ab45b7ab5765ef34f42bac7a51295ad)).
fradamt decided both on 2026-12-10. The orbit attests, is paid and can be slashed, but its votes move neither the head
nor a checkpoint.

### Why the orbit was taken out of FFG

1. **Accountable safety becomes a third of the core, with no orbit term.** Two conflicting finalizations need two
   supermajority links. If the links share a target epoch, both quorums come from one set; if one surrounds the other,
   they come from two epochs' sets. With the orbit in FFG and redrawn every epoch, the attacker uses the second case,
   and the guarantee is C/3 + X − (R_a + R_b)/3, where C is the core's stake, R an orbit's weight and X the stake drawn
   into both orbits. Core-only FFG gives C/3 in both cases. Both lose ordinary churn on top (see
   [accountable safety under rotation](2026-12-10-accountable-safety-under-rotation.md)).

   | Slashable stake | Orbit share of attesting stake | Orbit in FFG, same epoch | Orbit in FFG, across epochs (expected / worst pair) | **Core only** |
   | --- | ---: | ---: | ---: | ---: |
   | Plateau, 100k | 0.2% | 13.32M | 13.24M / 13.22M | **13.29M** |
   | Hegotá forecast, 310k | 0.2% | 11.24M | 11.17M / 11.17M | **11.22M** |
   | Today's credentials | 0.7% | 4.11M | 4.02M / 4.00M | **4.08M** |
   | Combined bad case | 8.2% | 4.56M | 3.61M / 3.37M | **4.19M** |

   Core-only gives up R/3 in the same-epoch case, which an attacker never needs, and gains 0.04–0.08M ETH over the
   cross-epoch guarantee in the three likely populations and 0.58–0.82M ETH in the combined bad case.
2. **A redraw alone could flip justification.** Justification at the end of epoch e weighs the previous epoch's target
   votes, cast by e−1's core and orbit, against the current epoch's total, which holds e's orbit. With the orbit in
   FFG, the two orbits differ entirely, so a heavier or lighter draw moves the ratio without anyone changing their
   vote, and can decide whether e−1 reaches two thirds. An independent review raised this. With core-only FFG the core
   changes between epochs only by churn, which the weak subjectivity period already counts, as on mainnet.
3. **RANDAO bias of FFG weight goes away.** The orbit of epoch e+2 is fixed from the RANDAO mix at the end of e, so the
   last proposers of e could bias, by withholding, how much FFG weight the orbit carries. The core is ranked by
   effective balance; its tie-break uses the same seed (see
   [core entry and churn](2026-12-10-core-entry-and-churn.md)), but only within the entry budget.
4. **The weak subjectivity formula becomes true as written.** It bounds churn, not a set redrawn every epoch. With the
   orbit in FFG, its turnover used part of the 10-point `SAFETY_DECAY` budget the formula assumes is all churn: 0.2
   points in the likely populations, 0.7–0.9 today and 7.0–8.7 in the combined bad case, where the true period would
   have been 2.3 days against 4.9 by the formula. Core-only FFG takes the core's stake as the total and needs no orbit
   term.
5. **Liveness depends on the core alone.** Finality needs two thirds of the core's stake, whoever the orbit draws.
   With the orbit counted, the core needed 63.7–72.6% of itself in the combined bad case, depending on the orbit's
   participation, and an offline orbit was replaced each epoch by another sample of the same pool, so its offline
   share never fell during a leak.

**The cost** is the orbit's share of finality weight, which was 0.2% in the likely populations, and the message: finality
comes from the 6,144 largest validators. That is where it came from before, to within that 0.2%.

### The inactivity leak for the orbit: left unscaled

The leak exists to restore a two-thirds quorum, and orbit stake is not in it, so the orbit needs no leak. The spec keeps
the inherited, unscaled penalty
([`process_rewards_and_penalties` note](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md)).
An orbit validator's score moves, and it is charged, only in the epochs it is drawn, so over a leak it loses about
(orbit size / candidates outside the core)² of what a core validator loses. Over a two-week leak, offline throughout:

| | Core validator | Validator outside the core (expected draws) |
| --- | ---: | ---: |
| Plateau | 29.6% | 0.014% (69) |
| Hegotá forecast | 29.6% | 0.001% (21) |
| Today's credentials | 29.6% | 0.000% (9) |
| Combined bad case | 29.6% | 0.64% (462) |

Its offline deterrent is the scaled flag penalties for missed source and target, which apply in a leak too. Zeroing
the leak for the orbit exactly would take two one-line overrides and buy nothing a reader needs.

### Alternatives and why they lost

| Alternative | Good at | What killed it | Could it come back? |
| --- | --- | --- | --- |
| **Orbit in FFG** (the design before 2026-12-10) | Every staker's target vote counts toward finality | The cross-epoch safety term, a redraw that can flip justification, RANDAO bias of FFG weight, a weak subjectivity formula that did not hold, and a leak that cannot drain a redrawn orbit; all for 0.2% of finality weight in the likely populations | Only if the orbit grows to a large share of stake, which needs aggregation, and then with a churn-limited orbit |
| **Orbit in FFG with a scaled leak**: score changes and penalty multiplied by candidates / orbit size, with a drawn miss charged on its score less the raise beyond one epoch ([trial](https://github.com/ethlabs-org/consensus-specs/commit/968fe4d994b3c914702c9f47aaa6f0a014361ded), about +12/−4 spec lines) | An offline validator outside the core loses what a core validator loses in expectation, so a stall heals as upstream | Lumpy: in a week-long stall the unluckiest 1% of offline outside validators lose 1.9× (100k), 3.0× (310k) or 4.4× (today) what a core validator loses. The plain scaling, without the correction, charged one missed draw r² times a core validator's missed epoch (15 ETH for a 2,048 ETH validator at today's r = 349). The liveness gain was 0.01 days at a 0.2% orbit share. Moot once the orbit left FFG | Only together with orbit-in-FFG |
| **Orbit in fork choice while justification is on time** ([b8aec8595](https://github.com/ethlabs-org/consensus-specs/commit/b8aec8595bdd56ed534af60e3d4f9534b0b26acb), next section) | Head votes from every staker; the newest set every branch shares | Complexity for 0.2% of weight: two counting modes, a boost denominator that differs from the counted set, an upgrade-epoch special case | Possibly, if the orbit's weight grows |
| **Fork choice counts any candidate's latest message** (never built) | One line | Weighs orbit draws that exist on one branch only and that its proposers can grind (about 32 bits of RANDAO choice an epoch on a private branch, raising a 30% attacker's orbit share to about 37%); stale votes pile up without bound | No |
| **Shorter fast-confirmation change**: keep the attesting set in the FFG estimate and demand the whole orbit weight as margin (`3 * support >= 2 * total + orbit_weight`) | Two one-line overrides, sound | Gives up the orbit's share of confirmation margin and needs a proof sentence; the exact version counts the same set as justification | Yes, as a simplification if the exact overrides prove costly for clients |
| **Make `get_active_validator_indices` return the core** and add an accessor for the whole set | Inherited justification code unchanged | Needs more overrides (committee count and lookup, participation, flag deltas), and fast confirmation still needs its FFG half rewritten | No |

### The fork-choice rule that existed, and why it went

Before 2026-12-10 the earlier design's fork choice weighed the attesting set of the justified epoch J, read from the
justified checkpoint state. Orbit members attest only in their own epoch, so that counted the core plus stale votes
from J's orbit. Commit
[b8aec8595](https://github.com/ethlabs-org/consensus-specs/commit/b8aec8595bdd56ed534af60e3d4f9534b0b26acb) replaced
it: a latest message counted if its validator was in the attesting set of J or J+1, both read from the justified state,
while J+1 is at least the current epoch; with any further delay, only J's core counted. Proposer boost and the reorg
thresholds took their total from J+1's set. Reading sets only from the justified state kept fork-choice weight a
function of J, as Gasper requires, so a private branch could not grind the counted orbit.

[77470ef41](https://github.com/ethlabs-org/consensus-specs/commit/77470ef41068cf5eaacebfc69e3334333aa192fd) added a
third mode: only the core while the justified checkpoint is before the upgrade, because a justified state from before
the upgrade draws its own orbits, which the chain does not use. With three modes and an orbit worth 0.2% of the weight,
fradamt chose to "just count only the core in fork-choice to begin with"
([b9cc5af44](https://github.com/ethlabs-org/consensus-specs/commit/b9cc5af44ab45b7ab5765ef34f42bac7a51295ad):
+28/−57 spec lines, +13/−133 test lines). It removed the delay switch, the J<F mode, the 0.2% gap between the boost
denominator and the counted set, and the orbit's role in fast confirmation's tolerance at epoch starts.

### What orbit votes still do

| Role | At 30c8fc45e |
| --- | --- |
| Rewards | All three flags pay, scaled by candidates / orbit size, so a registered validator outside the core earns an attester's pay in expectation; the proposer's inclusion reward for an orbit vote is scaled the same way. See [rewards and issuance](2026-12-10-rewards-and-issuance.md) |
| Penalties | Missed source and target are penalized at the same scale; head has no penalty. The inactivity penalty is unscaled (above) |
| Committees, PTC | Orbit members sit in beacon committees, and the payload timeliness committee is drawn from the slot's beacon committees, orbit members included |
| Builder payments | A same-slot head vote from an orbit member adds its effective balance to the builder's payment weight, and the quorum is a fraction of the attesting set's stake |
| Slashing | Orbit attestations carry source and target, so double votes and surround votes are slashable as before |
| Totals | The churn limits and the proportional slashing penalty are computed on the attesting set's stake, orbit included |
| Liveness | No finality, fork-choice or leak rule reads orbit participation (rewards and builder payments, above, do). The leak keys on finality, which the core alone decides; an orbit validator's own score moves only when drawn. Orbit votes are evidence that a staker is online only for its own pay |
| Fork choice, FFG, fast confirmation | Nothing |

Proposals are not an orbit role: every candidate proposes by stake, in the attesting set or not.

### Fast confirmation

Fast confirmation predicts whether the current target will be justified, so its FFG estimate must count the set that
justification counts. If it weighs the attesting set while justification weighs the core,
`will_current_target_be_justified` can report two thirds of the attesting set while the core is short of two thirds of
itself, by up to the orbit's share. An earlier configuration that mixed core-only weights with whole-set totals
produced a real wrong confirmation in a run. The spec therefore counts the core in `get_current_target_score`, in the
committee weight and adversarial weight of `compute_honest_ffg_support_for_current_target`, and in the totals of both
`will_*` checks. The full-epoch shortcut in `compute_committee_weight_between_slots` is removed, since an epoch's
attesting-set total includes the orbit. Across the upgrade, fast confirmation has a separate problem, covered in
[the upgrade boundary](2026-12-10-upgrade-boundary.md).

### Cost in spec size

| Change | Spec lines |
| --- | --- |
| Core-only FFG as first sketched | +117/−1 spec Python, of which 46 lines differ from the functions copied: one justification override, `get_total_core_balance`, one line in the weak subjectivity period, four fast-confirmation overrides |
| As landed, [613c2731b](https://github.com/ethlabs-org/consensus-specs/commit/613c2731b1b628b2378683d36da1854f73db39fd) | +222/−16 in the three spec files, prose included; +195 test lines |
| An emptied core takes entrants during a leak, [fb9dcbd93](https://github.com/ethlabs-org/consensus-specs/commit/fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df) | One condition in `update_core`. Without it, a leak that empties the core would let an orbit-only attesting set justify with no votes, since an empty total floors at one increment |
| Core-only fork choice, [b9cc5af44](https://github.com/ethlabs-org/consensus-specs/commit/b9cc5af44ab45b7ab5765ef34f42bac7a51295ad) | Net −29 spec lines against the orbit rule it replaced |

Most of the fast-confirmation cost is that its weight helpers are shared between its LMD and FFG halves, so the FFG
half computes the core's committee weight inline.

## What it means for the spec

- Nothing further is needed for this decision; it is in the spec at 30c8fc45e.
- Three totals still count the attesting set and are documented: the proportional slashing penalty (an attacker
  slashed for a third of the core loses C/(C+R) of its stake, over 99% in the likely populations and 92% in the combined
  bad case), the churn limits (slightly larger than core-only limits, which only shortens the weak subjectivity
  period), and the builder-payment quorum. Each could point at the core with one changed line in a copied function;
  the spec follows upstream instead.

## Open questions

- Should `process_slashings` measure against the core, so that a third of the core is slashed in full? One line.
- If aggregation later allows a much larger orbit, does the orbit come back into fork choice, and with which rule? The
  "J and J+1 sets from the justified state" rule is the documented candidate.
- Formal proofs of accountable safety written for the earlier design need restating as "a third of the core, less
  churn"; the orbit term drops out.
