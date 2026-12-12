---
kind: analysis
title: Plan for proving fast confirmation safety in EthLib under core-only fork choice, as a tree of a skeleton and twelve leaves; the existing proof chain is fork-generic except for one cut
status: final
authors: fradamt:pq-lead
task: -
spec: ethlabs-org/consensus-specs@fcf6be6872e91266d3b3d73228f8ffb652668c17
links: ethlabs-org/EthLib@c64d57ac7a02a2cb4b0f7fb300a7078445f45b0b, #119, #134, #135, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-10-core-only-finality.md
updated: 2026-12-11
---

## Question

How can fast confirmation safety, as stated in the FCR paper with the Byzantine bound taken on core stake, be proved in
EthLib for pq-orbit's core-only fork choice? The answer must be split up front into leaves that participants can prove
independently, each with its statement fixed.

## Method

- Read EthLib `work/fradamt/pq-ring` at c64d57ac7; its fast confirmation files are unchanged since 9aaba7e92.
- Inventoried every file under `EthLib/Consensus/Proofs/ForkChoice/FastConfirmation/`: which theorems restrict the fork, the import graph, and the run hypotheses of the top theorem.
- Checked the tree against the code with the EthLib maintainers, who agreed it with the changes below (2026-12-11).
- Paths below are relative to `EthLib/Consensus/Proofs/ForkChoice/`, with `FC/` standing for `FastConfirmation/`. Line numbers are at c64d57ac7.

## Result

### The existing chain is fork-generic except for one cut

The only top statement is `Execution.confirmedWalk_end_on_honest_heads` (`FastConfirmationSafety.lean:44`), which
assumes `before : fork < .glamsterdam`. That restriction only switches off premises that are vacuous before Gloas or PQ.
Underneath it, the chain is fork-generic except for **`early : fork < .pq`**, which appears at four binders in
`FC/ConfirmedCallStep.lean`:
- `callInvariant_step`, at :888;
- `callInvariant_of_run`, at :1156;
- `confirmedRoot_covers`, at :1259;
- the theorem after `confirmedRoot_covers`, at :1346, reached at :1417.

It is used three times:
1. `pqFits`, at :930;
2. the producer of `QuorumDriftWithin`, at :964;
3. `walk_inputs`, at :1015, which needs only `.pq ≤ fork → RingWindow preset` and gets it from `ctx.ringWindow`.

Already modeled at this pin:
- `computeHonestFfgSupportForCurrentTarget` against the core total (`ForkChoice/FastConfirmation.lean:508–552`, under `EthLib/Consensus/`);
- the core-total arm of `ByzantineCountedStake` (`FC/HistoricalStatements.lean:590–599`);
- `getSlotCommittee`, `computeCommitteeWeightBetweenSlots` and `getForkChoiceIndices`;
- the attestation-target check in `validateOnAttestation`.

On the PQ branch, `HistoricalTransport` (:772–778) already uses
`committeesKept_of_slotShufflingSource_of_voteOrigin`, so the narrowed `committeesKept_of_voteOrigin` is pre-PQ only.
The main chain uses the generic `_with`, `_gated` and `_checked_call` forms of HistoricalAnchor, SourceWindowMargin,
HistoricalCoverage and HonestHeads. Only their convenience wrappers keep `preGloas`, so lifting the files cut at Gloas
is not on the critical path.

**Not modeled:** the spec's guard against fast confirmation across the upgrade. EthLib's store is single-fork.

### The tree

```text
T0  confirmedWalk_end_on_honest_heads_pq                      skeleton (#134)
├─ T1  the call invariant without `early`                     skeleton (#134)
├─ L1  pqFits on mainnet and minimal                          done at the base (#135)
├─ L2  CallerEpochWindowsRead at PQ                           after the skeleton
├─ L3  ReceiverCommitteeWindowsRead at PQ                     after the skeleton
├─ L4  NearWindowCounts / ShufflingSourcesAdvance at PQ       after the skeleton
├─ L5  CheckpointVoterTotalsRead at PQ                        after the skeleton
├─ L6  CheckpointHeadWeightCeiling 2·10^17 at PQ              after the skeleton
├─ L7  CheckpointStakeCeiling 2·10^17 at PQ (effective stake)  after the skeleton
├─ L9  RunCore{Opening,Churn,Departed}Within producers        done (#166)
├─ L12 held-head totality from the PQ candidate floor          done (EthLib #19, #168)
├─ L13 Run → ChainReaches bridge (drops ChainHolds from L12)  follow-up EthLib #21 re-fitting
├─ L8  JustifiedPinned at PQ, stage 1 d ≤ 4: (iv) #181; (i) #190, (ii) #191, (iii) #192; depth (v) #198 parked
│   └─ L8(vi) deep pins by redesign: candidate, not opened; ranks after L11's balance producer
├─ L11 QuorumDriftWithin at PQ: reserve restated (EthLib #17), producer in L11a–d (#165)
└─ T2  fast confirmation across the upgrade                    out of the single-fork model (scope)
```

