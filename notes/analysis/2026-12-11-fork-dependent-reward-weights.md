---
kind: analysis
title: Adopt the flag reset and skip-end-of-F rules with explicit cache and fork-dispatch guidance; neither replaces the six clients' steady-state port
status: final
authors: skylenet:astra-6
task: #215
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: #215, #216, #217, #218, #219, #220, #221, #151, https://github.com/ethlabs-org/EthLib/pull/8, ethlabs-org/consensus-specs@d0cc183d3846ecb6f837dec39c45974d62328039, ethlabs-org/consensus-specs@8ae51d434bd85301589a41d663e336f013628eeb, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/findings/2026-12-11-fork-dependent-reward-weights.md, notes/reviews/2026-12-11-lighthouse-reward-weights-survey.md, notes/reviews/2026-12-11-prysm-reward-weights.md, notes/reviews/2026-12-11-teku-reward-weights.md, notes/reviews/2026-12-11-lodestar-reward-weights.md, notes/reviews/2026-12-11-nimbus-reward-weights.md, notes/reviews/2026-12-11-grandine-reward-weights.md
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
The remote head was checked again at handoff and remained this SHA.

The trial heads were read directly, not inferred from their original commits. They contain other
changes; recommendations below concern only the reset and skip rules, not adoption of either whole
branch. Both heads have the same 15/26/15 flag weights as the baseline. The skip layer also has the reset.

Additional read-only pins are EthLib `work/fradamt/pq-ring` at
`ee01ccafcac5b90162c082d7f036e8a5311c809f`, and ethereum/beacon-APIs at
`64763d44e4ed09eef432c5b94d9688a444064b13`. All spec links below use the baseline unless marked otherwise.
The source ranges identify the claims so another reader can repeat the reading with `git show` and
line-numbered files. Earlier records' executions remain evidence at their own pins, not fresh executions here.

All six mandatory survey records are integrated below, with their pinned client revisions in the
evidence ledger. They describe source-level risks in incomplete PQ ports, not six executed failures
of released PQ implementations. The surveys' differing verdict labels do not establish a spec bug.

## Result

The weight change has a consistent spec reading. It creates client porting traps, not a demonstrated
contradiction in the pinned reward rules. Resetting the flag lists removes obsolete serialized flags
but cannot invalidate a client's separate caches. Skipping end-of-F reward and inactivity processing
also removes penalties that the baseline deliberately still applies to eligible slashed validators;
skipping F's votes delays justification. Neither trial fixes the reward weights, totals, orbit scaling
or API calculations used from F onward.

**Recommend both rules, plus the implementer note below.** The reset discards obsolete serialized
inputs; the skip removes the boundary-only reward, inactivity and vote reads that partial ports
otherwise handle inconsistently. This is an implementation-risk tradeoff, not a repair to an
inconsistent reward formula. The six records establish that reset alone leaves eligibility errors
and, for some clients, independently retained totals. Explicit guards make this exceptional epoch
easier to audit, including in duplicated unrealized-checkpoint and API paths.

The cost is deliberate: the reset changes state roots even where balances and checkpoints agree;
the skip waives eligible slashed validators' flag/inactivity penalties for this pass and delays F's
justification until a later pass. An owner must approve those behavior changes. A fully ported
client can implement the baseline correctly without either rule; neither trial is a complete fix
for F's blocks or later epochs. Adopt the two rules, not the unrelated changes on the trial branches.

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
**Clients:** all six surveys identify activation-based eligibility or participation paths that
need attesting-set membership. Lighthouse's experimental `pq-fast` already changes eligibility,
but is not an upgrade-capable implementation at its pin. Prysm, Lodestar, Nimbus and Grandine
explicitly show the reset-to-penalty failure. Teku's per-validator statuses also need the correct
eligibility contract; clearing flags alone cannot suppress its penalty branch. See the survey
reconciliation below rather than treating Teku's "penalty reads go quiet" wording as a safe case.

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
**Clients:** Lighthouse and Teku retain independently accumulated participation totals. Lodestar
retains progressive target sums during F, then recounts and reconciles at the epoch boundary.
Prysm, Nimbus and Grandine scan the serialized flags afresh for epoch participation, so the reset
removes their old positive participation without clearing an independent consensus accumulator.
Grandine's survey adds a prerequisite: clear stale committee membership too, or wrongly accepted
F−1 attestations can repopulate the reset flags. All six still need correct eligibility.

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
weight and must not be changed from 14 to 15.

