---
kind: finding
title: An offline validator outside the core loses about 30 to 400 times less than a core validator in a 1- to 14-day leak, and the spec no longer says so
status: accepted-risk
severity: low
authors: casparschwa:orbit-3
task: #22
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: ethlabs-org/consensus-specs@fe973d4be3a8ca4e1ba3f51cf855e028fd165eca, notes/analysis/2026-12-11-leak-core-and-orbit.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-core-only-finality.md, ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
updated: 2026-12-11
---

## Summary

A validator outside the core is scored and charged by the inactivity leak only in the epochs it is drawn into the
orbit, and its inactivity penalty is not scaled, so offline through a leak it pays little more than the flag
penalties it pays offline on any day. A core validator pays the leak in full: 0.16% of its stake for one day, 7.2%
for a week, 25.7% for two weeks (flag penalties included), against 0.0046% a day outside the core. This rewards keeping validators below the
core's cut, that is not consolidating, for anyone who expects a multi-day correlated outage. The owners kept the leak
unscaled, and the spec said why, until fe973d4be shortened the note to "Inactivity penalties are not scaled"; the
accepted effect is no longer stated in the spec. The sentence it had was also imprecise ("the square of the orbit
size over the candidate count").

## Where

`specs/_features/pq/beacon-chain.md` at `2aef45d3d`:

- `get_eligible_validator_indices`: the previous epoch's attesting set, plus slashed validators not yet withdrawable.
- `get_flag_index_deltas`: scales only the three flag deltas for the orbit; its note says "inactivity penalties are
  not" and nothing more.
- Inherited unchanged: `process_inactivity_updates` (Altair) and `get_inactivity_penalty_deltas` (Bellatrix), both
  over `get_eligible_validator_indices`.

The earlier note on the PQ `process_rewards_and_penalties`, from 51253d7c7 (the first commit of #5982) until
[fe973d4be](https://github.com/ethlabs-org/consensus-specs/commit/fe973d4be3a8ca4e1ba3f51cf855e028fd165eca): "Its inactivity penalty is not scaled. The leak
has to drain only the core, whose votes justify, and it does so as in Heze. The inactivity score of a validator
outside the core moves only in the epochs it is in the orbit, so over a leak it loses about the square of the orbit
size over the candidate count of what a core validator loses."

## Evidence

From [the leak analysis](../analysis/2026-12-11-leak-core-and-orbit.md): a pyspec run at `2aef45d3d` matched a
per-validator model on all 449,536 validator-epochs of a 1,757-epoch run, 1,670 of them in the leak (minimal preset,
core 48, orbit 8), and
the model gives, at 42.58M ETH active with an orbit of 2,048:

| Offline through a leak of | Core | Outside the core, expected (Hegotá forecast / about 1M validators) | Core / outside (Hegotá / 1M) |
| ---: | ---: | ---: | ---: |
| 1 day | 0.156% | 0.0046% / 0.0046% | 34 |
| 2 days | 0.612% | 0.0092% / 0.0092% | 67 |
| 7 days | 7.160% | 0.0325% / 0.0321% | 221–223 |
| 14 days | 25.655% | 0.0656% / 0.0642% | 391–399 |

Flag penalties, equal in expectation in both positions, are nearly all of the loss outside the core; its inactivity
part over 14 days is 0.015% at the plateau and 0.00016% at 1M. At the plateau the ratio is 33 at 1 day and 324 at
14 days. The ratio is not (orbit size / candidates)², which
is the inactivity part alone over a long leak, and not the earlier note's (orbit size)² / candidates.

As a yearly expectation against 2.55%/yr of consensus income, being in the core during one 2-day leak every 10 years
costs 0.060%/yr (2.4% of income), during one 7-day leak 0.71%/yr (28%). Outside the core, an outage also cannot start
a leak, since only the core justifies.

## Proposed fix

The owners choose between:

1. **Accept and state it** (smallest). Restore a note, for example on `get_flag_index_deltas`: "Inactivity penalties
   are not scaled: the leak has to drain only the core, whose votes justify. A validator outside the core is scored
   and charged only in the epochs it is drawn into the orbit, so offline through a leak it loses little more than its
   flag penalties: about 1/34 of a core validator's loss over one day of leak and 1/300 to 1/400 over two
   weeks, depending on the number of candidates." Text only, no behaviour change.
2. **Scale the orbit's leak** (the trial at
   [968fe4d99](https://github.com/ethlabs-org/consensus-specs/commit/968fe4d994b3c914702c9f47aaa6f0a014361ded), about
   +12/−4 lines). Equal to the core in expectation for a validator offline throughout, but the unluckiest 1% lose 2.0
   to 5.3 times the core's loss over 7 days (4.3 to 28 times over 1 day), and intermittent downtime is overcharged:
   13 to 26 times the core's loss at 10% downtime, 5 to 8 times at 20%.
3. **Sticky miss**: outside the set, keep scoring and charging every epoch with the status seen at the last draw.
   Close to the core for a validator offline throughout (0.57 to 0.95 of it over 7 days), but one missed draw in a
   leak costs 0.13% of stake at the Hegotá forecast and 1.4% at 1M validators, about a day or three of a core
   validator's leak, and it needs a per-validator status bit and per-epoch inactivity work over every candidate.

The analysis favours 1 on these numbers; its cost is the consolidation incentive above, which was not measured
against stakers' behaviour.

## Resolution

Accepted risk, by owner ruling (@fradamt, 2026-12-11): "No don't add notes, let's just document it internally. Is
there any better solution to this? Obviously anything where you get leaked a lot for a single missed vote is
problematic... Probably fine to leave it, they are not crucial for finality anyway".

- No spec note is added; the shelter stays as specified. These records are where it is documented: this finding and
  [the leak analysis](../analysis/2026-12-11-leak-core-and-orbit.md).
- No better design was found. The chain sees a validator outside the core only when it is drawn, about once every C/K
  epochs. Any rule that charges it the core's expected leak must therefore treat one missed draw as about C/K epochs
  offline, which is the heavy charge for a single missed vote that the ruling rules out (options 2 and 3 above both
  do this, as does charging on the share of draws missed, since a leak of days spans only a few draws). Capping that
  jump only splits the difference: a lower cap is a smaller charge per miss and less of the core's expected leak.
- The cross-family review ([inactivity-leak-cross-family](../reviews/2026-12-11-inactivity-leak-cross-family.md),
  OpenAI GPT) agrees with keeping the behaviour and with rejecting both equalization rules; it also asked for the
  explanation to be restored in the spec, which the ruling declines in favour of these records.
