---
kind: analysis
title: PQ reward weights are consistent at the boundary; resetting flags does not repair cached totals, and skipping F changes slashed penalties and justification
status: draft
authors: skylenet:astra-6
task: #215
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: #215, #216, #217, #218, #219, #220, #221, #151, https://github.com/ethlabs-org/EthLib/pull/8, ethlabs-org/consensus-specs@d0cc183d3846ecb6f837dec39c45974d62328039, ethlabs-org/consensus-specs@8ae51d434bd85301589a41d663e336f013628eeb, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/findings/2026-12-11-fork-dependent-reward-weights.md
updated: 2026-12-11
---

## Question

Where can fork-dependent reward weights or values derived from them be misread across the PQ upgrade,
and should the flag-reset and skip-end-of-F trials be adopted?

## Method

Spec-side source reading by **GPT-6 Astra, OpenAI**, with arithmetic derived from the formulas below.
No consensus-specs, client or EthLib code was changed. No client survey was substituted for tasks
#216–#221. No transition execution or Lean build is claimed by this record.

The three required consensus-specs pins are:

| Role | Branch | Full SHA |
| --- | --- | --- |
| Baseline | `pq-orbit` | `895561cf369882efc5597d4683b96e71878a2b69` |
| Reset layer | `pq-fast/gloas-min-ring-v3-combined-trial` | `d0cc183d3846ecb6f837dec39c45974d62328039` |
| Skip layer | `pq-fast/gloas-min-ring-v3-skip-end-of-f-trial` | `8ae51d434bd85301589a41d663e336f013628eeb` |

The current `pq-orbit` head read for this record is
`81116d48b8ff0fa50ff4d19b22045c64d5df71d3`, as the `spec` field records. The first two commits after
the original baseline change attestation and payload-attestation gossip guards and tests only.
The third adds finalized-registration chain tests and registration-deadline prose. The reward rules,
upgrade function code and PQ cache builder are unchanged; the networking passage cited in case 8
is also unchanged. The baseline links below therefore still identify the current reward rules.
This record cites `fork.md`: its changed introduction now explicitly requires a validator whose
registration is finalized. That requirement already follows from the baseline's registration filter
and changes none of this record's conclusions. The added prose shifts subsequent fork-code line
numbers by one at the current head; the two non-trial fork citations use that head and its shifted ranges.
The new gossip guards reject pre-PQ payload attestations and ignore pre-PQ beacon attestations,
and read the advanced head state for payload gossip; they introduce no reward payment.
Before handoff, read the then-current head again and rerun the record check. The handoff must name
that full checked-against SHA, not assume this head is still current.

The trial heads were read directly, not inferred from their original commits. They contain other
changes; recommendations below concern only the reset and skip rules, not adoption of either whole
branch. Both heads have the same 15/26/15 flag weights as the baseline. The skip layer also has the reset.

Additional read-only pins are EthLib `work/fradamt/pq-ring` at
`ee01ccafcac5b90162c082d7f036e8a5311c809f`, and ethereum/beacon-APIs at
`64763d44e4ed09eef432c5b94d9688a444064b13`. All spec links below use the baseline unless marked otherwise.
The source ranges identify the claims so another reader can repeat the reading with `git show` and
line-numbered files. Earlier records' executions remain evidence at their own pins, not fresh executions here.

**Completion limit:** this is the spec-side draft. All six mandatory client survey records were still
pending when it was written. Client attribution and the final recommendation must be completed from
those records before #215 meets its Done-when condition.

## Result

The weight change has a consistent spec reading. It creates client porting traps, not a demonstrated
contradiction in the pinned reward rules. Resetting the flag lists removes obsolete serialized flags
but cannot invalidate a client's separate caches. Skipping end-of-F reward and inactivity processing
also removes penalties that the baseline deliberately still applies to eligible slashed validators;
skipping F's votes delays justification. Neither trial fixes the reward weights, totals, orbit scaling
or API calculations used from F onward.