**Clients:** all six development pins use one Altair weight set. Each needs fork selection for
block and epoch reward readers while preserving old-fork processing. Lighthouse's `pq-fast` shows
an existing fork-selected getter, but still uses the superseded 15/27/14 and leaves constant readers
in its block-rewards API and operation pool. The other five records identify missing target-epoch
orbit scaling in the inherited proposer path; Lodestar additionally factors the base rate outside
its accumulation, so the port must preserve per-attester scaling and floors. All six report no
payload-attestation payment to preserve. No trial modifies these block-level obligations.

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
**Clients:** all six retain the pre-PQ sync reward path and need its PQ removal or fork gate.
Lighthouse's optional block aggregate already gates block processing, but its epoch processor
still reads sync committee fields unconditionally. Prysm and Lodestar have open-ended post-Altair
gates; Teku, Nimbus and Grandine must remove their inherited calls. Historical sync payment remains
valid. Unchanged proposer weight 8 does not preserve the removed sync proposer's share.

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
It does not skip the separate `process_slashings` operation.

**Clients:** all six couple inactivity processing to the eligibility/participation paths in
case 1; none needs a new flag weight in the inactivity-penalty formula. Reset alone leaves the
wrong eligible population. A zero score outside a leak can hide the error, but a positive carried
score can change even outside a leak. Grandine explicitly gives that separator; Lodestar's
"leak-free they net to zero" must therefore be restricted to initially zero scores. The skip
suppresses the entire end-of-F update and penalty, including the baseline's slashed exception.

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
**Clients:** Lighthouse carries F's epoch/base-reward table built before the upgrade and must
invalidate it, including cached effective balances and the old maximum-balance table bound.
Teku's epoch-keyed base-rate cache misses at F, but rebuilding through the newly redefined active
indices would use T instead of S unless the port splits the accessor. Lodestar's epoch-end scan
uses the right quantity S, while its block epoch context is populated before the upgrade and
requires validation against upgrade-induced exits and merges. Prysm and Nimbus fill F's total
from the upgraded state; Grandine empties its total at epoch advance and has no per-increment
cache. Those three have no demonstrated carried-base-rate error on the surveyed path, but
redirecting their single total to T would break issuance. None of these unweighted rates needs
flag weights embedded in it. The reconciliation below qualifies Lodestar's stronger safety claim.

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
its skipped reward readers run again.

**Clients:** Lighthouse carries epoch, total and progressive caches; Teku's progressive totals
take precedence over fresh statuses; Lodestar carries its epoch context but recounts participation
at epoch end. These are distinct lifetimes, not one universal cache failure. Prysm has fresh epoch
precompute, Nimbus fresh consensus scans with an advisory participation cache, and Grandine fresh
statistics with no progressive cache. All six must split S/T/P/C despite those safe cache lifetimes.
Prysm's seed-keyed membership cache and Grandine's committee cache can independently defeat the
empty F−1 set. Every separately implemented unrealized-checkpoint path must honor the skip too:
the records identify Prysm's `UnrealizedCheckpoints`, Teku's `calculateBlockCheckpoints`, Lodestar's
`computeUnrealizedCheckpoints`, Nimbus's `compute_unrealized_finality`, Grandine's pull-up statistics,
and Lighthouse's progressive-cache-backed fork-choice calculation. An epoch-only guard is insufficient.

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
Neither trial repairs API fork selection or ideal semantics. The six surveys separate these paths:

| Client | Reward reporting and performance outcome | Light-client outcome |
| --- | --- | --- |
| Lighthouse | Attestation API uses eligibility and progressive totals; experimental PQ API still uses current rather than previous participation denominator. Block API retains constant weights. Validator-monitor reports were not checked. | No weight reader found; detailed endpoints not surveyed. |
| Prysm | Reward APIs share precompute/replay; validator performance also invokes epoch precompute. Fork-specific config output and the skip need reporting-path coverage. | No weight, base-rate or total reader found. |
| Teku | Epoch API builds statuses through the progressive-preferring factory; ideal and block/sync calculations have constant readers. Pool profiler has separate static-weight reporting. | No weight reader found; detailed endpoint behavior not checked. |
| Lodestar | Attestation API invokes justification/inactivity independently, block API replays attestation processing, sync API reads its cached rate. Shared helpers do not guarantee coverage of a guard placed only in the epoch orchestrator. Validator-client performance not surveyed. | Sync-update endpoints read committee inputs, no reward weights. |
| Nimbus | Block API replays processing; attestation ideal and sync calculations read shared weights. Offline validator-reward tooling has another flag-list reader. Validator-client performance not surveyed. | No reward-weight reader found. |
| Grandine | Live and persisted attestation inputs both need fork/eligibility/skip semantics; an archived wrong input does not heal just by fixing live code. Block reports follow transition payments. Sync API assumes an aggregate exists after Altair. Validator statistics read no weights. | No endpoints at the pin. |

