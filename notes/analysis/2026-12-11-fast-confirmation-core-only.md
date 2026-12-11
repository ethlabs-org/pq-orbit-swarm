---
kind: analysis
title: Fast confirmation's safety argument carries over to core-only fork choice with each stake bound read against the core of its source state, but the one-slot 25% bound then holds once a year only up to 10 to 12% Byzantine core stake against 18 to 24% under Heze, and all 196 inherited tests run under PQ after tests-only fixes
status: final
authors: casparschwa:orbit-20, kevaundray:t119
task: #119
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: ethlabs-org/pq-orbit-swarm#119, ethlabs-org/consensus-specs@fcf6be6872e91266d3b3d73228f8ffb652668c17, ethlabs-org/consensus-specs#10, ethlabs-org/consensus-specs@cb55393e95929f733db4288e9d16b5bbc451bd6c, ethlabs-org/EthLib work/fradamt/pq-ring@75cae298989309eeea25d7bafb3eb0367b0f520c, notes/analysis/2026-12-11-fcr-core-proof-plan.md, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-spec-rationale-fork-choice.md, notes/analysis/2026-12-10-design-overview.md, notes/findings/2026-12-11-slashed-departures-fund-displacements.md, notes/findings/2026-12-11-empty-core-justifies-without-votes.md, notes/findings/2026-12-11-core-restarts-from-one-validator.md
updated: 2026-12-11
---

## Question

Does the safety argument of the fast confirmation rule carry over to pq-orbit, where fork choice and justification
count only the core and slot committees are drawn from the core and the orbit together? Which stake total must each
of its assumptions be read against, how often does its one-slot Byzantine bound fail for the core, and which of the
inherited fast confirmation tests run under `fork=pq`?

## Method

**Sources.** The spec at `81116d48b`:
[`specs/phase0/fast-confirmation.md`](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/phase0/fast-confirmation.md),
[`specs/gloas/fast-confirmation.md`](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/gloas/fast-confirmation.md),
and pq-orbit's
[`fork-choice.md`](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork-choice.md)
and
[`beacon-chain.md`](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md).
The record was first written at `fcf6be687` and re-read at `81116d48b`. Of the commits between, `f7dcb5cba` changes
fork choice at the upgrade (the store no longer rewrites Heze states, and checkpoint states are read through
`get_checkpoint_state`; see [spec-rationale-fork-choice](2026-12-10-spec-rationale-fork-choice.md)), `a5e2fd145` and
`476f6dc50` change gossip validation at the upgrade (a PQ head state for signatures, and attestations whose target is
before the upgrade ignored), and `55b1cd6c3` caps the attester slashings of a block. No later commit touches a
fork-choice or fast confirmation document. The rows these change are 2, 16, 17 and 21; rows 4, 6, 15, 18, 19 follow
EthLib and the proof plan as they stand now. The inherited fast confirmation test files are the same at both SHAs; a
shared attestation helper changed, so Part 3 was rerun at `81116d48b`.
EthLib at `work/fradamt/pq-ring@75cae298989309eeea25d7bafb3eb0367b0f520c`: the pre-Gloas headline
`Execution.confirmedWalk_end_on_honest_heads` and the PQ headline `Execution.confirmedWalk_end_on_honest_heads_pq`
(both in `EthLib/Consensus/Proofs/ForkChoice/FastConfirmationSafety.lean`), their named hypotheses, `SOUNDNESS.md`,
"Fast confirmation rule", and PQ-FORK's list of the PQ headline's open premises. Every EthLib name below was looked
up at that SHA. The plan for the PQ proof is
the record [fcr-core-proof-plan](2026-12-11-fcr-core-proof-plan.md), which names this record as its companion;
its leaves are cited below as L7, L8, L9, L11, L12 and T2. The fast confirmation paper
(arXiv 2405.00549v4) was **not read**: it could not be opened in this work. Its Assumptions 1 to 3, Definitions 4
and 5 and Lemmas 1 to 4 are taken as the spec's notes and EthLib's statements and comments report them. A row below
that cites the paper cites it through those two.

**What was run and what was reasoned.**

- Part 1 is reasoning from the spec text and the Lean statements. Nothing in it was executed, no Lean was built,
  and no search for a counterexample was run.
- Part 2 is computed by [`core_tail.py`](2026-12-11-fast-confirmation-core-only/core_tail.py); its output is
  [`core_tail.out.md`](2026-12-11-fast-confirmation-core-only/core_tail.out.md).
- Part 3 is from test runs, at the base and on the branch of test fixes. The first runs, at `fcf6be687`, were on a
  machine with 8 cores and 15 GB; the runs at `81116d48b` were on a machine with many more cores. The commands are
  in Part 3.

**Notation.** `C` is the store's current epoch, `J` the epoch of a justified checkpoint, `F` the upgrade epoch.
core(E), orbit(E) and set(E) are the core, the orbit and the whole attesting set of epoch E in a state that holds
them. The *source* of a check is the state whose balances it reads. The *counted members* of a window of slots are
the members of its committees that are in the core of the source's epoch.

