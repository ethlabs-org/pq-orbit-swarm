---
kind: analysis
title: For upgrade-epoch fork-choice weights, no special rule is never easier to attack with a late sibling than the three weighting trials and errs on an honest chain only above about 10% core turnover, while mainnet's worst epoch in 90 days moved 0.5% of seat holders; the choice is open
status: draft
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: ethlabs-org/consensus-specs@cfc4b08e859146f01dfc890190dbc1acfaab2aef, ethlabs-org/consensus-specs@feb67d73065c47ef63f6718e8b54e6ab805242cd, ethlabs-org/consensus-specs@46043d44526d68d570a92086598a03ae3093e474, ethlabs-org/consensus-specs@1b7b241f2718f24b63907a3e0e8370485b90f949, ethlabs-org/consensus-specs@6348a63442c063bf2d9da4d4975cc463e0ebceb8, ethlabs-org/consensus-specs@7093c2e70d34414e3bb8593d55a994d2f71ab23b, ethlabs-org/consensus-specs@102fbb5f47baadd842f80004f0ca2d5fecbcb29e, ethlabs-org/consensus-specs@26eddeda722c9e96bdbc414b478e0968f366b7cf, ethlabs-org/consensus-specs@d05f24e2e344c54473b48b24816dd76e32cc8952, ethlabs-org/consensus-specs@2321d061b33b79074dae93f848fcc5c549933107, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-spec-rationale-fork-choice.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, ethlabs-org/consensus-specs@f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef, ethlabs-org/consensus-specs@173a4fe6085a277561f0a2cba794b84e023af577
updated: 2026-12-11
---

## Question

The PQ upgrade happens at the first slot of epoch F. Until the justified checkpoint J reaches F, fork choice weighs
votes with a core read from J's state, which misses whatever F−1's blocks after J's block changed. Two questions:

1. How much does the core really turn over in one F−1 epoch? Measured on mainnet, with the cap arithmetic as a bound.
2. Which rule for weighing the votes of epoch F while J < F holds up best, both against an attacker with a late
   sibling block and on an honest chain? The options are: accept the gap, weigh by the vote's target state, count only
   validators in both cores, take membership from the target and balance from J, or add no special rule on top of
   checkpoint states upgraded at F.

This record goes deeper than [upgrade-boundary](2026-12-10-upgrade-boundary.md) §3. **Which rule, if any, is an
owner's choice (fradamt), and it is still open.** Nothing below is decided.