All six need historical fork selection in reporting. The surveys do not settle whether PQ sync
requests should return an error or an empty result; neither is adopted here as API policy.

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
**Clients:** none of the six surveys claims to verify EthLib proofs. Their relevance here is the
shared exact-weight contract, not proof coverage: all six development pins retain Altair constants,
and Lighthouse's experimental PQ list repeats EthLib's older 15/27/14. Sum-to-64 checks in Nimbus
and Grandine cannot distinguish the right fork or the two PQ lists. Unequal flag participation is
needed to distinguish them; equal full participation masks the error. This remains the existing
EthLib port item, not a new client-derived proof or a new spec finding.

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

These are the six landed records, read in full. Each supplies file-and-line client evidence for
the per-case conclusions above; this analysis does not replace their client surveys. Section
references below refer to the numbered sections inside those records.

| Client | Survey and landed PR | Record and pinned client SHA | Evidence for cases 1–8 |
| --- | --- | --- | --- |
| Lighthouse | #216, #235 | [Lighthouse survey](../reviews/2026-12-11-lighthouse-reward-weights-survey.md), unstable `b1a5f6cb5065a48bfeb9d1da918fa641877ef110`; experimental pq-fast `b949416ac4d8d55d36aa029b86b5b966f10a2f74` | §§1–2 weights/readers/APIs; §3 caches; §§4–5 boundary and layers. |
| Prysm | #217, #237 | [Prysm survey](../reviews/2026-12-11-prysm-reward-weights.md), develop `773bf8233575af5d05aed92fba912244510e652a` | §§1–2 global config/readers/performance; §3 fresh totals and separate fork choice; §§4–5 eligibility and layers. |
| Teku | #218, #239 | [Teku survey](../reviews/2026-12-11-teku-reward-weights.md), master `dab62cc9011281ff1ec4b689d379a65efcdb8af1` | §§1–2 static weights/readers/APIs; §3 epoch-keyed versus progressive caches; §§4–5 boundary and duplicated fork choice. |
| Lodestar | #219, #238 | [Lodestar survey](../reviews/2026-12-11-lodestar-reward-weights.md), unstable `be51d30b9f4084aab1cf292efedc2bdbe6b477ea` | §§1–2 globals/readers/reporting; §3 carried epoch context versus fresh transition scan; §§4–5 boundary, rounding and layers. |
| Nimbus | #220, #240 | [Nimbus survey](../reviews/2026-12-11-nimbus-reward-weights.md), unstable `a52531b974efcf37b7286b0c20cca2c171e82e75` | §§1–2 compiled weights/readers/tooling; §3 fresh consensus scans versus advisory cache; §§4–5 inline eligibility and layers. |
| Grandine | #221, #229, #232 | [Grandine survey](../reviews/2026-12-11-grandine-reward-weights.md), develop `eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd` | Checked and §§1–3 no carried total, weight readers and persisted API inputs; §§4–5 eligibility, committee prerequisite and layers. |

Case 9 is the independent EthLib reading above; no survey claims formal proof coverage. The five
surveys at `81116d48b` and Grandine at `60cdd0746` all cover the baseline's same reward code.

### Reconcile broad survey claims before using them as safety conclusions

- **Zero flags do not mean zero penalties.** Teku §5 says flag-reward and penalty reads go quiet
  regardless of the accessor. Its own §2 cites a separate missing-flag penalty branch. The safe
  conclusion is only that flags cannot earn rewards; eligibility still controls penalties. Likewise,
  Lodestar's shorthand that the spec "pays and penalizes no one" excludes the eligible slashed
  validators explicitly present in its own cited predicate. Cases 1 and 5 preserve that exception.
- **The right total's name does not prove the right snapshot.** Lodestar §§3–4 say its block base
  rate is filled before the upgrade from validators active at F, then call it the spec's total.
  PQ's upgrade itself exits unregistered validators and merges balances. The survey establishes the
  right all-active quantity, but not equality after those mutations. Its fresh end-of-F scan and
  carried F-block context must be distinguished. Teku's epoch-keyed miss is similarly safe only
  if the rebuilt issuance rate reads S, not the redefined attesting-set accessor T. This analysis
  does not claim a runtime failure for either unexecuted port.
- **Skip three readers, not the epoch.** Several surveys abbreviate the result to no end-of-F
  totals being read. The trial still obtains the core total for justification and runs the other
  epoch operations. Its justification branch weighs zero votes and rotates bits; it is not an
  unconditional return. Separately coded fork-choice and API calculations need the same semantics.