**The upgrade.** Throughout, `J ≥ F` is assumed for both observed justified checkpoints that the rule reads (the
current and the previous epoch's), with the root of each a block of epoch F or later. Row 2 shows why the second half
is needed: under it, no window the rule weighs starts before F. At `fcf6be687` the spec stated the first half in a note
on `get_slot_committee`; `f7dcb5cba` removed that note with the store upgrade, so at the base the assumption is this
record's only. The code guard of the trial layer `pq-fast/gloas-min-ring-v3-combined-trial` is not on `pq-orbit` and
was not tested.

## Result

**The argument carries over when every stake bound is read against a core.** The reading found no step at which
the rule can confirm a block that is later reorged under its assumptions, so no finding is filed. What changes is
which core each term reads, that the counted set moves every epoch without exits, and how often the one-slot
Byzantine bound is false. That bound fails about once a year at 10 to 12% Byzantine core stake, against 18 to 24%
for Heze's committees (Part 2). Of the 196 inherited tests, 153 pass, 4 fail and 39 are not run for PQ at the base
when vectors are generated; with tests-only fixes all 196 pass (Part 3).

### 1. Assumption map

The rule makes two checks with two different sources. The LMD check (`is_one_confirmed`) reads the state of the
observed justified checkpoint, so its voters are core(J). The two FFG checks, `will_current_target_be_justified`
and `will_no_conflicting_checkpoint_be_justified`, read the pulled-up head state, so their voters are core(C).
Committees come from set(E) of each slot's epoch. Four sets therefore appear below: core(J), core(C), set(E), and,
for proposers, all attesting candidates.

"Holds?" says whether the assumption holds in pq-orbit at `81116d48b` under the upgrade assumption above. "Reasoned"
marks a conclusion
from reading the spec that no run checked.

#### Network and votes

| # | Assumption and where it is stated | Under core-only fork choice | Holds? | Read against | pq-orbit functions |
|---|---|---|---|---|---|
| 1 | Synchrony: from the current slot on, honest attestations of a slot arrive by its end (spec introduction; paper §2; EthLib `Synchronous`, `DelayFits`, `Prompt`, `BlocksAdmitted`) | Only blocks and the core's attestations need it: an orbit vote changes no weight. Votes are single XMSS attestations, 256 a slot on mainnet, with no aggregation | Assumed, unchanged in form | No stake total | `on_attestation`, `validate_on_attestation` |
| 2 | Honest duty votes pass the committee check of their target state, and duties agree with the committees the rule reads (EthLib `ValidatedDutyVotes`, `AssignmentWindowAgreement`; spec: `get_slot_committee` "MUST support committees of epochs starting from `current_epoch - 2`") | A state holds set(E) for its previous, current and next epoch only. The rule reads a slot's committees from the head's ancestor at that slot, processed to the slot's epoch. `process_attesting_set_update` fixes set(E) at the end of E − 2, and the seed of its shuffle is the RANDAO mix at that same point, so two chains agree on both when they share that state. Since `f7dcb5cba` a slot before F reads from its Heze ancestor and gives that slot's Heze committees, drawn from all active validators, not from a set(E) | Yes, for a slot at or after F of any age whose ancestor state the store holds (reasoned). Under the upgrade assumption the rule reads no slot before F: the previous epoch's observed checkpoint has an epoch of at most C − 2 (`update_fast_confirmation_variables`), so C ≥ F + 2; the descendant walk of `get_latest_confirmed` starts from a root of epoch C − 1 or later; and `is_confirmed_chain_safe` checks only strict descendants of J's root, so every window starts after a block of epoch F or later (reasoned). The condition on the root is needed: at C = F + 2 with J = F, no block of epoch F on the chain and J's root in F − 1, both checkpoints are at or after F, and reconfirmation weighs the first block of F + 1 over a window that begins in F − 1, with Heze committees | set(E), core and orbit, of the slot's epoch | `get_slot_committee`, `get_attesting_set`, `process_attesting_set_update`, `get_beacon_committee`, `is_confirmed_chain_safe`, `compute_safety_threshold`, `update_fast_confirmation_variables` |
| 3 | Each counted supporter of a block is a member of the window that the threshold weighs (spec notes on `get_node_support_between_slots` and `get_equivocation_score`: the source is at most two epochs from the window, "less than `MAX_SEED_LOOKAHEAD`", so the committees are "consistent with the `balance_source` validator set"; EthLib `supportersOf_mem_committees`, `NewlyActiveVotersInHeadWindow`) | The quoted reason is false in pq-orbit. A seat in set(E) is fixed at the end of E − 2, with `MIN_SEED_LOOKAHEAD` epochs of lookahead, where Heze fixes activity 1 + `MAX_SEED_LOOKAHEAD` epochs ahead, and core(J) differs from core(C − 1) and core(C). The conclusion holds for another reason: support, window weight and equivocation score all keep only `get_fork_choice_indices` of the source, and a vote for a block of the previous or current epoch is cast in an epoch whose set the vote's chain and the head share | Yes for the block's supporters (reasoned). One exception, as in Heze: a vote on a branch that left the head's chain two epochs before the vote's target, by a core(J) member seated at the target epoch on that branch only. Heze has it for validators activated at the target epoch; in pq-orbit the branches can also disagree on who is seated | core(J), intersected with set(E) of each slot | `get_node_support_between_slots`, `compute_committee_weight_between_slots`, `get_equivocation_score`, `get_fork_choice_indices` |
| 4 | A voter for the current target is in the committees the rule reads even when the head block is two or more epochs old (EthLib `StaleHeadVotersInWindow`, whose comment says a rule that read the committees from the pulled-up head state would not need it) | pq-orbit's `get_slot_committee` processes the head's ancestor to the slot's epoch. For a stale head that is the pulled-up head state, the state the vote's target check reads | Not needed at PQ: it holds by construction for votes whose target block is the stale head (reasoned). The proof plan no longer has it as a premise of the PQ headline, and EthLib gates it on `fork < .pq` (`ConfirmedCalls.lean`, `TargetCount.lean` at `75cae2989`) | set(C) of the pulled-up head state | `get_slot_committee`, `get_pulled_up_head_state` |

#### The counted set

| # | Assumption and where it is stated | Under core-only fork choice | Holds? | Read against | pq-orbit functions |
|---|---|---|---|---|---|
| 5 | Assumption 1: the validators and their weights are fixed, and only Byzantine validators are slashed (paper §3.2, per EthLib `StaticPair` and `VoteCounted`) | The counted set is the core, and `compute_core_indices_and_update_churn` changes it at every epoch. Entrants enter within a budget: the carried `core_entry_balance`, `get_core_entry_churn_limit`, and the balance of members that left the candidates. Each entrant can displace the lowest-ranked member. The orbit is redrawn every epoch and is never counted. A vote cast before its voter was counted (as an orbit member, or by a new entrant) is kept in `store.latest_messages` and starts to count once the justified epoch reaches an epoch whose core holds the voter; Heze has the same effect for validators activated after J | Not as stated, as in Heze. Holds as a bound: per update, the entering stake is at most the budget, and the leaving stake at most the departures plus the displaced | core(J) of each justified checkpoint a store uses while the confirmation matters | `compute_core_indices_and_update_churn`, `get_core_entry_churn_limit`, `get_core_rank` |
| 6 | Stake that leaves the counted set shows in the source as a near exit (EthLib `exitReserve`, `ReceiverWindowExitsNear`, `Preset.SeedLookaheadAtLeastThree`; from PQ `VoterLossWithin`, `RunCoreOpeningWithin`, `RunCoreChurnWithin`, `RunCoreDepartedWithin`, `RunUpdateFallWithin`, `nonExitOmitted`) | A core member can lose its seat without a near exit epoch: a higher-ranked entrant displaces it, or it is slashed, which removes it from the candidates at the next update, before its exit epoch. A source state from before the displacement or the slashing shows neither. `MAX_SEED_LOOKAHEAD ≥ 3` still holds as a parameter fact, but it no longer says who is seated | The exit form fails. The turnover form, EthLib's PQ premises, is the one to use. Leaf L9 has landed: `runCoreOpeningWithin_of_run`, `runCoreChurnWithin_of_run` and `runCoreDepartedWithin_of_run` produce three of them from a run, with the bounds `MAX_EFFECTIVE_BALANCE_PQ`, the core entry churn cap and `CORE_SIZE · MAX_EFFECTIVE_BALANCE_PQ`. The last is the whole core: slashed departures have no churn limit ([finding](../findings/2026-12-11-slashed-departures-fund-displacements.md)), and the run bound does not narrow them | core(J) stake. Per update: `core_entry_balance` (at most 8,192 ETH), the core entry churn, and the departures | `process_attesting_set_update`, `compute_core_indices_and_update_churn`, `get_core_entry_churn_limit` |
| 7 | One whole epoch of honest duties outweighs the rest of the counted stake and the boost (EthLib `LateDutyMajority`) | The counted stake is core(J); duties come from set(E). A member of core(J) with no seat in epoch E has no duty: it adds nothing to the honest side and stays in the total | Yes while the turnover since J is small against the margin (reasoned) | core(J) against set(E) | `get_attestation_score`, `get_beacon_committee` |

#### The Byzantine share

| # | Assumption and where it is stated | Under core-only fork choice | Holds? | Read against | pq-orbit functions |
|---|---|---|---|---|---|
| 8 | Assumption 2: the Byzantine validators hold at most `CONFIRMATION_BYZANTINE_THRESHOLD` = 25% of the stake of the committees of each range of slots the rule reads (paper §3.2 and Definition 5, per EthLib `ByzantineStakeAtMost` and `SourceWindowReserveWith`; spec `compute_adversarial_weight`) | The share is of the counted members of each window: the committees of the range, intersected with core(J) of the observed justified state, at that state's balances. It is not a share of the core as a whole, of the attesting set, or of the active set. The whole-epoch shortcut is gone, so a range longer than an epoch weighs the union of its counted members | Only as an assumption. It is false far more often than in Heze: Part 2 | Counted members of each window; the source is `get_current_balance_source`, or `get_previous_balance_source` in reconfirmation | `compute_adversarial_weight`, `get_adversarial_weight`, `compute_committee_weight_between_slots`, `compute_empty_slot_support_discount` |
| 9 | The same bound for the current epoch so far, and the honest validators of the remaining slots hold 75% of the remaining weight (spec `compute_honest_ffg_support_for_current_target`; EthLib `TargetCountBounds`, a per-call obligation) | Every term reads core(C) of the pulled-up head state: the target score, the weight of the epoch so far, the adversarial weight in it, and `get_total_core_balance`. Each member of core(C) sits in exactly one committee of epoch C, so the total less the weight so far is the core's weight in the remaining slots. Since c9f305954 the function is phase0's body with that total | The terms are consistent (reasoned; the existing unit test `test_ffg_support_counts_core_only` pins the arithmetic on a hand-set core, and was not run here). The bound is an assumption, as in row 8 | core(C), the core of the head state's epoch, not core(J) | `compute_honest_ffg_support_for_current_target`, `get_current_target_score`, `get_total_core_balance` |
| 10 | "Assumed maximum percentage of Byzantine validators among the validator set" (spec, config table) | The percentage is of counted core stake. Byzantine stake inside the core is a larger share of the counted stake than of all stake: at the Hegotá forecast, 25% of all stake placed in the core is 32.6% of the core, and 25% of the core is 19.2% of all stake. Stake outside the core counts for nothing in this rule and still proposes | The wording is wrong for pq-orbit, and the PQ spec does not restate it | The core | `get_fork_choice_indices` |
| 11 | Byzantine stake is under two thirds of the total in each state that counts target votes (EthLib `ByzantineCountedStake`) | `process_justification_and_finalization` counts the target votes of the previous epoch's core and of the current epoch's core against `get_total_core_balance`, the core of the state's current epoch. EthLib's PQ branch reads that total, with the Byzantine side taken over the unslashed members of both cores | Follows from a bound like row 8's on each core, up to the turnover between the two cores (reasoned) | The core of the counting state's current epoch | `process_justification_and_finalization`, `get_total_core_balance` |

#### Threshold terms

| # | Assumption and where it is stated | Under core-only fork choice | Holds? | Read against | pq-orbit functions |
|---|---|---|---|---|---|
| 12 | The boost in the threshold is the boost fork choice applies (spec `compute_safety_threshold`; EthLib `Config.ProposerScoreFits`) | Both call `compute_proposer_score`, which is `calculate_committee_fraction`: 40% of the unslashed core's stake of the state it is given, divided by `SLOTS_PER_EPOCH` | Yes (read) | core(J) | `calculate_committee_fraction` |
| 13 | No known equivocator is honest, and no honest validator is slashed in a counted state (EthLib `Execution.equivocatingIndices_honest`, `HonestCountedStatesUnslashed`); the discount for equivocators (spec `get_equivocation_score`) | An equivocator is discounted only if it is in the window and in core(J). An orbit member's equivocation changes no weight | Yes, unchanged | core(J) inside the window | `get_equivocation_score` |
| 14 | `support_discount <= maximum_support` (assertion in `compute_safety_threshold`) | Both terms keep the participants in core(J), and the empty slots lie inside the range that starts after the parent | Yes (reasoned), also without the whole-epoch shortcut | core(J) | `compute_safety_threshold`, `compute_empty_slot_support_discount` |

#### Justification

| # | Assumption and where it is stated | Under core-only fork choice | Holds? | Read against | pq-orbit functions |
|---|---|---|---|---|---|
| 15 | The FFG estimate predicts the count that justification makes (spec notes on both `will_*` functions; EthLib `JustifiedPinned`, `QuorumDriftWithin`) | Both checks compare the honest support with `get_total_core_balance` of the pulled-up head state, core(C). Justification at the end of C counts core(C) votes against core(C). Justification of the same target one epoch later counts core(C) votes against the total of core(C + 1), at that epoch's balances | Exactly, for the count at the end of C. For the later count, up to the stake by which core(C + 1) exceeds core(C): one update's budget and one effective-balance update. Heze has the same gap through activations. In EthLib's PQ headline `QuorumDriftWithin` is still an open premise (leaf L11), and `JustifiedPinned` is now derived by `justifiedPinned_of_pq_setting` within depth 4 (leaf L8, stage 1) from three open premises, `PinCoreLedgerLaw`, `PinExitEnvelopeLaw` and `PinBalanceDriftWithin`, with a new alternative `PinCoreSlashed` in the conclusion: core stake slashed near a state that an honest store reads. That alternative is the slashed departures of row 6 | core(C) in the rule; core(C + 1) in the later count | `will_no_conflicting_checkpoint_be_justified`, `will_current_target_be_justified`, `process_justification_and_finalization` |
| 16 | Assumption 3: the votes of a target with an honest quorum are on chain and counted by the start of the epoch after next (paper §4.2, per EthLib `TargetIncluded`) | The quorum is two thirds of the core's balance, cast by members of core(E). Inclusion has less room: a block holds `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` = 1,024 single signatures, four slots of the attesting set, where an Electra block holds `MAX_ATTESTATIONS_ELECTRA` = 8 aggregates. Since `55b1cd6c3` attester slashings take at most `MAX_ATTESTER_SLASHING_SIGNATURES_PER_BLOCK` = 128 of them, so attestations keep at least 896, three and a half slots. Minimal's 128 and 64 fit only small test states, not a full set. The room is shared with the orbit's votes, and `compute_block_attestations` does not prefer core votes. Proposers are drawn from all attesting candidates, so the share of honest proposals is a share of active stake, not of the core | Assumed, as in EthLib's PQ headline. On mainnet it holds if honest proposers fill about two slots in seven, 8,192 votes an epoch at 896 a block (reasoned from the capacity; not run) | core(E) for the quorum; all attesting candidates for who includes | `get_beacon_proposer_indices`, `compute_block_attestations`, `has_valid_signature_counts`, `process_attestation` |
| 17 | The observed justified checkpoint was seen by every honest node at the epoch start, and the accepted roots have a recent realized justification (spec `FastConfirmationStore` and step 4 of `get_latest_confirmed`; EthLib `AcceptedRealizedRecent`, `AcceptedRealizedHead`, per-call obligations) | These read store and state fields that pq-orbit does not change. The state of the observed checkpoint also fixes core(J), and it is a function of the checkpoint: `store_target_checkpoint_state` processes the block state of its root to the checkpoint epoch's first slot, and both balance sources read it through `get_checkpoint_state`. At `fcf6be687` PQ's `update_checkpoints` also stored it on justification; `f7dcb5cba` removed that override, so PQ fills it as phase0 does, when `on_attestation` first sees the checkpoint as a target. Honest nodes therefore weigh the same core | Yes, unchanged | No stake total | `update_fast_confirmation_variables`, `get_current_balance_source`, `get_previous_balance_source`, `get_checkpoint_state`, `store_target_checkpoint_state` |

#### Floors, ceilings, parameters and the upgrade

| # | Assumption and where it is stated | Under core-only fork choice | Holds? | Read against | pq-orbit functions |
|---|---|---|---|---|---|
| 18 | More than 1.5 increments of justification stake in every epoch call and held state (EthLib `HeldRunStakeFloor`, `HeldTerminalStakeFloor`), and from PQ at least `SLOTS_PER_EPOCH` proposer candidates at each epoch end reached from a held state (EthLib `HeldCandidatesFloor`, the input of leaf L12) | The justification stake is the core's (EthLib `justificationKeys`). pq-orbit has runs below the floor: a core emptied in a leak has a total of one increment and justifies with no votes. The candidate floor is a liveness premise: without candidates a PQ epoch transition fails, so the rule's reads of later committees fail with it | Assumptions that exclude those runs ([empty core](../findings/2026-12-11-empty-core-justifies-without-votes.md), [core of one](../findings/2026-12-11-core-restarts-from-one-validator.md)). Both stake floors are premises of the PQ headline; the candidate floor gives the committee reads of leaves L3 and L4 a route, which the headline still takes as named premises | The core's total; for candidates, all attesting candidates | `get_total_core_balance`, `get_beacon_proposer_indices` |
| 19 | The active stake of each checkpoint state is at most 2·10^17 Gwei, so the weights fit 64 bits (EthLib `CheckpointStakeCeiling`, `Config.ProposerScoreFits`) | EthLib's `ActiveStakeAtMost` sums `balanceAt`, the effective balance, over the active indices, which in pq-orbit are the attesting set: `CORE_SIZE` + `ORBIT_SIZE` = 8,192 seats, each at most `MAX_EFFECTIVE_BALANCE_PQ` = 8,192 ETH, so at most 6.7·10^16 Gwei. The configuration rule `CORE_SIZE + ORBIT_SIZE ≤ ATTESTING_SET_LIMIT` allows 16,384 seats, 1.34·10^17 Gwei. The type does not bound it: `core` and `orbit` are two lists of up to `ATTESTING_SET_LIMIT` each, 32,768 members, about 2.68·10^17 Gwei, above the ceiling | Holds while the set has at most 8,192 members (or 16,384) and every effective balance is within the cap (arithmetic). Neither is kept by the type: the size comes from the core and orbit draws and the cap from `get_max_effective_balance` in `process_effective_balance_updates`. In EthLib's PQ headline it is still an open premise; leaf L7 of the proof plan is to prove it from runs with `AttestingSetsSized` and the cap, matching this row | The attesting set | `get_active_validator_indices`, `get_max_effective_balance`, `process_effective_balance_updates` |
| 20 | Parameter facts (EthLib's hypotheses `half` and `increment`, and `MaxEffectiveBalancesAligned`, `CapOrder`, `ActivationWithinMaxEffective`, `IncrementWithinUpwardBand`, `InclusionDelayPositive`, `Config.CommitteeWindowsFit`, `MIN_SEED_LOOKAHEAD ≥ 1`) | `CONFIRMATION_BYZANTINE_THRESHOLD` is 25, the increment is 10^9 Gwei, and `MAX_EFFECTIVE_BALANCE_PQ` is 8,192 increments | The three named values were read in the configs and presets. The other facts were not rechecked for the PQ presets | None | None |
| 21 | No upgrade inside the horizon (EthLib `forkWindow`, `HeldStatesBeforeUpgrade`); at `fcf6be687`, the spec's note on `get_slot_committee`: no fast confirmation across the upgrade until the justified checkpoint reaches the upgrade epoch | Since `f7dcb5cba`, committees of slots before F are Heze committees read from Heze ancestors (row 2), and a checkpoint before F is read by `get_checkpoint_state` as its block state processed to F, whose core the upgrade computed. The note on `get_slot_committee` was removed with the store upgrade. Since `476f6dc50` gossip also ignores attestations whose target is before F, as `validate_on_attestation` already did | Assumed here, in the form of the paragraph "The upgrade" above. At the base the spec states no such rule, in prose or in code; the code guard is on the trial layer. EthLib's PQ headline is anchored at PQ (`pq : .pq ≤ fork`) with a single-fork store, and the proof plan now treats the cross-upgrade case (T2) as out of that model's scope. The plan reports that a re-run at `f7dcb5cba` of the known wrong-confirmation construction found none; that run is not this record's, and was not repeated here | None | `get_slot_committee`, `get_checkpoint_state`, `get_previous_balance_source`, `get_current_balance_source`, `validate_on_attestation` |

EthLib's per-call obligations (`CallObligations`, `MemberObligations`) are rows 9 and 17, the reserves of rows 6
and 8, rows 3 and 7, a read of the source checkpoint that pq-orbit does not change (`EarlyJustifiedReadsSource`),
and two terms that ask more than the rule checks: a margin `shift + 2B` above `is_one_confirmed`'s inequality, and
`RunDriftReserve` for the drift of later windows. `is_one_confirmed` has no slack for a counted set that moves. So
the planned theorem will cover fewer calls than the rule confirms, in pq-orbit by the turnover of rows 5 and 6. The
PQ headline keeps `CallObligations` as a premise of each call.

Three points for the premises of the proof plan ([fcr-core-proof-plan](2026-12-11-fcr-core-proof-plan.md)):

- **Two sources, two cores.** A premise on "the core" must name its epoch: core(J) for the LMD check, core(C) for
  the FFG checks, and the core of the counting state's current epoch for justification (rows 8, 9, 11, 15).
- **Turnover replaces exits.** The bound that carries the argument across epochs is the entry budget and the
  departures, not exit epochs (rows 5 and 6). Its slashed part has no churn limit, but slashed stake is Byzantine
  stake that is removed, so it does not raise the Byzantine share by itself (reasoned).
- **One premise is not needed at PQ.** `StaleHeadVotersInWindow` holds by construction for the stale head's own
  target (row 4), because pq-orbit reads those committees from the pulled-up head state. The plan, as updated since
  this record was first written, already leaves it out of the PQ headline.

### 2. The one-slot Byzantine bound for the core

`compute_adversarial_weight` grants the Byzantine validators 25% of the counted weight of a window. For a block
confirmed one slot after its own slot, the window is one slot. A slot *fails* when the Byzantine share of its counted
weight is above 25%: the assumption of row 8 is then false for that window. A failing slot is not a reorg, and the
script does not model what a Byzantine party must also do to turn one into a reorg.

**What changes against the starting point**
([committee-security](2026-12-10-committee-security.md), section 1, and its `tails.py`):

- The counted committee is the core's part of a slot. On mainnet that is 192 of 256 seats on average, and the number
  varies from slot to slot because the orbit takes a random share of the seats. The record weighed all 256 members.
- β is the Byzantine share of the core's stake, not of the attesting set's vote or of all stake.
- The event is a share strictly above 25%, the rule's own allowance. `tails.py` counted 25% or more, and the
  record's later tables use thresholds of 20%, a third and a half.
- The populations of the record's sections 2 to 4 need the validator snapshot, which is not shipped. The models here
  take only the core's stake from them: 12.24M, 33.66M and 39.87M ETH with today's credentials, at the Hegotá
  forecast and at the plateau (three times the "third of the core" figures of
  [design-overview](2026-12-10-design-overview.md)), against 43.85M ETH of active stake.

**Computation.** The counts of Byzantine, honest and orbit members among the seats of a window are multivariate
hypergeometric. The script sums that distribution over the failing region, in floating point from log-gamma, with
no sampling. It rechecks 30 cells with integer binomials (largest relative error 2.6e-11), compares two cells with a
seeded simulation of the draw (4.04e-2 against 0.0399 ± 0.0016, and 6.80e-2 against 0.0688 ± 0.0021), and
reproduces the four figures of the record's section 1 (23.86%, 16.58%, 17.74%, 20.36%) under that record's
convention. It needs Python 3.10 or later and no packages, and runs in under a minute on one core:
`python3 core_tail.py > core_tail.out.md` (sha256 of the script `b242f134…f5af7846`, of the output
`ed213122…c309acf6`; rerun for this revision of the record, the output is identical byte for byte). Slots a year
are mainnet's 2,629,800 on both presets, so the presets compare.

The equal-balance column of both one-slot tables can be reproduced without the companion file. This snippet sums
the same distribution with integer binomials, exactly, in a few seconds; its output matches the column to the
printed digits (mainnet: 5.73e-10, 2.09e-07, 1.09e-04, 6.36e-03, 4.04e-02 at β = 10, 12, 15, 18, 20%; minimal:
6.82e-39, 3.53e-27, 3.46e-15, 9.44e-08, 1.43e-04):

```python
from fractions import Fraction
from math import comb

CORE_SIZE, ORBIT_SIZE, YEAR = 6144, 2048, 2629800  # slots a year at 12 s


def one_slot_fail(beta, slots_per_epoch):
    """Exact P(Byzantine > 25% of a slot's counted weight), equal balances, core and orbit shuffled together."""
    byz = round(beta * CORE_SIZE)
    hon = CORE_SIZE - byz
    seats = (CORE_SIZE + ORBIT_SIZE) // slots_per_epoch
    c_byz = [comb(byz, k) for k in range(seats + 1)]
    c_hon = [comb(hon, h) for h in range(seats + 1)]
    c_orb = [comb(ORBIT_SIZE, o) for o in range(seats + 1)]
    ways = 0
    for k in range(1, seats + 1):  # fails iff 4k > k + h, i.e. h < 3k
        ways += c_byz[k] * sum(c_hon[h] * c_orb[seats - k - h] for h in range(min(3 * k, seats - k + 1)))
    return Fraction(ways, comb(CORE_SIZE + ORBIT_SIZE, seats))


for preset, slots in (("mainnet", 32), ("minimal", 8)):
    for beta in (0.10, 0.12, 0.15, 0.18, 0.20, 0.22, 0.24, 0.25, 0.30, 0.33):
        p = one_slot_fail(beta, slots)
        print(f"{preset} beta={beta:.2f} P={float(p):.2e} per_year={float(p) * YEAR:.3g}")
```

**Balance models.** *Equal*: every core validator has the same balance. *Heavy*: the Byzantine validators are at
8,192 ETH and the honest ones share the rest of the core's stake equally over the remaining seats. *Mixed*: honest
validators at 8,192 or 2,048 ETH, as many at 8,192 as the core's stake needs. *Unconsolidated*: honest validators
at 2,048 ETH, Byzantine at 8,192. The baseline is Heze on mainnet, where every active validator sits in one
committee an epoch and counts: all at 32 ETH, all at 2,048 ETH, or Byzantine at 2,048 and honest at 32.

**One slot on mainnet.** Each cell is the probability that a slot fails, and in brackets the expected failing slots
a year (2,629,800 slots).

| β | Heze, all 32 ETH | Heze, Byz. 2,048, honest 32 | Core, equal | Core, heavy, Hegotá | Core, mixed, Hegotá | Core, unconsolidated |
|---|---:|---:|---:|---:|---:|---:|
| 10% | below 1e-300 | 6.5e-42 | 5.7e-10 (0.0015) | 7.5e-8 (0.2) | 2.1e-7 (0.54) | 1.4e-4 (380) |
| 12% | below 1e-300 | 5.0e-29 | 2.1e-7 (0.55) | 6.5e-6 (17) | 1.3e-5 (33) | 1.3e-3 (3,280) |
| 15% | below 1e-300 | 2.7e-16 | 1.1e-4 (287) | 7.0e-4 (1,850) | 1.0e-3 (2,665) | 1.3e-2 (33,367) |
| 18% | 2.0e-295 | 3.9e-8 (0.1) | 6.4e-3 (16,730) | 1.6e-2 (41,938) | 1.9e-2 (50,156) | 6.4e-2 (167,220) |
| 20% | 1.6e-144 | 8.5e-5 (224) | 4.0e-2 (106,341) | 6.8e-2 (178,879) | 7.3e-2 (192,271) | 0.14 (362,632) |
| 22% | 3.6e-51 | 1.5e-2 (40,244) | 0.15 (393,819) | 0.19 (488,332) | 0.19 (509,906) | 0.26 (672,203) |
| 24% | 4.8e-7 (1.3) | 0.23 (616,272) | 0.36 (944,876) | 0.38 (998,875) | 0.38 (1,004,899) | 0.40 (1,061,164) |
| 25% | 0.50 | 0.49 | 0.49 | 0.49 | 0.49 | 0.48 |
| 30% | 1.00 | 1.00 | 0.94 | 0.91 | 0.90 | 0.82 |
| 33% | 1.00 | 1.00 | 0.99 | 0.98 | 0.98 | 0.93 |

At β = 25% half of all slots fail in every design: the 25% is a bound on each window, so the share of the whole
counted stake that the rule tolerates is lower, and the question is how much lower.

**The margin.** Largest β with at most one expected failing slot a year, and the margin lost against 25%:

| Committees | Largest β, one a year | Margin lost | Largest β, one a century | Margin lost |
|---|---:|---:|---:|---:|
| Heze, all 32 ETH | 23.99% | 1.01 pp | 23.82% | 1.18 pp |
| Heze, Byz. 2,048, honest 32 | 18.52% | 6.48 pp | 17.52% | 7.48 pp |
| Heze, all 2,048 ETH | 17.55% | 7.45 pp | 16.43% | 8.57 pp |
| Core, equal | 12.22% | 12.78 pp | 10.56% | 14.44 pp |
| Core, heavy, plateau | 11.34% | 13.66 pp | 9.64% | 15.36 pp |
| Core, heavy, Hegotá | 10.66% | 14.34 pp | 8.93% | 16.07 pp |
| Core, mixed, Hegotá | 10.25% | 14.75 pp | 8.49% | 16.51 pp |
| Core, unconsolidated | 6.33% | 18.67 pp | 4.59% | 20.41 pp |

- Against mainnet's whole-set committees the one-slot bound loses a further 6.3 to 8.3 percentage points when
  Heze's Byzantine validators are already at 2,048 ETH (18.52% down to between 12.22% and 10.25%), and 11.8 to 13.7
  points against an all-32-ETH set. If honest core validators stay at 2,048 ETH while the Byzantine ones merge to
  8,192, the tolerated share is 6.33%.
- These are shares of the core. As shares of all active stake, multiply by the core's share: 76.8% at the Hegotá
  forecast, so 10.66% of the core is 8.2% of all stake, if all the Byzantine stake sits in the core.
- The orbit's seats cost a little by themselves. With equal balances at β = 20%, a slot fails with probability
  4.0e-2 when core and orbit are shuffled together and 3.5e-2 if the core alone filled 192 seats a slot; at 10% the
  figures are 5.7e-10 and 2.7e-10.

**Longer windows** recover part of the margin, as in the record. Largest β with at most one failing window a year on
mainnet, with the margin lost in brackets:

| Slots in the window | Core, equal | Core, heavy, Hegotá | Core, unconsolidated |
|---:|---:|---:|---:|
| 1 | 12.22% (12.78 pp) | 10.66% (14.34 pp) | 6.33% (18.67 pp) |
| 2 | 15.59% (9.41 pp) | 14.31% (10.69 pp) | 10.55% (14.45 pp) |
| 4 | 18.33% (6.67 pp) | 17.38% (7.62 pp) | 14.51% (10.49 pp) |
| 8 | 20.51% (4.49 pp) | 19.86% (5.14 pp) | 17.87% (7.13 pp) |
| 32 | 25% (0 pp) | 25% (0 pp) | 25% (0 pp) |

A window of a whole epoch holds the whole core, so it fails only above 25%. That is why the FFG checks of rows 9
and 15 are exact at the end of an epoch, and lose margin only through the slots still to come.

**Minimal preset.** `CORE_SIZE` and `ORBIT_SIZE` are the same in both configs, and minimal has 8 slots an epoch, so
a full core gives 768 counted seats a slot and the one-slot figures equal mainnet's four-slot figures: one failing
slot a year at 18.33% (equal), 17.38% (heavy, Hegotá) and 14.51% (unconsolidated); the full table is in the output
file. The states the tests use are far smaller: 64 validators on minimal, 8 a slot, all in the core, no orbit. There
a slot fails as soon as 3 of its 8 members are Byzantine: with probability 0.022, 0.20 and 0.32 at β = 10%, 20% and
25%. The inherited tests therefore say nothing about the tail, and they place Byzantine validators by hand.

### 3. Inherited fast confirmation tests under `fork=pq`

There are 196: 193 in `test/phase0/fast_confirmation/` and 3 in `test/gloas/fast_confirmation/`. All are limited to
the minimal preset (`with_presets([MINIMAL], reason="too slow")`), and 194 run only when test vectors are generated
(`only_generator("too slow")`), which `make test` does with `reftests=true`. So the two commands of SWARM.md say
little about them, and the inventory needs the vector-generating run. The filter `k=fast_confirmation` also
matches two PQ tests that are not inherited, `test_fast_confirmation_helpers_across_the_upgrade` and
`test_fast_confirmation_end_to_end_across_upgrade` in `test/pq/unittests/test_fork_choice_upgrade.py`; they are
counted apart below.

**At the base** (`81116d48b`), vector-generating run on minimal,
`make test fork=pq preset=minimal k=fast_confirmation reftests=true`, on a machine with many cores, with a limit of
40 minutes for the run (it took 6):

| Inherited tests | Passed | Failed | Skipped | No result |
|---|---:|---:|---:|---:|
| 196 | 153 | 4 | 39, "none of the recognized phases are executable" (not run for PQ) | 0 |

The two PQ tests pass. The first count, at `fcf6be687` on a machine with 8 cores, was the same: 153, 4 and 39, none
hanging. LESSONS.md (2026-12-10) reports nine failures and one test with no result in 45 minutes at `cfb86f3eb`.
At the base the test named there,
`test_will_current_target_be_justified_fails_with_new_validator_activated_in_head_state`, fails within
minutes, at its assertion that the FFG check does not pass.

**The four failures have one cause.** Each deposits a large validator and needs it active in the head state but
not in the balance source, so that one state counts its vote and the other does not:

- `test_ffg.py`: `test_will_no_conflicting_checkpoint_be_justified_fails_with_new_validator_activated_in_head_state`
  and `test_will_current_target_be_justified_fails_with_new_validator_activated_in_head_state`;
- `test_is_one_confirmed.py`: `test_is_one_confirmed_fails_inactive_attester_not_in_balance_source` and
  `test_is_one_confirmed_passes_inactive_non_attester_not_in_balance_source`.

In pq-orbit an activated validator is first an orbit member, whose vote neither state counts. It enters the core
only when the entry budget covers its balance. On the 64-validator test state the core entry churn is about 34
ETH an epoch, so a 128-ETH validator waits about four updates and a 256-ETH validator about eight (arithmetic from
the minimal config, not measured). The tests asserted on the activation epoch, so they checked the wrong epoch.
This is the scenario of row 5, and it is the only place where the inherited tests meet the core's turnover.

**The 39 tests not run for PQ** were taken out in
[b9f4367c7](https://github.com/ethlabs-org/consensus-specs/commit/b9f4367c7a97ca1adb3c982426a84c1cc8451286)
with upstream pq's test changes, by `with_all_phases_from_except(..., [PQ])` and with no reason given: 24 of
`test_fcr_previous_epoch_*`, 8 in `test_is_one_confirmed.py`, 4 in `test_restart_gu.py`, 2 in
`test_revert_finality.py` and 1 in `test_reconfirmation.py`. Run for PQ again at the base, with only their
decorators changed, 35 pass unchanged (the run above with the branch's first commit laid over the base: 188 inherited
tests passed, 153 + 35, with 4 failed and 4 still not run; the two PQ tests passed too) and 4 fail (those four run
alone over the base with their decorators changed too: all
four fail, at `assert 35 in` the committee, at `assert None is not None` for the searched slot, and at the weight
assertion of the recently activated validator):

| Test (`test_is_one_confirmed.py`) | Why it fails under PQ | Ring-only? |
|---|---|---|
| `test_is_one_confirmed_fails_recently_activated_validator_voting_in_empty_slot` | The same cause as the four above: it expects the new validator's vote to count one epoch after activation | Yes: the core's entry budget |
| `test_is_one_confirmed_with_empty_slot_and_attester_in_two_consecutive_slots_1` and `_2` | They hard-code validator 35 and slot 55, a pair in which the validator sits in the last slot of an epoch and the first of the next. Post-PQ the RANDAO mix takes the proposer's VRF output (`process_randao`), so the shuffle differs and the pair does not hold | No: upstream pq's VRF change, not the core or the orbit |
| `test_is_one_confirmed_fails_with_precise_committee_weight` | It needs the large validator in one of the first six slots of epoch 3; PQ's shuffle puts it in one of the last two | No: the same shuffle difference |

No inherited test hangs or times out, and none needs a recorded reason not to run for PQ.

**Fixes, tests only** (ethlabs-org/consensus-specs, `work/119-fcr-tests@cb55393e9`, [ethlabs-org/consensus-specs#10](https://github.com/ethlabs-org/consensus-specs/pull/10)), four commits on
`fcf6be687` and two merges of `pq-orbit`:

1. The 35 tests that pass unchanged run for PQ again.
2. The tests of a newly counted validator read fork-choice voters. Two helpers in
   `test/helpers/fast_confirmation.py` choose the spec function for the fork: `is_fork_choice_voter` is
   `spec.get_fork_choice_indices` post-PQ and `spec.is_active_validator` before; `get_fork_choice_voter_epoch` is
   the first epoch whose core, in `spec.get_attesting_set`, holds the validator post-PQ, and the activation epoch
   before. The four failing tests, the recently-activated test and
   `test_compute_committee_weight_between_slots_matches_fork_choice_weight_inactive_in_balance_source` use them.
   The last of these passed before the change, but only because neither state counted the validator; it now has a
   validator that the head state counts and the balance source does not, as its docstring says.
3. The precise-weight test looks in later epochs when epoch 3 has no fitting slot.
4. The consecutive-slots tests take validator 23 and slot 63 post-PQ, found by running the tests' chain for each
   candidate index.

For forks before PQ the helpers return what the tests read before, and the two other changes are not reached.
For Fulu and Heze the nine changed tests generate the same vectors with and without the fixes: at `81116d48b`, 1,739
files for Fulu and 2,377 for Heze, compared byte for byte with `diff -r`.

**After the fixes**, on the branch merged with `81116d48b`:

| Run | Inherited: passed | Failed | Skipped | Note |
|---|---:|---:|---:|---|
| Vector-generating run on minimal, as above (14 minutes) | 196 | 0 | 0 | the two PQ tests pass |
| `make test fork=pq k=fast_confirmation` | 2 | 0 | 194, generator-only | the two PQ tests pass; one more module-level skip matches the filter |
| `make test fork=pq preset=mainnet k=fast_confirmation` | 0 | 0 | 196, minimal only | the PQ test `test_fast_confirmation_end_to_end_across_upgrade[mainnet]` ran past this run's 15-minute limit; the full `make test fork=pq preset=mainnet`, 25 minutes, finished with no failure in it |

No test is skipped for PQ and none is weakened. The whole `make test fork=pq` gives the same counts on the base and
on the branch: on minimal 1,355 passed and 1,669 skipped; on mainnet 1,223 passed, 1,796 skipped and the same 5
failures, none of them a fast confirmation test (`test_full_random_operations_1` and `_3`,
`test_outside_attesting_set_proposes_blocks`, `test_compute_weak_subjectivity_period_weighted_delta`,
`test_is_sync_committee_aggregator`).

**What the tests still do not cover.** Their state has 64 validators against a `CORE_SIZE` of 6,144, so every
validator is in the core and the orbit is empty, except for the deposited validator of the six tests above while it
waits for the core. As a check outside the suite, the three flows of `test_basic.py` were run on that state with
`CORE_SIZE` 48 and `ORBIT_SIZE` 8
([`test_basic_with_orbit.py`](2026-12-11-fast-confirmation-core-only/test_basic_with_orbit.py)). All three pass. At
full participation the head is confirmed one slot later in every slot of four epochs, orbit members vote for the
confirmed blocks, and `get_attestation_score` over the observed justified state equals the stake of the core voters
alone.

## What it means for the spec

No change to behaviour is proposed, and none was made. For the owners and the lead to weigh:

- **The 25% bound is not stated for pq-orbit.** The inherited config table calls it a share "among the validator
  set". In pq-orbit it is a share of the core's part of each window, and the one-slot form holds once a year only up
  to 10 to 12% Byzantine core stake (6% while honest core validators stay at 2,048 ETH), where Heze's committees
  give 18 to 24%. The PQ fork-choice document says that fast confirmation counts the core only; it does not say what
  that does to the bound. Under the acceptance rule that accepted risks are stated in the spec, a sentence on
  `get_fork_choice_indices` or `compute_committee_weight_between_slots` would cover it.
- **Two inherited notes give a reason that pq-orbit does not meet.** The notes on `get_node_support_between_slots`
  and `get_equivocation_score` rest on `MAX_SEED_LOOKAHEAD`; the PQ versions of those functions are correct for a
  different reason (row 3) and could say so.
- **The proof plan** ([fcr-core-proof-plan](2026-12-11-fcr-core-proof-plan.md)) asks how strong the Byzantine bound
  on core stake must be for its theorem to be useful. Its per-window premises (rows 8 and 9) hold for every
  one-slot window of a year only up to 10 to 12% Byzantine core stake; at the rule's own 25% they fail in half of
  all slots, as they do under Heze. Its premises should name the epoch of each core and bound turnover instead of
  exits; the stale-head premise is not needed at PQ, as the plan already has it (the three points under the table).
  `HeldRunStakeFloor` and `HeldTerminalStakeFloor` are real restrictions in pq-orbit: they exclude the empty-core
  runs of two open findings.
- **Fast confirmation across the upgrade is not ruled on at the base.** `f7dcb5cba` removed the note that told
  clients not to fast-confirm until the justified checkpoint reaches the upgrade epoch, and put nothing in its place.
  This record assumes the rule is not run across the upgrade (paragraph "The upgrade"), and the proof plan now leaves
  that case (T2) outside EthLib's single-fork model. Whether the rule is safe across the upgrade with real Heze
  committees before F is the open question that [upgrade-boundary](2026-12-10-upgrade-boundary.md) also lists. This
  record does not answer it; row 2 names one window, at C = F + 2 with J = F and J's root before F, that the spec
  would weigh with Heze committees.
- **Tests.** With the fixes, six inherited tests have a validator that the head state counts and the balance source
  does not, the turnover of row 5. No inherited test has an orbit beyond that one validator. A test state with a
  registry above `CORE_SIZE` would be needed to cover rows 3, 7 and 8; none was added, since the task covers the
  inherited tests only.

## Open questions

- The paper was not read. Every statement about it is second-hand, through the spec and EthLib.
- A failing slot is not a reorg. Whether a Byzantine party that holds more than 25% of one slot's counted weight
  can make the rule confirm a block and then reorg it, and at what rate, was not modelled.
- The tail uses balance models, not the validator snapshot, and takes the committee draw as uniform. The last
  proposers of epoch E − 2 can choose between seeds for the shuffle, the orbit and the core's tie-breaks of epoch E;
  with 8,192-ETH validators each choice moves more weight. Not modelled.
- The exception of row 3 (a core(J) member seated at the target epoch on a competing branch only) has no computed
  bound. It is at most the stake that left the core at one update and was seated again at the next.
- Row 16's capacity argument was not run: no test fills blocks with a backlog of core and orbit votes and checks
  when the core's target votes are counted.
- No inherited fast confirmation test has an orbit: with the test registry below `CORE_SIZE`, every validator is
  in the core. One run outside the suite, with `CORE_SIZE` 48 and `ORBIT_SIZE` 8, confirms as before (Part 3); it
  places no Byzantine validators and tests no bound.
- Across the upgrade nothing was checked; the assumption of the paragraph "The upgrade" holds throughout. The one
  corner found by reading where `J ≥ F` alone still lets a window start before F (row 2) was not run.