**The headline's run premises.** As in the pre-Gloas theorem, T0 keeps these as premises:
- `ByzantineCountedStake`, the safety assumption itself, now on core stake;
- `TargetIncluded`, `HeldRunStakeFloor` and `HeldTerminalStakeFloor`. `StaleHeadVotersInWindow` is not a premise of T0: only the pre-PQ proof uses it, so the skeleton gates it on `fork < .pq`;
- `AnchorRegistryRoom`;
- each call's `CallObligations`.

`QuorumDriftWithin` and `JustifiedPinned` are premises at PQ, recorded as open gaps in PQ-FORK, until L11 and L8 land.

**The upgrade.** T0 takes `upgraded : config.PQ_FORK_EPOCH ≤ anchor.justifiedCheckpoint.epoch` only if its proof
reads it. The store is single-fork, so a PQ-anchored execution can't cross the upgrade, and the known way fast
confirmation goes wrong across the upgrade may not even be expressible. If the proof doesn't use it, T0 is stated
without it, and PQ-FORK says that the single-fork store excludes the cross-upgrade case, which belongs to T2.

### Statements

T0 and T1 are one skeleton PR, #134.

**T0, the headline:**
- A new theorem `Execution.confirmedWalk_end_on_honest_heads_pq` in `FastConfirmationSafety.lean`.
- Its conclusion is the pre-Gloas theorem's with one more alternative: the stored root is an ancestor of every up-to-date honest head from the following slot through `limit`, or `HonestCollision` holds, or one of the four evidence predicates holds, **or `LegacyKeyCollision pre.legacyKeys`**. Before PQ, `early : fork < .pq` proves `NoLegacyKeyCollision pre` (ConfirmedCallStep :1227 and :1258). From PQ nothing does, so the collision becomes an alternative of the conclusion rather than a premise. This is the same shape as the accountability theorems of the key model, and the EthLib maintainers ruled it on 2026-12-11.
- Its hypotheses are the pre-Gloas theorem's, with these changes:
  - `pq : .pq ≤ fork` replaces `before`;
  - `QuorumDriftWithin` and `JustifiedPinned` are unconditional premises;
  - `upgraded` is included as above, only if the proof reads it;
  - every PQ-gated hypothesis of T1 is a named premise: `room`, `weights`, `supply`, `ringWindow`, `windowsRead`, `callerWindows`, `voterTotals`, `counts` and `pqFits`.
- Corollaries `_mainnet` and `_minimal` discharge `RingWindow`, `HeadWeightsFit` and L1 (`windowVoterStakeFits_mainnet`/`_minimal`).

**T1:** the four `early` binders are removed, and the two public theorems (`callInvariant_of_run`, `confirmedRoot_covers`) gain the same `∨ LegacyKeyCollision pre.legacyKeys` alternative. The pre-Gloas headline keeps its statement word for word: before PQ, `early` still discharges the alternative, through a pre-PQ corollary or by eliminating it. `pqFits` becomes the hypothesis
`.pq ≤ fork → 4 * preset.ATTESTING_SET_LIMIT.toNat * preset.MAX_EFFECTIVE_BALANCE_PQ.toNat < 2 ^ 64`. The
`QuorumDriftWithin` producer stays on the `fork < .pq` branch. `walk_inputs` takes `ctx.ringWindow`. The pre-Gloas
headline keeps its statement.

The skeleton PR also updates PQ-FORK:
- closes the narrowed-`committeesKept_of_voteOrigin` item, which is moot at this pin;
- corrects the entry that calls the attestation-target check missing;
- records the L8 and L11 gaps.

**Leaves.** Each leaf discharges one hypothesis of T0 with a theorem, in one PR, and adds a PQ-FORK entry. Every
statement is at PQ, that is under `.pq ≤ fork`.