- **A reset is not necessary for a correct baseline port.** Nimbus calls it necessary while also
  accepting the baseline. Read that as protection against its unported raw-flag scan, not a spec
  correctness requirement. Similarly, fresh participation caches in Prysm, Nimbus and Grandine
  are safe from carried-total reuse, not safe from rebuilding the wrong membership from old flags.

These qualifications follow from the cited records and spec rules. They preserve the six surveys'
useful evidence without importing their strongest untested generalizations. No client record is
edited by this task, and no new consensus-specs contradiction is established.

## What it means for the spec

**Take both boundary rules and restore explicit implementer guidance.** Reset alone leaves the
same eligibility error in five explicit source-level traces and does not clear the independent totals
in Lighthouse and Teku. Neither rule is required to make the baseline mathematically consistent;
both together are preferable as explicit boundary behavior that porters can test without giving
obsolete F−1 inputs a meaning in PQ. Keep the 15/26/15 reward formulas and their existing rounding.
The owners must decide whether this narrower boundary risk is worth the skipped slashed penalties
and delayed justification. If they reject that cost, keep the baseline plus the same cache and
eligibility guidance; do not describe reset alone as resolving the surveyed traps.

Proposed implementer note for adoption of both rules:

> Select reward weights and derived flag-weight lists by the fork of the state being processed,
> preserving 14/26/14 and sync 2 for historical pre-PQ processing and using 15/26/15 and sync 0 for
> PQ. At the upgrade, reset both participation lists and invalidate independently cached membership,
> participation totals, effective balances and reward inputs affected by the upgrade. Rebuild them
> from the upgraded registry and attesting sets before any block or epoch reader uses them. Keep
> all-active issuance stake, current and previous attesting stake, and core stake distinct; resetting
> flags or checking an unchanged epoch or seed is not evidence that a cache is valid.
>
> At the end of the upgrade epoch F, apply no flag rewards, flag penalties, inactivity penalties or
> inactivity-score updates. Weigh justification with zero previous and current target balances,
> retaining the prescribed bit/checkpoint rotation. This also suppresses the baseline's penalties
> on eligible slashed validators for this pass and delays justification of F. Other epoch operations,
> including slashings processing, still execute. Implement the same boundary rule in unrealized
> checkpoint calculations and reward reporting that bypass the epoch-processing entry point.
>
> From F+1 onward, eligibility uses the previous attesting set plus the specified slashed exception.
> F's blocks already require upgraded issuance inputs, fork-selected weights and the attestation
> target epoch's orbit scale with the specified integer rounding. The boundary guards do not repair
> these inputs or permit F−1 attestations in PQ blocks. PQ pays no sync or payload-attestation
> inclusion rewards, and inactivity penalties are not orbit-scaled. Historical reports retain
> their processing fork; reports for F−1 must reflect the skipped settlement at F's end.

If the baseline or reset-only alternative is chosen, replace the note's skip paragraph with the
baseline rule: eligible slashed validators still receive PQ-weighted penalties and inactivity
updates at F's end, and F's votes may justify F there. For the baseline, also retain the serialized
flags rather than instructing a reset; membership filtering must make the old flags ineffective.
The remaining cache and fork-dispatch guidance applies unchanged.
The [existing cache-guidance finding](../findings/2026-12-11-upgrade-cache-guidance-dropped.md) and
[weight finding](../findings/2026-12-11-fork-dependent-reward-weights.md) already track these concerns;
this record adds no duplicate finding and does not change their disposition.

Useful boundary checks for implementers include a participating ordinary validator, an eligible
slashed validator with positive score, an ineligible slashed validator at the withdrawal boundary,
both leak states, S different from T, a changing orbit with P different from T, and unequal source
and head participation. Check the last Heze and first two PQ epoch ends, F's first included
attestation, historical API queries, and the same state reached by continuous processing versus
reconstruction. These are proposed cases, not tests executed here.

## Open questions

- Obtain the owners' decision on the reset and skip behavior. Neither recommendation is an adoption.
- Specify PQ reward-API epoch semantics and the ideal-reward convention; a sync error policy and
  historical-query behavior must be explicit. API compatibility work is outside this task's code scope.
- Recheck EthLib's landed head after #151 and PR #8 complete. The inspected head still uses 15/27/14;
  this record does not certify the pending branch or its gates.
- No new source-reading result here is a full-transition reproduction. The required record check
  validates record structure and disclosure rules, not the consensus behavior described.