**Update: the spec at f7dcb5cba (read, not rerun).**
[f7dcb5cba](https://github.com/ethlabs-org/consensus-specs/commit/f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef) removes the
store upgrade described under "What the spec does at 2aef45d3d" below. Blocks from before F keep their Heze states,
and a new `get_checkpoint_state` reads a checkpoint before F as `(F, root)`: its block's state processed across the
upgrade to F's first slot, cached under that key. B's at-F upgrade
([173a4fe60](https://github.com/ethlabs-org/consensus-specs/commit/173a4fe6085a277561f0a2cba794b84e023af577), a
cherry-pick of feb67d730) gives a checkpoint before F the same state, its block's Heze state processed to F and
upgraded there, stored under the checkpoint's own key. So for the weights, by reading, the spec now is option B: J's
core formed as the upgrade forms it from J's block state, ties by F's seed as that state computes it, J's balances, pre-F latest messages kept,
boost and reorg thresholds from J's core, and no weighting rule. Two differences from B's trees remain, both outside
the weighting functions: B's trial still upgrades block states, so committees of F−1 slots read from block states
(PQ's `is_head_weak` for an F−1 head, fast confirmation's `get_slot_committee`) were empty on B and are Heze's at
f7dcb5cba; and 173a4fe60 also moves F's shuffling dependent root to the last block before F
(`compute_shuffling_lookahead_start_slot`), which f7dcb5cba does not, so the proposer boost of F's first block can
differ (upgrade-boundary §6). The runs below were made on B's trees and were not rerun at f7dcb5cba; cells that
involve equivocations in F−1 slots or F's first proposer's boost may differ. Ties at the cut: F's seed reads the RANDAO mix of F−2,
which J's block state holds in final form only when J = F−1, so B's (and now the spec's) removal of the tie-break
mismatch holds by reading for J = F−1, the common honest case and the case the tie run covered, and the mismatch can
remain for J ≤ F−2; this applies to B's trees as well. This record's status and the owners'
choice between B, a rule on top of it, or a finalized-epoch activation are unchanged.

## Method

**Spec.** Read `fork-choice.md`, `fork.md`, `beacon-chain.md` and Heze's `beacon-chain.md` at 2aef45d3d, the head of
`pq-orbit`. The weighting functions (`get_attestation_score`, `calculate_committee_fraction`, `is_head_weak`,
`store_target_checkpoint_state`, `upgrade_store_states`) behave as at 30c8fc45e, the pin of upgrade-boundary.
`git diff 30c8fc45e 2aef45d3d` shows only helper splits and shortened notes in them.

**Trees.** Every option except the first is a public trial branch on ethlabs-org/consensus-specs, unmerged. The runs
used the SHAs in the "Run at" column. The trial stack has since been carried onto 2aef45d3d: the no-rule base and the
target-state branch have new heads. A compare of the no-rule base's old and new heads shows no change to any weighting
function. The intersection and justified-balance branches were not carried over and still sit on the older
target-state head.

| Option | Branch | Run at | Current head | Spec size |
| --- | --- | --- | --- | --- |
| A. Accept the gap (spec today) | `pq-orbit` | 2aef45d3d (read) | [2aef45d3d](https://github.com/ethlabs-org/consensus-specs/commit/2aef45d3df72e8731ab5ae826485d18d6bd78667) | 0 |
| B. No special rule, checkpoint states upgraded at F | `pq-fast/gloas-min-ring-v3-slashing-budget-trial` (the trial stack below any weighting rule; the at-F upgrade is [feb67d730](https://github.com/ethlabs-org/consensus-specs/commit/feb67d73065c47ef63f6718e8b54e6ab805242cd), +39/−60 fork-choice lines) | [46043d445](https://github.com/ethlabs-org/consensus-specs/commit/46043d44526d68d570a92086598a03ae3093e474) | [1b7b241f2](https://github.com/ethlabs-org/consensus-specs/commit/1b7b241f2718f24b63907a3e0e8370485b90f949) | 0 over the at-F upgrade |
| C. Target-state weights | `pq-fast/gloas-min-ring-v3-f-weights-trial`, first as [6348a6344](https://github.com/ethlabs-org/consensus-specs/commit/6348a63442c063bf2d9da4d4975cc463e0ebceb8) | [7093c2e70](https://github.com/ethlabs-org/consensus-specs/commit/7093c2e70d34414e3bb8593d55a994d2f71ab23b) and [4f9167429](https://github.com/ethlabs-org/consensus-specs/commit/4f9167429da88f8943e15b3856bb6d65fe912cd3); [102fbb5f4](https://github.com/ethlabs-org/consensus-specs/commit/102fbb5f47baadd842f80004f0ca2d5fecbcb29e) differs from 7093c2e70 only by prose | [26eddeda7](https://github.com/ethlabs-org/consensus-specs/commit/26eddeda722c9e96bdbc414b478e0968f366b7cf) | +79 fork-choice lines over B |
| D. Intersection | `pq-fast/gloas-min-ring-v3-f-weights-intersection-trial`, one commit on C | [d05f24e2e](https://github.com/ethlabs-org/consensus-specs/commit/d05f24e2e344c54473b48b24816dd76e32cc8952) | same | +28/−25 over C |
| E. Target membership at justified balances | `pq-fast/gloas-min-ring-v3-f-weights-jbalance-trial`, one commit on C | [2321d061b](https://github.com/ethlabs-org/consensus-specs/commit/2321d061b33b79074dae93f848fcc5c549933107) | same | +154/−14 over C |
| E′. As E, with boost and reorg thresholds from J's core | local patch on 2321d061b, not pushed | patch | none | E −104/+3 (about 118 lines over B, inferred from the patch) |

**Runs.** Pyspec on the minimal preset, with harnesses written for separate reviews (three independent, one extending
another). Each imports only consensus-specs' generic test helpers, not the trials' own test helpers. Common settings:
Heze from genesis, F = 5, so F−1 is slots 32–39, F is 40–47 and F+1 is 48–55. `CORE_SIZE` 32, `ORBIT_SIZE` 16, 64 to
80 validators with compounding credentials, BLS and XMSS checks off. The comparison of all five trees used one layout:
80 validators, 0–47 registered at 32–60 ETH (J's core is 32 of them), 48–79 unregistered at 64 ETH. In that layout
slot 40's J-core voters hold 306 ETH.

- **Chain view.** The same store with J's state replaced by the honest chain's own checkpoint state at F, every vote
  at that state's core and balance. A "departure" is a slot where a tree's head, boost, `get_proposer_head` decision
  or split-vote outcome differs from the chain view.
- **Honest-chain cells.** 12 routes of turnover after J's block: registrations, exits, slashings, consolidations,
  top-ups, partials, and J = F−2. Each route has three perturbations: a late head judged by `get_proposer_head` at the
  next slot, a proposer building on the parent of an honest timely block, and two late siblings with split votes.
  That gives 92 cells per tree.
- **Attack cases.** A sibling of the last F−1 blocks is withheld and released at F's first slot. It is backed by votes
  of slot 40's committee, by merges or registrations carried only on the sibling, by committee re-draws, or by the
  honest branch's own late registrations.

**Mainnet turnover.**
- **Registry:** the beacon state at finalized slot 15,841,664 (epoch 495,052; 2,422,032 validators), from a public
  beacon API.
- **Window:** 90 days, epochs 474,802–495,051 (20,250 epochs, 645,640 canonical blocks).
- **Operations:** the public ethpandaops Lab API tables `fct_validator_event`, `fct_epoch_summary_canonical` and
  `fct_validator_operation_daily`.
- **Check:** 360 blocks were read directly (300 at random, 60 at the busiest slots), and all 359 that exist matched
  the table counts.
- **Operator labels:** ethseer's.
- **Caps:** the mainnet presets. Those used here are unchanged at 2aef45d3d: `pq.yaml` changed only `PTC_SIZE_PQ` and
  added `MAX_ATTESTATIONS_PQ`.

**Mainnet arithmetic.** For the honest chain, a model of the three predicates (late-head parent strength, a block
against one slot's boost, split siblings) over committees of 256. It draws the 2,048 orbit and the 32 slots for 2,000
epochs per cell. It runs on populations taken from a mainnet snapshot: today's validators (cap 2,048), and plateau and
forecast populations with merges at 4,096 and 8,192. This is a model, not a pyspec run on the mainnet preset.

## Result

### What the spec does at 2aef45d3d

*Superseded at f7dcb5cba for the store upgrade and checkpoint states (see the update under Question); the weights
below then read J's state at F, as B does. Kept as it stood at 2aef45d3d:*

- **Store upgrade.** From F's first slot, `on_tick_per_slot` upgrades every Heze state in the store
  ([fork-choice.md:68-70](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L68-L70),
  [`upgrade_store_states`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L340-L364)).
- **Checkpoint states.** A checkpoint state of an epoch before F is its block's state processed to that epoch and
  upgraded there, in its own epoch
  ([`upgrade_state_for_fork_choice`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L320-L338),
  [`store_target_checkpoint_state`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L408-L426)).
- **Weights.** While J < F, `get_attestation_score` counts the latest messages of the unslashed core of J's epoch,
  formed from the registrations up to J. Each counts at its effective balance in J's state
  ([`get_fork_choice_indices`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L530-L543),
  [`get_attestation_score`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L545-L570)).
  Latest messages from before F keep counting. New attestations with a target before F are rejected
  ([fork-choice.md:436-438](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L436-L438)).
- **Thresholds.** Proposer boost and both reorg thresholds are fractions of the stake of J's core
  ([`calculate_committee_fraction`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L572-L589),
  [`is_head_weak`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L591-L621)).
- **Ties.** J's state ranks ties at the core's cut with its own epoch's seed
  ([`get_core_rank`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1477-L1488)).
  The chain ranks F's core with F's seed, with no entry budget
  ([`compute_upgrade_attesting_set`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork.md#L438-L458)).
- **No weighting rule for F is in the spec, and the gap is no longer described in it.** The introduction that
  described it at 30c8fc45e was cut by
  [cfc4b08e8](https://github.com/ethlabs-org/consensus-specs/commit/cfc4b08e859146f01dfc890190dbc1acfaab2aef)
  ("shorten fork-choice notes"). Its text is kept in [spec-rationale-fork-choice](2026-12-10-spec-rationale-fork-choice.md).

### The options in plain terms

| Option | Whose votes count for an F vote while J < F | At what balance | Pre-F latest messages | Boost and reorg thresholds |
| --- | --- | --- | --- | --- |
| A. Accept the gap | J's core, formed in J's epoch with J's seed | J's | kept | J's core |
| B. No special rule | J's core, formed as an upgrade at F would form it from J's block state, ties by F's seed | J's | kept | J's core |
| C. Target-state | the core of the vote's own target checkpoint state, that is, its branch's state at F | the target state's | dropped from F's second slot | J's core |
| D. Intersection | validators in both J's core and the target state's core | J's | dropped from F's second slot | J's core |
| E. Justified balances | the target state's core | J's | dropped from F's second slot | the same voters on the judged block's chain, at J's balances |
| E′ | as E | J's | as E | J's core |

**How they differ.** A and B differ only in how J's state is upgraded. In a run with 140 candidates tied for 100
seats, J's core under B equalled the chain's core, so B removes the tie-break mismatch that A has (for J = F−1 only;
see the update under Question) (described in
upgrade-boundary §4). Every weighting trial C to E′ sits on top of B.

**Code.** On the trial branches the rules are:
- C: `get_attestation_score_by_target` ([102fbb5f4 fork-choice.md:792-808](https://github.com/ethlabs-org/consensus-specs/blob/102fbb5f47baadd842f80004f0ca2d5fecbcb29e/specs/_features/pq/fork-choice.md#L792-L808)).
- D: the predicate `is_in_target_core` ([d05f24e2e fork-choice.md:796-813](https://github.com/ethlabs-org/consensus-specs/blob/d05f24e2e344c54473b48b24816dd76e32cc8952/specs/_features/pq/fork-choice.md#L796-L813)).
- E: `is_upgrade_weighting`, `get_attestation_score_by_target` and `calculate_fork_choice_committee_fraction`
  ([2321d061b fork-choice.md:790-806](https://github.com/ethlabs-org/consensus-specs/blob/2321d061b33b79074dae93f848fcc5c549933107/specs/_features/pq/fork-choice.md#L790-L806),
  [:871-881](https://github.com/ethlabs-org/consensus-specs/blob/2321d061b33b79074dae93f848fcc5c549933107/specs/_features/pq/fork-choice.md#L871-L881),
  [:893-912](https://github.com/ethlabs-org/consensus-specs/blob/2321d061b33b79074dae93f848fcc5c549933107/specs/_features/pq/fork-choice.md#L893-L912)).
- B: no rule. Its `get_attestation_score` is the spec's
  ([46043d445 fork-choice.md:744-763](https://github.com/ethlabs-org/consensus-specs/blob/46043d44526d68d570a92086598a03ae3093e474/specs/_features/pq/fork-choice.md#L744-L763)).

**Dropped earlier,** and in [LESSONS.md](../../LESSONS.md):
- proposer boost alone during F, since every F slot becomes reorgable by its proposer;
- dropping pre-F messages at F's first tick, since at that slot no F votes exist yet and every weight is 0.

**Not proposed:** a lookahead for F's set. It needs state Heze does not keep, or a freeze of registrations in Heze.

### 1. Core turnover in one F−1 epoch at mainnet (measured)

**A seat changes in F−1 when a J-core member leaves the chain's core between J's block and F.**
- **Exits and consolidation sources** count at inclusion: voluntary exits, full-exit withdrawal requests, and
  consolidation sources. Heze removes the registration of a validator that starts an exit or a consolidation
  ([heze/beacon-chain.md:329-375](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/heze/beacon-chain.md#L329-L375)),
  and the upgrade exits every unregistered validator
  ([fork.md:35-41](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork.md#L35-L41)).
- **Partial withdrawals** count only when an earlier-queued one is swept in F−1 and its drop crosses the core's cut. A
  partial requested in F−1 matures at least 261 epochs later.
- **Window:** with J = F−1, 31 blocks follow J's block.
- **Two lenses:** "every exit a seat" counts every exit and consolidation source against the 6,144 seats, whatever
  its balance. "Seat holders" counts only validators at or above today's cut, the 6,144th largest effective balance:
  1,892 ETH.

| Turnover of the 6,144 seats | Mean | Median | p99 | Worst observed | Cap bound |
| --- | ---: | ---: | ---: | ---: | ---: |
| One epoch, every exit a seat | 0.22% (13.8) | 0 | 2.8% (174) | **9.3% (574)**; 9.0% (556) in the 31 blocks after the first slot | 17.15% (1,054); 21.19% (1,302) with swept partials |
| One epoch, seat holders only | 0.0006% (0.037) | 0 | 0 | **0.52% (32)** | same |
| One block, every exit a seat | 0.007% (0.43) | 0 | 0.11% (7) | 0.34% (21) | 0.55% (34) |
| One block, seat holders only | 0.00002% | 0 | 0 | 0.26% (16) | same |

- **What filled the worst epochs.** Epoch 493,967 had 512 voluntary exits and 62 consolidations, almost all from 32-ETH
  validators that cannot hold a seat. Of 279,650 exits and consolidation sources in the window, 742 came from
  validators above today's cut: 535 consolidation sources, 122 voluntary exits, 45 full exits, and 40 partials crossing
  the cut. 37% of epochs had any departure in the first lens, 0.76% in the second.
- **The caps bind, on small validators.** The 16-a-block voluntary exit cap was full in 4,351 blocks. The 2-a-payload
  consolidation cap was full in 80,285 blocks (12.4%).
- **Cap arithmetic.** Per F−1 epoch: 496 voluntary exits, plus 496 withdrawal requests (full exits and partials share
  16 a payload), plus 62 consolidations, plus 248 earlier-queued partials swept on full parents, is 1,302 seats.
  Adding 16 top-ups an epoch gives the 1,318 in upgrade-boundary §3. Both are upper bounds.
- **The pool above the cut.** 15,562 active validators hold more than 106 ETH and 11,471 more than 794 ETH, all with
  0x02 credentials; 6,216 hold at least 1,892 ETH. Three operator labels hold 70% of today's top seats (Lido 34.7%,
  BitMine 26.6%, Binance 8.5%); see [nakamoto coefficient](2026-12-10-nakamoto-coefficient.md).

**Not measured:** PQ registrations and key merges (1,024 requests a payload) do not exist on mainnet yet, and the
window had no slashings. Registration is the one source that can move many seats in one block: 6 payloads can
replace the whole core. It is concentrated in a few large operators. Also not measured: turnover over two epochs
(J = F−2), and the population at F after merges, where core members are larger and a larger share of exits would hit
the core (the first lens bounds that case). Today's cut is applied to the whole window.

### 2. A late sibling at F's second slot (run, minimal)

Layout as in Method: slot 40's J-core voters hold 306 ETH (6 voters). "Moves" means the sibling is the head at slot 41.
In every run that moved it, F's blocks built on the sibling were orphaned at F+1's first slot. There the viability
filter drops the sibling's chain, whose voting source is F−2 while J is F−1.

| Case | C. Target-state | D. Intersection | E. Justified balances | B. No rule |
| --- | --- | --- | --- | --- |
| Majority of slot 40's J core (174 ETH) votes a sibling that forks off 4 honest F−1 blocks | moves | moves | moves | **stays** (A 584 vs 174) |
| Smallest stake that moves the head, sibling forks off 4 / 3 / 2 / 1 honest F−1 blocks | ≤174 / ≤174 / ≤174 / 157 | same | same | 453 / 259 / 206 / 157 |
| Honest branch's own late registrations displace J-core members (k = 8, 16, 24, 32 registrants) | stays | **moves with 85, 115, 58, 42 ETH** | stays | stays (smallest that moved: 463–521) |
| Vote for the honest block's empty payload, no withheld block (k = 32) | stays | **moves** (42 ETH) | stays | stays |
| Merge carried only on the sibling (target 474 ETH there, 38 in J) | **moves** | closed (0) | closed (38) | closed (0) |
| Registrant carried only on the sibling (400 ETH) | **moves** | closed (0) | **moves** | closed (0) |
| Sibling-only registrations re-draw slot 40 to hold more J-core members | +87 ETH counted | same | same | same; stays (A 758) |
| Whole J core exits after J's block; F built on the voted branch B | B from 41 | holds the phantom branch through F if its root is higher | B from 41 | **holds the phantom branch through F in either root order** |
| A store that saw nothing before F differs from on-time stores after slot 40 | never | never | never | **at slot 41 for 1–3 slots** with a slot-40 J-core majority for a sibling; all of F after a whole-core exit |

Why B holds where C, D and E move: B keeps the F−1 votes, so a sibling must also outweigh the honest J-core votes for
every F−1 block it orphans. C, D and E drop pre-F messages from F's second slot, so only slot 40's votes protect F−1's
tail. When the sibling orphans only F−1's last block, the slot-31 votes for it are refused at F anyway, and all four
need the same 157 ETH.

**At mainnet (arithmetic).** Let S be the J-core stake of one slot: about 383k ETH today, 786k and 1.22M ETH at the
4,096 and 8,192 plateau populations.

| Option | Stake a late sibling needs at slot 41 |
| --- | --- |
| C | about S/2 (191k ETH today). Sibling-only merges add up to 8,192 ETH of weight per merged validator, not bounded by churn |
| D | about S/2, falling toward one small vote as the honest branch's own F−1 blocks displace J-core members. An attacker can cause that displacement with its own late registrations, at no risk |
| E, E′ | more than (S − R)/2, where R is the attacker's sibling-only registrants counted in slot 40: about 65,536 ETH expected per late block (1,024 registrants at up to 2,048 ETH, 1 in 32 in slot 40). About 159k ETH today for one block. The registrants are exited at the upgrade if the attack fails |
| B | about S/2 if the sibling orphans only F−1's last block, about (n − 1)·S if it orphans n ≥ 2 blocks; with stake spread like everyone's, n/(n + 1) of J's core |

**Not closed by any option:** a majority of slot 40's J-core stake for a sibling that drops only F−1's last block.
That is a late-block race, not a weighting problem.

### 3. The honest chain (run on minimal, then a mainnet model)

| | C | D | E | E′ | B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Departures from the chain view, of 92 cells | 1 | 19 | **0** | 1 | 14 |
| Smallest turnover with a departure (of 32 J-core seats) | 32 | 4 | none | 32 | 8 |

**No departures without turnover.** No option departs on a route without turnover (0 of 11 cells).

**B's departures.** 8 of B's 14 are `get_proposer_head` keeping a late head that the chain view reorgs: the parent's
two slots of counted votes fall under 160% of J's committee weight. That forgoes an honest reorg and does not harm
safety. Of the rest, 2 reorg a late head the chain view keeps, 3 are a boosted block winning or losing against the
chain view, and 1 is a split vote. Three cells depart on B alone. They come from displaced J-core members drawn into
the chain's orbit, which still vote and count on B. At minimal that is most of them. At mainnet, where the orbit is
2,048 drawn from 91,000–681,000 candidates, it is 0.3–2.2%.

**D's departures.** D departs in all three ways (late heads kept 10, boosted reorgs won 7, split votes 2), because it
counts less weight against thresholds that stay fractions of J's whole core.

**Mainnet model for B.** Per perturbed late-head cell, the share of cells where B differs from the chain view, by the
share of J's core gone between J's block and F:

| Population | Route | 0 / 2 / 5% | 10% | 12% | 15% | 20% |
| --- | --- | --- | --- | --- | --- | --- |
| Today (cap 2,048) | exits | 0 | 0.03% | 0.19% | 3.4% | 49.9% |
| Today | registrations | 0 | ≤0.01% | 0.10% | 2.1% | 38.5% |
| Plateau, merge at 4,096 | exits | 0 | 0.02% | 0.19% | 3.8% | 51.0% |
| Plateau, merge at 8,192 | exits | 0 | 0.13% | 0.90% | 8.0% | 46.7% |
| Forecast, merge at 8,192 | exits | 0 / 0 / 0.01% | 0.54% | 2.7% | 12.4% | 50.2% |
| 8,192 populations | registrations | 0 everywhere: displacing the smallest members removes only 1.6–6.5% of the stake at 20% of seats | | | | |

Boosted reorgs and split votes never departed at 20% or less on B. On D the mainnet thresholds are about 20% of J-core
stake gone for `get_proposer_head` and 60% for boost, each ±5 points. C and E have no departures from their weights.

### 4. Turnover against the options (inferred)

- **Measured turnover is below where B starts to err.**
  - **Seat holders:** at most 0.52% in any epoch of 90 days, where B's model shows no departures up to 5% and
    0.01–0.5% of cells at 10%. Today's seat holders hold 1,892–2,048 ETH each, so seat and stake shares are within
    about 8% of each other.
  - **Every exit a seat:** the worst epoch was 9.3%, but that lens counts 32-ETH validators that hold no seat.
- **What the data cannot show is a late registration rush.** It is the only route that can move more than a few
  percent of the core in one F−1 epoch. Since registrations come mostly from a few large operators, asking them to
  register early is an operational lever.
- **Weak spots that grow with turnover:**
  - B: the phantom lock, the late importer, and late heads kept.
  - D: displacement and every honest-chain departure.
  - C: none from turnover; it is attackable through merges at any turnover.
  - E: a sibling-only registrant, at the attacker's own stake.

### Summary

| | A. Accept | B. No rule | C. Target-state | D. Intersection | E. Justified balances | E′ |
| --- | --- | --- | --- | --- | --- | --- |
| Late sibling, 1 F−1 block dropped | as B, plus tie mismatch (inferred) | S/2 | S/2 | S/2 or less | (S − R)/2 | (S − R)/2 |
| Late sibling, n ≥ 2 blocks dropped | as B | (n − 1)·S | S/2 | S/2 or less | (S − R)/2 | (S − R)/2 |
| Cheap route left open | tie mismatch at the cut | none found | sibling-only merge | displacement by honest registrations, one small vote | sibling-only registrant at its own stake | same as E |
| Honest-chain departures (of 92) | not run on this layout | 14, from about 10% turnover at mainnet | 1 | 19 | 0 | 1 |
| Phantom lock after a whole-core exit | yes | yes, either root order | no | one root order | no | no |
| Late importer differs | not run | yes, 1–3 slots, or all of F | no | no | no | no |
| Fork-choice lines over B | none; lacks B's at-F upgrade | 0 | +79 | +82 net | +222/−3 | about 118 net (inferred) |

## What it means for the spec

- **The rule for F's votes while J < F is an owner's decision (fradamt) and is open.** Candidates:
  - A: keep the spec.
  - B: land the at-F upgrade of checkpoint states with no weighting rule.
  - E or E′: land one on top of B.
  - Make the upgrade activate only once an epoch shortly before it is finalized.
- **The analysis leans toward B, undecided.** It is mainnet's own rule (weights from the justified state, with
  validators that left since J still counting and newcomers not counting). It is never easier to attack with a late
  sibling than C, D or E. It is the smallest. It errs on an honest chain only above about 10% turnover, and then only
  by keeping a late head. The fallback named in that analysis is E′, if late registrations are expected to move 10% or
  more of the core's stake in F−1. These are recommendations, not decisions.
- **The analysis has moved since upgrade-boundary §3.** That section names E as the latest recommendation. The
  comparison with B came after it, and it changes that recommendation, not the facts in §3.
- **B removes A's tie-break mismatch** (upgrade-boundary §4) by run, for J = F−1; for J ≤ F−2 it can remain, since
  F's seed then comes from a non-final F−2 mix (update under Question). All of C to E′ inherit that from B.
- **If A stays, the spec no longer tells implementers about the gap,** since cfc4b08e8 cut the note. Restoring one
  sentence pointing to the stale justified core may be worth it.

## Open questions

- Turnover from PQ registrations and key merges in F−1, which mainnet cannot show yet, and whether large operators
  will register early enough.
- Turnover over two epochs (J = F−2), and at the population after merges.
- Mainnet-preset pyspec runs of any option; the mainnet figures are arithmetic and a model.
- Whether 2^30 committee re-draws fit between F−2's last block and the attacker's last F−1 block.
- Whether gossip relays the attacker's votes in the displacement and re-draw runs; they are valid in `on_attestation`
  against the sibling's committees.
- B's late-importer divergence on clients, and fast confirmation under each option. No client was run.