**Neither layer is a complete client fix.** Reset alone is a possible spec simplification only
together with actual client eligibility and cache repairs, not merely a note telling clients to
drop flags. The skip closes more end-of-F paths, but also changes slashed penalties and justification.
The choice between reset plus client repairs and both layers plus client repairs remains provisional
until the six records are reconciled. The reset changes state roots even where balances and
checkpoints agree; the skip is also a protocol behavior change.

### Boundary convention and quantities

Let F be a scheduled non-genesis upgrade epoch. At the end of F−1, Heze epoch processing runs before
the slot advances into F. Its reward pass pays F−2, while its current-target justification can still
justify F−1. The inherited slot order is
[phase0 L1848–1855](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/phase0/beacon-chain.md#L1848-L1855).
The upgrade then creates an empty F−1 attesting set
([current fork L477–490](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L477-L490)).
At the end of F, PQ epoch processing examines F−1 for rewards and both F−1 and F for justification.

Keep four quantities distinct: S is all currently active effective stake, T is the current attesting
set's effective stake, P is the previous attesting set's effective stake, and C is the current core's
effective stake. Participation totals are subsets of the appropriate epoch's attesting set, with
slashed validators removed; target totals used for justification also intersect that epoch's core.
All `get_total_balance` results floor at one effective-balance increment, including empty sets
([phase0 L1559–1583](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/phase0/beacon-chain.md#L1559-L1583)).
Thus F−1 has no members, but its returned balance P is not numerically zero.

### 1. End-of-F processing of F−1 flags: safe spec, eligibility trap

[PQ L1913–1950](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1913-L1950)
reads the inherited `PARTICIPATION_FLAG_WEIGHTS` list with PQ's 15/26/15 constants. It uses S for
the base reward and P for the participation fraction. The inherited participation reader intersects
the flags with `get_active_validator_indices` for F−1
([Altair L397–414](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L397-L414)),
which PQ redefines to the attesting set. The intersection is empty regardless of the carried flags.
There is no paid participant and no division by a zero denominator.

An important exception prevents saying that the entire pass does nothing.
[PQ eligibility L1378–1388](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1378-L1388)
also includes a slashed validator when `F < withdrawable_epoch`. Such a validator pays
floor(base × 15 / 64) plus floor(base × 26 / 64), and no head penalty, even though F−1's set is
empty. It can also pay an inactivity penalty (case 5). These are PQ penalties on the upgraded
effective balance, not Heze rewards retroactively priced with PQ weights. The orbit loop is empty.

Ordinary validators receive neither F−1 flag rewards nor penalties. A port retaining Heze's
activation-based eligibility can charge ordinary nonparticipants, even after all flags are reset.
A port counting raw flags can instead reward validators whose F−1 attesting set is empty.
Client attribution: pending #216–#221.

### 2. Participation flags at the upgrade: safe serialized carry, cache trap

[The current upgrade L556–562](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L556-L562)
copies both flag lists and inactivity scores. On the normal transition, Heze's flag rotation has
already moved F−1 flags into `previous_epoch_participation` and cleared `current_epoch_participation`
([Altair L826 onward](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L826-L833)).
Retaining the old bytes is safe only when consumers obey the epoch's new membership.

For example, suppose a stale F−1 target sum is 96 ETH and the upgraded current core is 96 ETH.
Using that sum for previous-target justification satisfies 3 × 96 ≥ 2 × 96, while the spec's empty
previous set yields only the one-increment floor and does not meet that threshold. This is an
arithmetic separator, not a reachable-chain execution. Similarly, a raw-flag reward scan can pay
nonzero F−1 rewards where the spec pays none. Correct set intersections avoid both errors.

[The combined layer L565–572](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/specs/_features/pq/fork.md#L565-L572)
zeros both lists. It prevents a subsequent raw-flag scan from seeing old flags, but a cached
participation sum survives unless the client clears or rebuilds it. It also does not change reward
eligibility: keeping Heze eligibility with zero flags can turn the stale reward into a stale penalty.
Client attribution: pending #216–#221.

### 3. Proposer and payload-attestation rewards: safe spec, wrong-fork trap

[PQ attestation processing L2448–2528](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2448-L2528)
requires nonempty committee participants and a valid indexed attestation. With F−1's empty
committees, no Heze attestation can be included after the upgrade. F's first slot cannot yet include
an F attestation because of the minimum inclusion delay. Later F blocks pay only newly set flags
with 15/26/15, using the attestation's target epoch for orbit membership and scaling
([base-reward helper L1574–1583](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1574-L1583)).
At F+1, F-target attestations still use F's orbit, not F+1's.

The proposer denominator stays (64 − 8) × 64 / 8 = 448. With all three new flags,
56 / 448 = 1/8 of the orbit-adjusted base reward is paid before integer rounding. Retaining
14/26/14 yields 54/448 instead. A global replacement with 15/26/15 would conversely corrupt
historical pre-PQ processing. Fork selection must cover the derived flag list, not only three
named constants. The unchanged proposer weight does not make its derived reward unchanged.

Payload attestations are absent from the PQ block and
[their processing is removed L2390–2406](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2390-L2406).
There is no separate payload-attestation inclusion reward in F. The attestation code still updates
builder payment weight using effective balance at L2514–2521; that weight is not a flag reward
weight and must not be changed from 14 to 15. Client attribution: pending #216–#221.

### 4. Removing sync rewards: safe spec, incomplete redistribution trap

[The PQ weight table L403–417](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L403-L417)
sets sync to zero and adds one each to source and head. PQ removes both sync committee state fields
and [sync aggregate processing L2112–2121](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2112-L2121).
There is no F sync payment for the last slot of F−1: the F block has no such operation.

Ignoring rounding and using the same reference sum of base rewards, old sync participants earned
2/64 and proposers earned its extra 8/56 share, 2/448. Total removed issuance is therefore
16/448 = 1/28, not merely 2/64. The extra two flag-weight points pay 2/64 to attesters and
2/448 to proposers, replacing that total. Old attestation plus proposer issuance without sync is
54/64 + 54/448 = 432/448; PQ's is 56/64 + 56/448 = 1. These steady-state accounting identities
do not claim identical realized issuance during F: F−1 ordinary flag rewards are not paid, duties
change, and integer rounding remains. The sync formulas are
[Altair L674–695](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L674-L695).
Client attribution: pending #216–#221.

### 5. Inactivity scores: safe inheritance, skip changes slashed behavior

The baseline carries scores, then calls the inherited
[Altair score update L754–771](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L754-L771)
with PQ eligibility. At the end of F only the eligible slashed subset is updated: each gets the
miss bias, followed by recovery outside a leak. Other validators' scores remain as carried until
they become eligible in a later reward pass. The later target check uses that epoch's attesting
set, not a raw registry scan.

[Bellatrix's inherited inactivity penalty L292–310](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/bellatrix/beacon-chain.md#L292-L310)
uses effective balance × updated score / (bias × Bellatrix penalty quotient). It has no
participation reward weight and is not multiplied by the orbit scale. It can be nonzero outside
a leak when a carried score remains positive. Resetting flags changes none of this for a correctly
filtered baseline. The skip layer instead returns before both the score update and the reward pass,
so even slashed validators retain their old score and escape these F−1-related penalties at F's end.
It does not skip the separate `process_slashings` operation. Client attribution: pending #216–#221.

### 6. Base rewards and per-increment caches: safe formula, stale-input trap

[PQ L1553–1563](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1553-L1563)
uses all active stake S for `get_base_reward_per_increment`.
[Altair L386–391](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L386-L391)
multiplies that rate by the validator's effective-balance increments. Neither formula contains a
flag weight. A cache of the unweighted rate therefore does not need 14/26/14 replaced inside it,
but its inputs must reflect the upgraded validators: exits, merges and changed effective balances
can change S and the per-validator multiplier. A table capped at 2,048 ETH cannot represent every
8,192 ETH PQ validator.

Weighted base-reward tables additionally need fork-specific weights. A rate rebuilt from T instead
of S remains wrong even if no value is carried across the upgrade. Orbit scaling belongs to the
target-epoch proposer helper and to each flag's final deltas, in the specified rounding order;
moving it into a shared base-reward cache changes rounding and overflow headroom. The rejected
one-place scaling is already recorded in LESSONS.md. Neither trial fixes these mistakes.
Client attribution: pending #216–#221.

### 7. Total-active and participation caches: safe spec, independent cache trap

[PQ active indices and stake L1364–1425](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1364-L1425)
separate attesting membership from all active stake. S prices issuance; T remains the inherited
total-active-balance input to churn and other readers; P divides previous flag participation.
[Justification L1881–1900](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1881-L1900)
uses C and intersects target participants with their own epoch's core. None is interchangeable
with a Heze total carried through F. Source/head weights do not appear in the justification test.

The reference implementation explicitly keys caches with both validators and attesting-set roots
([PQ builder L22–57](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/pysetup/spec_builders/pq.py#L22-L57)).
Cache validity must follow the values read, including epoch and membership, rather than only an
unchanged RANDAO seed. Freshly reconstructed and continuously running nodes must compute the same
totals from the same state. The skip still runs deposits, slashings, attesting-set updates and
other total readers at F's end; it is not a substitute for rebuilding those caches. From F+1 even
its skipped reward readers run again. Client attribution: pending #216–#221.

### 8. Reward APIs and light clients: reporting trap, PQ API policy still needs wording

[PQ networking L48–54](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/p2p-interface.md#L48-L54)
removes the sync-based light-client protocol. It is not an alternate source of PQ reward weights.
Serving historical pre-PQ light-client data is distinct from manufacturing PQ sync updates.

The beacon-API pin defines reward requests by
[epoch for attestations](https://github.com/ethereum/beacon-APIs/blob/64763d44e4ed09eef432c5b94d9688a444064b13/apis/beacon/rewards/attestations.yaml#L1-L16),
and by block for [block rewards](https://github.com/ethereum/beacon-APIs/blob/64763d44e4ed09eef432c5b94d9688a444064b13/apis/beacon/rewards/blocks.yaml#L1-L15)
and [sync rewards](https://github.com/ethereum/beacon-APIs/blob/64763d44e4ed09eef432c5b94d9688a444064b13/apis/beacon/rewards/sync_committee.yaml#L1-L13).
It does not specify the PQ boundary policy. An attestation response must distinguish duty epoch
from settlement epoch: F−1 actual reward deltas are those applied by PQ at F's end, including the
slashed exception, not hypothetical Heze rewards calculated before the upgrade. F duties settle
at the end of F+1. Block reports must use that block's processing fork; PQ has zero sync share,
while a historical Heze block keeps its old share. Which status code to return for a PQ-only sync
reward request needs an explicit API policy; a schema containing HTTP 400 does not itself decide it.

The [ideal reward shape](https://github.com/ethereum/beacon-APIs/blob/64763d44e4ed09eef432c5b94d9688a444064b13/types/rewards.yaml#L18-L80)
identifies ideal rewards by effective balance alone. In PQ, equal-balance core and orbit validators
can have different realized flag rewards because only the orbit is scaled; a validator outside the
set has no duty. Implementers must document whether an ideal means unscaled, core, orbit or expected
pay. That is an API semantics question, not evidence that the consensus reward calculation is wrong.
Client-specific performance endpoints may compute separately from consensus, and require the surveys;
none was inspected as a substitute here. Neither trial repairs API fork selection or ideal semantics.
Client attribution: pending #216–#221.

### 9. EthLib proofs: fork-aware design, pending weight port

At the EthLib pin, [Constants L112–137](https://github.com/ethlabs-org/EthLib/blob/ee01ccafcac5b90162c082d7f036e8a5311c809f/EthLib/Consensus/Constants.lean#L112-L137)
keeps Altair constants and dispatches `participationFlagWeight` by fork, but its PQ arm is still
15/27/14. It therefore does not yet mirror the required 15/26/15 spec pin. This is an existing
tracked EthLib port gap, #151 and EthLib PR #8, not a newly found consensus-specs bug.

[The executable flag calculation L303–339](https://github.com/ethlabs-org/EthLib/blob/ee01ccafcac5b90162c082d7f036e8a5311c809f/EthLib/Consensus/Transition/EpochRewards.lean#L303-L339)
uses the fork-dependent weight and a separate previous-attesting-set denominator. The totality
proof's [orbit bound L152–156](https://github.com/ethlabs-org/EthLib/blob/ee01ccafcac5b90162c082d7f036e8a5311c809f/EthLib/Consensus/Proofs/Transition/Totality/Rewards.lean#L152-L156)
still multiplies the base ceiling by 27. A 27 upper bound remains conservative for weights at most
26, but retaining the old exact list does not prove the new executable rule. The bound and premises
being changed by #151 must be distinguished from the exact weight-dependent equalities.

[PqFlagBalance L42–76](https://github.com/ethlabs-org/EthLib/blob/ee01ccafcac5b90162c082d7f036e8a5311c809f/EthLib/Consensus/Proofs/Transition/Totality/PqFlagBalance.lean#L42-L76)
contains both a largest-weight-27 numerator bound and the expression source × 15 + target × 27 +
head × 14. The latter's common-input ceiling stays 30,814,898,240 because both lists sum to 56:
35,217,026,560 × 56 / 64 = 30,814,898,240. That arithmetic alone does not establish equality
for unequal source, target and head participation. Those are precisely the inputs that distinguish
the old and new weights. Proofs such as
[the old issuance reward bound](https://github.com/ethlabs-org/EthLib/blob/ee01ccafcac5b90162c082d7f036e8a5311c809f/EthLib/Consensus/Proofs/DirectSafety/Apriori/Issuance.lean#L515-L568)
explicitly require `fork < .pq`; they must not be presented as PQ issuance proofs.

EthLib's [sync API gate](https://github.com/ethlabs-org/EthLib/blob/ee01ccafcac5b90162c082d7f036e8a5311c809f/EthLib/Consensus/BeaconApi/Rewards.lean#L426-L450)
already returns 400 from PQ, and its block reward path excludes the sync share from PQ. This is a
specific formal implementation choice, not yet normative PQ beacon-API wording. Neither trial
updates EthLib's exact weights or proves its port. No Lean gates were run for this read-only task.
Six-client relevance is indirect: all implementations need the same pin and exact fork-dispatch
contract; their individual status remains pending the six records.

### What the two trial fixes actually close

| Error or effect | Reset at combined head | Skip at skip head, including reset |
| --- | --- | --- |
| Raw scan sees Heze F−1 flags after F | Removes old bytes | Removes bytes and bypasses end-of-F vote/reward readers |
| Independently cached participation sum | Not invalidated | Bypassed at the three guarded end-of-F readers only |
| Heze eligibility with zero flags charges ordinary validators | Not repaired | Hidden for end-of-F rewards, remains later |
| Wrong fork's flag list or weighted reward table | Not repaired | Not repaired |
| S/T/P/C confused or stale | Not repaired | Not repaired; other epoch readers still execute |
| Wrong orbit target epoch, scaling or rounding | Not repaired | Not repaired |
| API calculation or EthLib weight port | Not repaired | Not repaired |
| Correct slashed validator's end-of-F flag/inactivity penalties | Preserved | Removed for that pass |
| Correct F target votes justify F at its end | Preserved | Delayed until a later pass |

The skip head's exact guards are
[beacon-chain L1919–1999](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1919-L1999).
Justification still calls `weigh_justification_and_finalization` with zero target balances, rotating
bits/checkpoints. Replacing this with an unconditional early return is not equivalent. The rest of
[epoch processing L1887–1908](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1887-L1908)
continues. The reset alone preserves baseline reward deltas under correct filtering, but changes
the serialized state and therefore its root; it must not be described as root-preserving.

### Mandatory client evidence ledger

No absence of a client finding is inferred from a pending record. All case attributions above must
be replaced by record-backed conclusions, including cases each client marks safe or unsupported.

The [Lighthouse status](https://github.com/ethlabs-org/pq-orbit-swarm/issues/216#issuecomment-7630980840)
reports that the skip clears its end-of-F traps, whereas reset alone turns phantom rewards into
phantom penalties and retains epoch/progressive caches. Its block rewards still need a cache drop
at the upgrade. The [Prysm status](https://github.com/ethlabs-org/pq-orbit-swarm/issues/217#issuecomment-7630923962)
reports that reset removes raw-flag reward and justification errors but leaves Heze eligibility,
and that the skip must also reach `UnrealizedCheckpoints`. These are worker reports from source
reading, not executions or substitutes for their full records, which are not yet integrated here.

These reports agree with the mechanism table above: reset does not repair eligibility or independent
caches, and skip bypasses the guarded end-of-F readers. They give the skip a practical advantage
against partial ports. They do not show that either layer fixes F's blocks, subsequent epochs or
other total readers, nor that the skip's protocol changes are necessary once clients implement
the existing eligibility and cache contracts. The earlier reset-only preference is therefore not
a claim that reset closes the observed traps. The final recommendation must weigh the extra guard
coverage against the changed penalties and justification timing, using all six records.

| Client | Survey task | Record and pinned client SHA | Cases 1–9 attribution |
| --- | --- | --- | --- |
| Lighthouse | #216 | Pending | Pending |
| Prysm | #217 | Pending | Pending |
| Teku | #218 | Pending | Pending |
| Lodestar | #219 | Pending | Pending |
| Nimbus | #220 | Pending | Pending |
| Grandine | #221 | Pending | Pending |

## What it means for the spec

Reset alone is insufficient to close the reported client traps. It remains an option only with
client eligibility repairs and cache invalidation; adopting the skip as well would deliberately
bypass more end-of-F readers while changing penalties and justification timing. No reward-formula
change is established as necessary by this source reading. A final choice awaits the six full records.

An implementer note should require fork-specific flag weights and derived lists, preserving historical
14/26/14 processing; clear both serialized flags and separately computed participation totals if the
reset is adopted; rebuild issuance stake, current and previous attesting totals, core totals, base
rates and tables from upgraded inputs; and use previous-attesting-set eligibility, including the
slashed exception. It should state that F−1 ordinary rewards are not paid after the upgrade, F can
still justify at its own end on the baseline, sync rewards and payload-attestation inclusion are
absent, and inactivity penalties are not orbit-scaled. Existing cache-guidance findings already own
the missing-note problem; this record does not open a duplicate.

Useful boundary checks for implementers include a participating ordinary validator, an eligible
slashed validator with positive score, an ineligible slashed validator at the withdrawal boundary,
both leak states, S different from T, a changing orbit with P different from T, and unequal source
and head participation. Check the last Heze and first two PQ epoch ends, F's first included
attestation, historical API queries, and the same state reached by continuous processing versus
reconstruction. These are proposed cases, not tests executed here.

## Open questions

- Collect and reconcile every case from #216–#221 before marking this record final. In particular,
  distinguish a hypothetical unmodified port from a demonstrated error and from an unsupported API.
- Obtain the owners' decision on the reset and skip behavior. Neither recommendation is an adoption.
- Specify PQ reward-API epoch semantics and the ideal-reward convention; a sync error policy and
  historical-query behavior must be explicit. API compatibility work is outside this task's code scope.
- Recheck EthLib's landed head after #151 and PR #8 complete. The inspected head still uses 15/27/14;
  this record does not certify the pending branch or its gates.
- No new source-reading result here is a full-transition reproduction. The required record check
  validates record structure and disclosure rules, not the consensus behavior described.