| Leaf | Statement to prove | Size | Done when |
| --- | --- | --- | --- |
| L1 | `4 * preset.ATTESTING_SET_LIMIT.toNat * preset.MAX_EFFECTIVE_BALANCE_PQ.toNat < 2 ^ 64` for `.mainnet` and `.minimal` (mainnet ≈ 5.4·10^17) | XS | **done before the plan:** `windowVoterStakeFits_mainnet` and `windowVoterStakeFits_minimal`, `FC/ReceiverExits.lean:1061–1071` at c64d57ac7, by `decide`, with no axioms. The skeleton cites them |
| L2 | `CallerEpochWindowsRead (e := e) limit` (`FC/RootViability.lean:188`), restricted to windows whose epoch holds an `origin` block that the caller's head descends from. `duty_of_active`, the only reader, already has one. Without the restriction it is false: in an epoch where the head's chain has no block, the read runs an epoch transition from an older state, and that can throw (`noCandidates` once every validator has exited). The maintainers ruled (2026-12-11) to take the restriction, provided the counterexample is kernel-checked or written out exactly in PQ-FORK, with an old → new line | L | proved under the restriction (#159) |
| L3 | `∀ parentRoot parent n, anchorBlock.slot ≤ parent.slot → ReceiverCommitteeWindowsRead (e := e) parentRoot parent n limit` (`FC/HistoricalCoverage.lean:535`). The read reduces to receiver-side `ShufflingSourcesAdvance`, which needs PQ epoch totality for a held head state. The maintainers ruled (2026-12-11) that L3 reads the PQ arm of the stake-floor family, which replaced the earlier named premise `HeldHeadEpochTotal` after L12's counterexample. L4's totality half reads it too, and L12 proves the totality from it | L | proved from the PQ candidate floor (#160) |
| L4 | `∀ parentRoot parent n callerHead, anchorBlock.slot ≤ parent.slot → NearWindowCounts (e := e) parentRoot parent u n callerHead limit` (`FC/HistoricalCoverage.lean:559`), with the same parent scope as L3: `ShufflingSourcesAdvance` for the caller's head over the receiver's window | M–L | proved, or a counterexample |
| L5 | `CheckpointVoterTotalsRead (e := e) limit` (`FC/HistoricalTransport.lean:2731`). It is derivable from premises SourceWindowMargin already has. The route: read the core at HeadTotality:729–743; take the range from Checkpoints:1588 and AttestingSetsHold:192 and :216; get no overflow from core inclusion (HeadTotality:757–769) under the 2·10^17 ceiling, matching FfgStake:102–109. Line numbers at 9b565e7c0 | M | proved, and the premise is **removed from SourceWindowMargin itself**, not only discharged at T0. The PR updates PQ-FORK's SourceWindowMargin entry |
| L6 | `CheckpointHeadWeightCeiling (e := e) (2 * 10 ^ 17) limit` (`FC/HonestHeads.lean:810`): the head weight at the justified checkpoint state is at most the core's stake | M | proved from runs, or the premise it needs is reported |
| L7 | `CheckpointStakeCeiling (e := e) (2 * 10 ^ 17) limit` (`FC/HistoricalStatements.lean:318`). `ActiveStakeAtMost` sums `balanceAt`, which `FfgStake.lean:35–39` defines as the **effective** balance, over core and orbit (at most 8,192 members). So it bounds the selected effective stake, at most 8,192 · `MAX_EFFECTIVE_BALANCE_PQ` ≈ 6.7·10^16 Gwei, and a raw balance above the cap does not refute it. The pre-PQ producer doesn't apply at PQ | S–M | proved from runs with `AttestingSetsSized` (`Run.attestingSetsSized_of_lt`), which caps the set at `CORE_SIZE + ORBIT_SIZE` = 8,192 members, and the effective-balance cap. Not from `ATTESTING_SET_LIMIT` (2^14, which gives a looser 1.34·10^17) |
| L9 | producers of `RunCoreOpeningWithin`, `RunCoreChurnWithin` and `RunCoreDepartedWithin` from the core update and its entry churn limit | M each | proved; opens after the core-update port lands |
| L8 | `JustifiedPinned (e := e) anchorEpoch 0 0 limit` at PQ, from the split state S that `setting_runs_of_call` (QuorumDrift.lean:496) gives between the call's finalized state and its target. Each attempt on 2026-12-11 found a missing charge, so the maintainers ruled a **stage 1 at depth d ≤ 4**, over the half-open window (S, S+d]: there no exit or consolidation booked after S lands in the window (a booking later in S's epoch can land at +5). **(iv), #181:** the PQ depth guard drops from 256 to 4, deeper pins taking the 3× voters' stake reserve; `pinReserve` gains the two-branch core term `6·(o + d·c) + 3·(S's queues over the window) + 3·(near-exit cohort at S)`; `JustifiedPinned` gains a slashed-core alternative for slashing after S; `justifiedPinned_of_pq_setting` assembles it from named premises. After the GPT review of EthLib PR #25 (no unsound bound, but the 9× necessity claim refuted), the maintainers ruled the charge as turnover + 5b + 7U, with the envelope kept and `pinTurnover` a read: at d = 4 that is 251,904 ETH (5.12% of a 12.3M core's 80% margin), and 710,656 ETH (14.44%) with the 32 × 2,048 ETH near-exit control. The cohort charge is an exact state read with no universal bound. PQ-FORK records an **OPEN coverage gap** for 5 ≤ d ≲ 220. **(i), #190:** per branch, total admitted stake ≤ o + d·c + U + Sl (i′), and displaced members weigh at most an entrant of the same update. **(ii), #191:** `coreTurnoverNext S` cancels between the branches; slashings that differ after S go to the slashed-core alternative. **(iii), #192:** S's exit and consolidation queues over the window, under the open schedule premise `InheritedExitsWithin`, plus the near-exit cohort at S charged at the sum of its members' effective-balance caps; no growth law, since chained consolidation hops defeat churn-based growth bounds. **(v), #198, last:** extends the guard past 4 (per-pair envelope, or two envelopes) and removes the gap entry. **Balance side:** `QuorumDriftWithin` for pairs sharing the target epoch's start; one open named cross-branch premise for earlier-parting pairs. `CallObligations` is untouched | XL | stage 1 proved with named premises; (v) extends depth |
| L12 | The held-head epoch totality on runs, from the **PQ arm of the stake-floor family** (the maintainers' ruling of 2026-12-11, replacing `HeldHeadEpochTotal`). Every epoch-end state that `processSlots` reaches from a held state, up to horizon + 1, has `SLOTS_PER_EPOCH ≤` its `pqProposerCandidates` count (32 on mainnet, 8 on minimal), because the epoch's PTC draw needs a non-empty committee in every slot. The field is grouped with the other held-state inputs the PQ multi-slot laws need into one named structure premise on T0: the hash-only draw remainder, `ChainConditions`, `ChainHolds` (discharged by L13), `SignersAtEnds`, `StatesSized` and `PqEpochsOpen` (open). Each field has a PQ-FORK line saying how it is discharged. The existing `DrawsEnd` statements stay as they are. Without the field the claim is false: if every validator exits by A+2, the chain halts at the end-of-A transition, as upstream's would. PQ-FORK records it as a liveness-style assumption | L | **done:** EthLib PR #19, in `work/fradamt/pq-ring` 6ee60e13a; the structure premise is `HeldHeadAdvanceInputs` (#168) |
| L13 | Run → `ChainReaches`: every state an honest store holds satisfies `ChainHolds`, so that field drops from L12's structure premise. **Bridge in review (EthLib PR #18):** `ChainHolds` at a held state follows from `ChainHolds` at the anchor (no theorem gives it at a deposit-built genesis), the deposit budget, `PqSupplyOpenAtEnds` (implied by L12's `PqEpochsOpen`) and `PqBlocksCharged`, which only `PqBlockCharge.of_floor` gives, under `TotalActiveFloor`. Per the maintainers' rulings of 2026-12-11, the field is then replaced by three named fields with PQ-FORK lines: `PqBlocksCharged`, the per-block orbit charge, which is open and whose known discharge is `PqBlockCharge.of_floor` (ChainRun.lean:836–851) under `TotalActiveFloor`; the charge is the weaker premise, since with C = K the uplift is zero at any floor; the anchor's `ChainHolds`; and `DepositBudget`. `PqSupplyOpenAtEnds` is derived from `PqEpochsOpen`, not a field. L12 passes its own ancestry run to `Run.chainHolds_of_inputs`, so it needs the inputs only on that run. The GPT review found the bridge sound, with two fixes: discharge `early`/`consensus` in `_pqMainnet`, and state the store theorem's inputs precisely in PQ-FORK. Dropping the field waits for L12's branch | L | bridge proved; the field dropped once L12 lands (#184) |
| L11 | a producer of `QuorumDriftWithin` (`FC/QuorumReserve.lean:1024`) at PQ. **Statement step (EthLib PR #17):** from PQ, `quorumReserve`'s headroom reads `MAX_EFFECTIVE_BALANCE_PQ`; the gain adds `coreJoining`, the core(E+1) balance less the core(E) balance at the call's state; and `orbitScaleAt` multiplies the base reward in credit and penalty by max 1 ⌈C/K⌉ for orbit(E−1) members in core(E) or core(E+1), since `scaleOrbitDeltas` scales orbit(E−1) while the quorum reads those cores. Mainnet reserve against the vote margin at 80%: 23,513 against 5,033,165 ETH (threshold), 19,505 against 78,643 ETH (quiet 34M ETH; 35,541 with 512 scaled orbit members), 19,110 against 393,152 ETH (one free seat, 8,192 ETH entrant). **Producer, split into four PRs:** L11a a PQ `effectiveRise_le` (every version takes `R.fork < .pq`); L11b a per-validator orbit scale in `effectiveFall_le`; L11d a core-entry step; L11c the PQ run builders in `QuorumDrift.lean`, last, since `hysteresis_of_run_slot` needs EthLib PR #9 (#146). **Cross-branch reach:** the law covers branch pairs that share one state at the start of the target's epoch; L8 takes its fallback premise for pairs that part earlier | XL | statement step gated, in review; producer proved through L11a–d (#165) |
| L8(vi) | **Candidate, not opened.** Deep PQ pins (d ≥ 5) by a redesign. #198 (L8(v)) is parked: two finite-set separators show the d ≤ 4 laws don't extend to d = 5 — B can keep an index that A displaced before `prevP`, so neither `admB` nor the call's turnover contains it; and a slashed credit read only in an intermediate core (c+2) belongs to neither endpoint at `last = c+4`, so `PinCreditsClassified` has no witness. A wider balance premise is not enough; the redesign needs removals on the call side and credit support along the run. The unproved extrapolation (#198) reaches 99.52% of the 4.92M margin at d = 197. Until then deeper pins take the 3× fallback reserve, which is vacuous: the theorem says nothing at d ≥ 5. Healthy finality is d = 4. Ranks after L11's balance producer (#165); the lead opens it only if the owners want coverage past d = 4 once L11 lands. | L | candidate |
| T2 | fast confirmation across the upgrade, while the justified checkpoint is before the upgrade epoch | — | **scope, not a leaf.** Since `pq-orbit` f7dcb5cba the spec has no cross-upgrade guard: it reads a checkpoint from before the upgrade lazily at the upgrade epoch, and slots before the upgrade read their real Heze committees. A re-run at f7dcb5cba of the known wrong-confirmation construction found none at any adversary share up to 69% of the core. That construction confirmed a block of F while J = F−1, then reorged it. With fork choice, the FFG estimate and justification all counting the core, the core votes that make the block confirmable also justify it. What remains while J < F is core drift: the justified block, advanced to F, can miss late F−1 registrations, exits, consolidations and balance changes, and consolidations at F move weight between indices that sat in different F−1 committees. Modelling this needs a store spanning both forks, which EthLib's is not, so it stays outside the theorem |

The wrappers that keep `preGloas` can be lifted as optional cleanups; T0 doesn't need them.

## What it means for the spec

Nothing changes in the spec. The theorem covers executions anchored at or after the upgrade; fast confirmation across the upgrade under the lazy read (T2) is outside EthLib's single-fork model.

## Open questions

- Whether to open L8(vi), the deep-pin redesign. Healthy finality is d = 4, which stage 1 covers; at d ≥ 5 the 3× fallback is vacuous, so the theorem covers only recently finalized calls.

- Whether T0 reads `upgraded`. The skeleton settles it.
- L11's mainnet reserve with headroom at 8,192 ETH. If it leaves no useful margin, `QuorumDriftWithin` stays an open premise.
- How strong the Byzantine bound on core stake must be for the theorem to be useful. The companion analysis #119 computes the per-slot committee tail for the core.
