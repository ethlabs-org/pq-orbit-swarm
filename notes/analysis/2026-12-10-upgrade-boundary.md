---
kind: analysis
title: At the upgrade epoch the spec fixes the attesting sets and queues and documents the stale justified core in fork choice; further fixes sit on unmerged trial branches
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethlabs-org/consensus-specs@476f6dc5068071ce2276b2fed4f8bd48c3e8d226, ethlabs-org/consensus-specs@a5e2fd1458939e784acf221a68774e9f31e30f55, ethlabs-org/consensus-specs@f05e3d03eb7d6f00971f7f5c05ed69373c90c24d, ethlabs-org/consensus-specs@1de0a7d225844bcec3031c256619ac7637542a95, notes/analysis/2026-12-11-fcr-core-proof-plan.md, ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@abc758c06e7b7675a366f160f42692a5a6a8773c, ethlabs-org/consensus-specs@5c920fa96b49ebfc7a82ab1d47891960170ab6fc, ethlabs-org/consensus-specs@a8b0e5ed63eca81e03eada2e77130bee3a79f6e1, ethlabs-org/consensus-specs@8044f561268c099f66e5a1c2068cbc721a00da29, ethlabs-org/consensus-specs@01c5c89433cd1c4602b5d08104ece6adb996987a, ethlabs-org/consensus-specs@c7cd5894fb4e2425e8ba03b079c762d4bd75c883, ethlabs-org/consensus-specs@6f5b4e691eb1df8711cd62ee0f10efb0f7e9d52a, ethlabs-org/consensus-specs@bc3da1f9e931ef46b6aa9d6d42970265a7729ad9, ethlabs-org/consensus-specs@7751f961b0d6f975b4f127587d4bf01c702b80f7, ethlabs-org/consensus-specs@2321d061b33b79074dae93f848fcc5c549933107, ethlabs-org/consensus-specs@d05f24e2e344c54473b48b24816dd76e32cc8952, ethlabs-org/consensus-specs@6348a63442c063bf2d9da4d4975cc463e0ebceb8, ethlabs-org/consensus-specs@2e6e65eb5aa8ae3c71b7742009f97cc9873ce426, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-11-upgrade-epoch-fork-choice-weights.md, notes/analysis/2026-12-10-spec-rationale-fork-choice.md, ethlabs-org/consensus-specs@cfc4b08e859146f01dfc890190dbc1acfaab2aef, ethlabs-org/consensus-specs@f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef, ethlabs-org/consensus-specs@173a4fe6085a277561f0a2cba794b84e023af577
updated: 2026-12-11
---

## Question

The PQ upgrade happens at the first slot of epoch F. Before it, Heze weighs BLS votes of its whole active set; from it
on, a core and an orbit sign with XMSS keys. Which problems sit at that boundary, how is each fixed, and is the fix in
the spec at 30c8fc45e, on a trial branch, or still open?

## Method

- Read [fork.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/fork.md),
  [fork-choice.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/fork-choice.md),
  [p2p-interface.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/p2p-interface.md)
  and [validator.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/validator.md)
  at 30c8fc45e, and the commit history behind them.
- Read the trial branches that exist on ethlabs-org/consensus-specs (the `pq-fast/gloas-min-ring-v3-*` stack, built on
  an ancestor of 30c8fc45e and not merged) to say exactly what each proposes. "Trial" below means one of these.
- Behavioural figures come from earlier pyspec runs on the minimal preset (64 validators, `CORE_SIZE` overridden to 32
  in the tests, where `configs/minimal.yaml` sets 6,144; F = 5, so F−1 is slots 32–39 and F is slots 40–47) with mainnet
  arithmetic for bounds, and from client code runs where named. They were run on ancestors of 30c8fc45e whose rules for
  the case in question are the same, unless stated.

## Result

### Status at 30c8fc45e

| # | Issue | Fix | Status |
| --- | --- | --- | --- |
| 1 | F−1 belongs to Heze | Upgrade writes an empty attesting set for F−1 | **In spec** ([abc758c06](https://github.com/ethlabs-org/consensus-specs/commit/abc758c06e7b7675a366f160f42692a5a6a8773c)); flag reset and end-of-F skip are trials |
| 2 | Cores of F and F+1 without an entry budget | Top 6,144 at F, ties by F's seed; F+1 keeps F's core | **In spec** ([5c920fa96](https://github.com/ethlabs-org/consensus-specs/commit/5c920fa96b49ebfc7a82ab1d47891960170ab6fc), [a8b0e5ed6](https://github.com/ethlabs-org/consensus-specs/commit/a8b0e5ed63eca81e03eada2e77130bee3a79f6e1)) |
| 3 | Fork choice while the justified checkpoint J is before F: stale core, phantom and missing votes | Store upgrade and pre-F target rejection in spec; vote weighting rule | **Gap documented in spec (the note was cut at 2aef45d3d, behaviour unchanged); no weighting rule landed.** Three alternatives on trials, plus no rule on checkpoint states upgraded at F; an owner's choice, open ([comparison](2026-12-11-upgrade-epoch-fork-choice-weights.md)). *Since [f7dcb5cba](https://github.com/ethlabs-org/consensus-specs/commit/f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef): the store upgrade is gone; checkpoint states before F are read lazily at F (`get_checkpoint_state`), which by reading is the comparison's "no rule" option; no weighting rule; the phantom and missing votes remain* |
| 4 | Tie-break mismatch at the core's cut while J < F | None in spec | **Documented, open.** *Since f7dcb5cba, gone by reading for J = F−1, the common honest case and the case the trial run covered (not rerun); can remain for J ≤ F−2, since F's seed reads F−2's RANDAO mix, which J's block state holds in final form only when J = F−1* |
| 5 | Fast confirmation across the upgrade | Do not confirm until J ≥ F | **Prose in spec** ([c7cd5894f](https://github.com/ethlabs-org/consensus-specs/commit/c7cd5894fb4e2425e8ba03b079c762d4bd75c883)); code guard is a trial. *Since f7dcb5cba: pre-F committees are read from Heze states, no longer empty, and the prose is gone; the code guard is still a trial. Run at f7dcb5cba: the known wrong confirmation does not reproduce without a guard (§5); core drift while J < F untested.* **Decided (fradamt, 2026-12-11): no guard; the trial guard is dropped.** Core drift while J < F stays open |
| 6 | Reorg at F's first slot after an equivocating last F−1 proposer | `get_proposer_head` returns the head at F's first slot | **Not needed at 30c8fc45e**; trial, needed only with the trial's at-F dependent root |
| 7 | PTC across the upgrade, and PTC equivocation | Window cut to 128 in spec; IGNORE guard and equivocation handling | **Cut in spec; both fixes are trials** |
| 8 | Seed-keyed committee caches | PQ seed domains for committees and proposers | **Client rule in spec; seed domains are a trial** |
| 9 | Proposers of F | Spec recomputes them from registered validators; alternative keeps Heze's | **Recompute in spec**; keeping Heze's proposers is a trial we recommend |
| 10 | Cross-fork votes, slashings and bids | Pre-F targets rejected; bids for F ignored | **Votes in spec**; bid guard is a trial; Heze evidence after F is open |
| 11 | Queues | Exit queue restarts, consolidation queue carried | **In spec** ([8044f5612](https://github.com/ethlabs-org/consensus-specs/commit/8044f561268c099f66e5a1c2068cbc721a00da29)) |

Client implementation traps at the same boundary (carried caches, duty roots, totals) are in
[client traps at the fork](2026-12-10-client-traps-at-the-fork.md).

### 1. F−1 is Heze's epoch

**Problem.** The PQ state holds attesting sets for the previous, current and next epoch, but F−1 had no attesting set:
Heze's whole active set voted in it, with BLS.

**Fix (in spec).** `upgrade_to_pq` writes an explicit empty attesting set for F−1. Committees of F−1 computed from an
upgraded state are empty, so no attestation with a target before F can be included after the upgrade. F−1's votes count
in justification only through Heze's processing of F−1; if F−1 is not justified then, it never is. At the end of F no
validator is rewarded for F−1, and only slashed validators (slashed in Heze or during F) are penalized. An empty set in
the state was chosen over special-casing epochs before `state.fork.epoch` in `get_attesting_set`, which would misread
the previous epoch at the next fork's upgrade.

**Left on trials.** The upgrade carries Heze's participation flags. The spec ignores them because F−1's set is empty,
but a client that rebuilds totals from validator status or carries precomputed totals can justify F−1 and finalize F−2
where the spec does not (reproduced in Lighthouse and Prysm harnesses and in runs of Teku). Two trial fixes exist: reset
the flags at the upgrade ([e140ec164](https://github.com/ethlabs-org/consensus-specs/commit/e140ec164bba29b12423763f2d800f93fe225d5b)),
or count no votes at the end of F, so F is first justified at the end of F+1
([894bfb901](https://github.com/ethlabs-org/consensus-specs/commit/894bfb9014910644e98e04c989bf7df00324fbc3)). Neither
removes the trap for a client that carries its active total every epoch, so the trial's transition vectors and a
client note ([84f857f1a](https://github.com/ethlabs-org/consensus-specs/commit/84f857f1a06788c5ec67075cd17fa08478d6abe4))
carry the weight.

### 2. The cores of F and F+1

**Problem.** The upgrade has no entry budget: it seats the 6,144 largest candidates at once. If F+1's core were also
ranked anew, a validator activated at F+1, or one tied at the cut under F+1's seed, would take a seat without the budget.
On an earlier commit that did this, a single F+1 activator tied at the cut was seated in 11 of 24 runs and one above
the cut in 24 of 24; across the six activator cases of a later rerun's control, 14 to 24 of 24.

**Fix (in spec).** `compute_upgrade_attesting_set` ranks F's candidates by effective balance, ties by a hash of F's
orbit seed and the index. F+1 keeps F's core, less any validator that is no longer a candidate; validators activated at
F+1 are candidates for F+1's orbit only, and enter the core later through `update_core` within the budget. Rerun on the
head: F+1's core equalled F's in 192 of 192 runs, and activators entered at F+3 or F+5.

### 3. Fork choice while the justified checkpoint is before F

**What the spec does at f7dcb5cba.** [f7dcb5cba](https://github.com/ethlabs-org/consensus-specs/commit/f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef)
removes the store upgrade described next (`upgrade_store_states`, `upgrade_state_for_fork_choice`,
`process_pre_upgrade_block`, `pre_upgrade_block_states`, and PQ's `on_tick_per_slot`, `on_execution_payload_envelope`,
`Store`, `update_checkpoints` and `store_target_checkpoint_state`). Blocks from before F keep their Heze states, as at
every earlier upgrade, and late Heze blocks import from their parent's Heze state. Every checkpoint-state read of fork
choice and fast confirmation (and `on_attester_slashing`) goes through a new phase0 `get_checkpoint_state`, which PQ
overrides: a checkpoint before F is read as `(F, root)`, its block's state processed across the upgrade to F's first
slot and cached under that key. So while J < F, fork choice counts the core that the upgrade forms from J's block
state, with F's seed as that state computes it (the chain's seed only when J = F−1, see §4), at that state's balances, and pre-F latest messages keep counting: the trials' at-F checkpoint
states ([173a4fe60](https://github.com/ethlabs-org/consensus-specs/commit/173a4fe6085a277561f0a2cba794b84e023af577))
with no weighting rule, the comparison's option B, by reading. The runs on those trial states are the relevant
evidence; none was rerun at f7dcb5cba. Attestations with a target before F are still rejected. The problem below
stands: the core still misses what F−1's blocks after J's block change.

**Gossip at [a5e2fd145](https://github.com/ethlabs-org/consensus-specs/commit/a5e2fd1458939e784acf221a68774e9f31e30f55).** Block, attester-slashing and
proposer-slashing gossip read the head state through a new `get_head_state`, which reads a head from before the upgrade
at F through `get_checkpoint_state`, so their XMSS signatures and PQ fork domains are checked against an upgraded state.
See [spec-rationale-p2p](2026-12-10-spec-rationale-p2p.md). Since [`476f6dc50`](https://github.com/ethlabs-org/consensus-specs/commit/476f6dc5068071ce2276b2fed4f8bd48c3e8d226), approved by fradamt, payload-attestation
gossip also rejects slots before the upgrade and reads the head state through `get_head_state`, and beacon-attestation
gossip ignores targets before the upgrade epoch.

*Superseded at f7dcb5cba; what the spec did at 30c8fc45e:* From F's first slot, `on_tick_per_slot` replaces each Heze
state in the store with its upgrade. The store keeps the Heze state of each pre-upgrade block, so late Heze blocks still import
([6f5b4e691](https://github.com/ethlabs-org/consensus-specs/commit/6f5b4e691eb1df8711cd62ee0f10efb0f7e9d52a) fixed a
halt for nodes syncing across F; [6086e1b63](https://github.com/ethlabs-org/consensus-specs/commit/6086e1b63ab16fe14ffaf968fabbcf4fc5403311)
fixed the import of F's first block; [3a4c55974](https://github.com/ethlabs-org/consensus-specs/commit/3a4c55974df79521adad1627a340c23fb779e7d9)
defers gossip for F until that tick). Attestations with a target before F are rejected. A checkpoint state of an epoch
before F is its block's state processed to that epoch and upgraded there, so while J < F, fork choice counts the core
that an upgrade at J would have formed. Weighing PQ votes against Heze's whole active set instead had given a 77%
proposer boost against 40%.

**Problem.** That core misses everything F−1's blocks after J's block changed: registrations (up to 1,024 a payload, so
one epoch's payloads can replace the whole core), exits, consolidation and withdrawal requests, slashings, top-ups and
balance steps.
Self-initiated moves alone reach about 1,318 of 6,144 seats in one F−1 epoch at mainnet. Two effects follow:

- **Phantom votes:** a Heze latest message from a validator in J's core but not in the chain's F core keeps counting.
  It never refreshes, since that validator has no F duty. In runs, 7 such validators held the head on a losing branch
  for 3 slots of honest F votes; with the whole core moved, for all of F.
- **Missing voters:** F votes of validators who joined the core after J's block weigh nothing. With the core moved out,
  any F proposer can orphan the previous honest block with its boost alone, and `get_proposer_head` differed from the
  chain's own view in 15 of 16 runs with J = F−1.

Justification and finalization are unaffected, since they come from block states. The spec states this gap in the
fork-choice introduction and notes that an upgrade that activates only once an epoch shortly before it is finalized
limits it to the registrations of those last epochs. **No weighting rule is in the spec.** At 2aef45d3d the behaviour
is the same, but that note was cut from the spec
([cfc4b08e8](https://github.com/ethlabs-org/consensus-specs/commit/cfc4b08e859146f01dfc890190dbc1acfaab2aef)); its
text is kept in [spec-rationale-fork-choice](2026-12-10-spec-rationale-fork-choice.md).

**Alternatives.** Each trial below also drops pre-F latest messages from F's second slot (at F's first slot no F votes
exist yet, so dropping them earlier leaves every weight at zero), and each sits on the trial's at-F upgrade of checkpoint
states ([173a4fe60](https://github.com/ethlabs-org/consensus-specs/commit/173a4fe6085a277561f0a2cba794b84e023af577)).

| Rule | Closes | Opens or leaves | Size | Status |
| --- | --- | --- | --- | --- |
| Accept the gap (spec today) | Nothing | Phantom lock, missing voters, boost-only head when the core moved | 0 | In spec, documented |
| Proposer boost alone during F | Phantoms | Every F slot reorgable by its proposer | small | Rejected |
| Drop pre-F votes at F's first tick | Phantom weight | Missing voters stay; F's first proposer can orphan an honest F−1 block that holds every F−1 vote (run) | small | Rejected on its own; kept from F's second slot in every trial |
| **Target-state weights**: an F vote counts by its target checkpoint state's core and balance ([6348a6344](https://github.com/ethlabs-org/consensus-specs/commit/6348a63442c063bf2d9da4d4975cc463e0ebceb8)) | Weighs every vote as the chain does from F's second slot (10 of 10 cases) | **Branch inflation:** a sibling-only consolidation raises a validator's weight on that branch only; in runs a 427 ETH merge or a 300 ETH sibling-only registrant took the head at slot 41, and F+1 orphaned F's blocks | +79 fork-choice lines | Trial, superseded |
| **Intersection**: count only validators in both J's core and the target's core, at J's balance ([d05f24e2e](https://github.com/ethlabs-org/consensus-specs/commit/d05f24e2e344c54473b48b24816dd76e32cc8952)) | Both inflation routes | **Branch loss:** the honest branch's own late registrations push J-core members out of its core, and one 60 ETH vote then took the head at slot 41; a sibling can redraw its committees to move J-core members into a slot; the phantom lock returns when J's whole core leaves (root order decides) | one predicate, +28/−25 | Trial, superseded |
| **Target membership, justified balances**, with boost and reorg thresholds from the same voters ([2321d061b](https://github.com/ethlabs-org/consensus-specs/commit/2321d061b33b79074dae93f848fcc5c549933107)) | Merge inflation and honest-registration loss (tests) | A sibling-only registrant still counts at its justified balance; it costs the attacker its own stake, and one late block carries at most one payload of registrations | +154/−14 fork-choice lines, mostly per-chain thresholds | Trial; recommended until compared with no rule (below); not decided |
| Fix F's set in advance (a lookahead for F) | All of the above | Needs a registration epoch in Heze's state or a contract freeze | Heze change | Not proposed |

**Not closed by any rule:** if more than half of the last F−1 slot's core votes for a late sibling, the head moves to
it at F's second slot and F+1 orphans F's blocks. That is a late-block race, not a weighting problem.

**Deeper comparison:** [upgrade-epoch fork-choice weights](2026-12-11-upgrade-epoch-fork-choice-weights.md). It adds a
fifth option, no weighting rule on top of the trial's at-F checkpoint states, under which F−1 votes keep counting. It
compares all five on one layout and on an honest chain, and measures mainnet core turnover in F−1 (worst epoch in 90
days: 0.52% of seat holders). With no rule, the race above needs a majority of slot 40's J core only when the sibling
drops F−1's last block alone; it needs much more when the sibling drops two or more F−1 blocks. The analysis now leans
toward no rule over the justified-balance rule; the choice is an owner's and still open. At f7dcb5cba the spec's own
weights are that fifth option's, by reading, so the "Accept the gap (spec today)" row above describes the spec before
f7dcb5cba. Whether to add a weighting rule on top, or to make the upgrade activate only on a finalized epoch, is not
recorded as decided.

### 4. The tie-break mismatch while J < F

**Problem.** The justified state ranks ties at the core's cut with its own epoch's seed; the chain ranks F's core with
F's seed. Where many validators share the cut's effective balance, fork choice counts a different set from the one that
votes. On minimal: with 2 validators tied for 1 seat, the sets matched in 9–13 of 24 runs; with everyone tied, never.
At J = F−1, `get_proposer_head` differed from the chain view in 11, 18 and 31 of 40 slots across three tie layouts, and
a boosted proposer orphaned an honest block in fork choice only in 0, 4 and 12 of 48 slots. The head and fast
confirmation did not change, and an untied cut changed nothing.

**Status at f7dcb5cba.** Gone by reading for J = F−1; can remain for J ≤ F−2. The spec now reads J's state at F
(lazily, through `get_checkpoint_state`), the same state the trials' at-F upgrade of checkpoint states gives, and ranks
J's core with F's seed as that state computes it. F's seed (`get_seed` with `DOMAIN_ORBIT`) reads the RANDAO mix of
F−2. When J = F−1, J's block is at or after the end of F−2, so every F−2 block is its ancestor and the mix, and so the
seed, is the chain's: the mismatch is gone. This is the common honest case and the case the trial run below covered
(140 candidates tied for 100 seats, no turnover); it was not rerun at f7dcb5cba. When J ≤ F−2, J's block state holds
the F−2 mix as J's block left it, carried forward through the empty slots to F (`process_randao_mixes_reset`), which
can differ from the chain's final F−2 mix, so ties at the cut can still be broken differently.

*Superseded at f7dcb5cba; the status before it:* Documented in the spec's fork-choice introduction at 30c8fc45e (cut
at 2aef45d3d), open in the spec. The
trial's at-F upgrade of checkpoint states, which every weighting trial builds on, ranks J's validators with F's seed.
In a later run with 140 candidates tied for 100 seats and no turnover, J's core then equalled the chain's. So the
mismatch is gone on every trial, including no rule and the intersection (for J = F−1; see the status above); see
[upgrade-epoch fork-choice weights](2026-12-11-upgrade-epoch-fork-choice-weights.md).

### 5. Fast confirmation across the upgrade

**At f7dcb5cba.** Blocks from before F keep their Heze states, so `get_slot_committee` reads the real Heze committees
of F−1's slots from them, no longer empty sets. While J < F, the balance sources (`get_previous_balance_source`,
`get_current_balance_source`) are J's state read at F through `get_checkpoint_state`, the same core fork choice
weighs, still missing what F−1's blocks after J's block change. The spec no longer tells fast confirmation not to
confirm across the upgrade: fork.md dropped the sentence at
[62f2da008](https://github.com/ethlabs-org/consensus-specs/commit/62f2da008dda5f64f905434b38e1e90cde5c5ab5) and f7dcb5cba drops it from the
`get_slot_committee` note. No guard is in the spec.

**Decision (fradamt, 2026-12-11): drop the guard.** The combined trial layer's fast-confirmation guard (the override
that confirms only the finalized block while J < F) is dropped. The spec keeps the behaviour of the lazy-read redesign:
fast confirmation runs through the upgrade epoch and reads the real Heze committees of the slots before it. The basis
is the run at f7dcb5cba below. The core drift while J < F, which that run did not cover, stays open (below and in Open
questions).

The drop is on the public trial branches as
[`f05e3d03e`](https://github.com/ethlabs-org/consensus-specs/commit/f05e3d03eb7d6f00971f7f5c05ed69373c90c24d) ("drop the fast-confirmation guard across the
upgrade") on `pq-fast/gloas-min-ring-v3-combined-trial`, merged up all eleven layers to the tip
`pq-fast/gloas-min-ring-v3-ptc-equivocation-trial` at [`1de0a7d22`](https://github.com/ethlabs-org/consensus-specs/commit/1de0a7d225844bcec3031c256619ac7637542a95).
It removes `on_fast_confirmation` and the empty pre-upgrade return in `get_slot_committee`, and deletes the two tests
that only pinned the guard. The pq minimal tests pass (242 at the combined layer, 259 at the tip) and lint is clean.
The combined layer keeps its `is_head_weak` rule, which counts no committees for a head from before the upgrade; that
is a separate fork-choice question with the owners.

**Run at f7dcb5cba (minimal preset): the known wrong confirmation does not reproduce without a guard.** The
construction is the one that gave a real wrong confirmation before: a block of F confirmed while J = F−1, then reorged.
It was run as first built and for 11 pairs of (H, K), where H is the number of honest core votes in F's first slot and
K the adversarial core, up to 69% of the core. With H ≤ 2 such a block is confirmed while J = F−1. But the same core
votes justify (F, B) at the end of F, so J moves to (F, B) and the conflicting chain cannot become head. The FFG
estimate equals a core-only control in every slot of F. At mainnet the construction needs about 58% of the core to
reorg the block. Core-only FFG is what closes it: the estimate and justification count the same core. Other
adversarial strategies were not searched.

**Untested: core drift while J < F.** The justified block's state, advanced to F, can miss registrations, exits,
consolidations and balance changes made by F−1's blocks after J's block, so the balance source can differ from the
core the chain uses in F; and consolidations at F move weight between F−1 committee slots. Whether either opens a
wrong confirmation was not run. It is task T2 of the fast-confirmation plan,
[fcr-core-proof-plan](2026-12-11-fcr-core-proof-plan.md).

*Superseded at f7dcb5cba; the problem and fix as they stood at 30c8fc45e:*

**Problem.** `get_slot_committee` reads committees of pre-F slots from upgraded states, where they are empty, and while
J < F its balance source is the stale justified state. An earlier configuration produced a real wrong confirmation from
that state.

**Fix.** The spec says fast confirmation "should not confirm a block across the upgrade until the justified checkpoint
is at or after the upgrade epoch" (fork.md and the `get_slot_committee` note), in prose only. A trial makes it code:
`on_fast_confirmation` keeps the finalized block while J < F
([76242d0f4](https://github.com/ethlabs-org/consensus-specs/commit/76242d0f4e975bdce936d95d866337f77b0a9fad)). Run on
an honest upgrade, it holds confirmation at the finalized block for all of F and changes nothing from F+1 on: about
6.4 minutes without fast confirmation, once.

### 6. No reorg at F's first slot

**Problem.** If the proposer of F−1's last slot equivocates, the honest proposer of F's first slot is told by
`get_proposer_head` to build on the parent. Under the trial's at-F dependent root, that block gets no proposer boost,
so a grinding equivocator orphans it: at most one slot, justification unchanged.

**Status.** At 30c8fc45e, which has no at-F dependent root, the block on the parent is boosted and becomes head, and the
equivocator's blocks are orphaned, so nothing is needed. With the at-F rule, the fix is an early return in
`get_proposer_head` at F's first slot ([c92e5f03f](https://github.com/ethlabs-org/consensus-specs/commit/c92e5f03fa7c6cec9deae1047c9f244455fa82cb),
+66 lines, mostly a copied function), or treating F−1's last proposer as never equivocating (+23 lines). Trial only.

### 7. The payload timeliness committee

- **Window (in spec).** The PTC window for F and F+1 was drawn by Heze with 512 members. The upgrade keeps it and cuts
  each committee to its first `PTC_SIZE_PQ` members (128 on mainnet, 8 on minimal). Those are the members Heze's
  selection would have drawn for a committee of that size, not those PQ's `compute_ptc` would draw from the
  attesting set's committees. Seats of unregistered validators are missed.
- **Stale views split the network (trial).** A node whose cache still holds 512 members relays votes from positions
  128–511; peers REJECT them, and four clients then prune the sender from every mesh. In a live run, 8 Lighthouse nodes
  split for 10–11 slots. The trial IGNOREs non-member votes in F and F+1 only, so a stale cache costs only those votes
  ([f9b3b1f1d](https://github.com/ethlabs-org/consensus-specs/commit/f9b3b1f1df57b3b1cab7ec755d23d6483a5b79d2),
  +15/−1 p2p lines). Not landed.
- **PTC equivocation (trial, not specific to F).** Blocks no longer carry payload attestations, and the spec adds a
  margin: an empty-payload choice by the boosted proposer is overruled only if votes in favour exceed those against by
  40% of the committee (`has_payload_vote_margin`). A member that sends different votes to different nodes then splits
  them, since gossip keeps a node's first vote and fork choice its last. The trial counts a member with two different
  votes as absent and forwards the second vote once, so every node learns of it
  ([6ab6ebfce](https://github.com/ethlabs-org/consensus-specs/commit/6ab6ebfce5f7ea80b17582a1d946ab33a8d034a3), about
  17 fork-choice and 48 p2p lines). Run: nodes holding both votes agree in any order (0 of 112 records disagree, against
  57 without it); a race of at most one slot remains. Not landed. A related trial filter drops PTC votes of already
  slashed members ([db1c2e1e6](https://github.com/ethlabs-org/consensus-specs/commit/db1c2e1e6cf2958918063cd969223fea256ee819)).

### 8. A PQ committee seed domain

**Problem.** F's attester seed equals the seed Heze would use for F, so a client that keys committees by seed alone
(Prysm) serves Heze's committees in F. Inside PQ, two equivocating blocks share a RANDAO reveal and so a seed, while one
can carry a slashing that changes the core and redraws the orbit.

**Status.** The spec has the client rule: shufflings, committees and lookaheads for F−1, F and F+1 computed before the
upgrade are dropped "whatever key it cached them under" (validator.md). A trial adds `DOMAIN_ATTESTER_SEED` 0x13000000 for committees and a proposer seed domain 0x14000000
([028220b64](https://github.com/ethlabs-org/consensus-specs/commit/028220b641fb0894b8c07a05d390d1189028d90b),
[8959d67c5](https://github.com/ethlabs-org/consensus-specs/commit/8959d67c54d64b216d15ec0a5beeef219064e0cd); +37 lines).
Run: an unported Prysm then accepts all correct PQ attestations in F, provided the domain follows the fork of the state doing
the computing, not the epoch. It does not help clients whose caches are keyed by dependent root. It changes every PQ
shuffle. Not landed.

### 9. Proposers of F

**Spec.** The proposer lookahead for F and F+1 is recomputed from the upgraded state with the same seeds
([01c5c8943](https://github.com/ethlabs-org/consensus-specs/commit/01c5c89433cd1c4602b5d08104ece6adb996987a)), so every
proposer is registered and no slot goes to a validator exited at F. The cost: a validator learns its F proposals only
near the end of F−1, proposer preferences for F are ignored
([11946ee99](https://github.com/ethlabs-org/consensus-specs/commit/11946ee9953806d87d43d321ea09b286bea5178e)), and
unported clients that keep Heze's lookahead propose in the wrong slots (run: Prysm and Teku for all of F).

**Alternative (trial, recommended in our analysis).** Keep Heze's proposers and PTC for F, so their duties keep the
usual dependent root and can be served during F−1, and give a merge source's F slots and PTC seats to its target
([fd95525b0](https://github.com/ethlabs-org/consensus-specs/commit/fd95525b0e05c0b91c3790c07e357a2e5b7560dd),
[5237e439a](https://github.com/ethlabs-org/consensus-specs/commit/5237e439ace21b4f3cc421515362952f9ada994f),
[1fda8e4c1](https://github.com/ethlabs-org/consensus-specs/commit/1fda8e4c16d6a7535db1fd333347d826bbca3365)). The cost:
in F only, slots Heze gave to unregistered validators are missed, about 0.3–10.6 of 32 at 1–33% unregistered stake.
Without the remap, merge sources would have missed 17.5 of F's 32 slots at the Hegotá forecast if every owner merged. Not landed.

### 10. Cross-fork votes, slashings and bids

- **Votes (in spec).** Fork choice rejects attestations with a target before F, and blocks after the upgrade cannot
  include them. Votes from F−1's last slot, normally included in F's first block, are lost to justification.
- **Slashings across branches (in spec, accepted).** Registrations taken from unfinalized Heze epochs can name different
  keys on two branches, and nothing ends the difference after F. A conflict whose last shared finalized checkpoint is
  before F does not hold those validators accountable (fork.md). After F, evidence included on one chain is valid on a
  conflicting chain and stays includable until the validator's withdrawable epoch there (run). See
  [accountable safety under rotation](2026-12-10-accountable-safety-under-rotation.md).
- **Heze evidence after F (open, inferred).** PQ verifies attester and proposer slashings only with XMSS keys, so BLS
  evidence of an offence in Heze's last epochs that is not included before F can no longer be processed. We found no
  analysis of how much this matters.
- **Builder bids for F (trial).** After an F−1 with no block, a bid for a slot of F shares a dependent root with a
  proposer preference accepted on Heze's topic, and five clients include a bid paying the address such a preference
  names. The trial IGNOREs gossiped bids for F's slots
  ([6e72141e3](https://github.com/ethlabs-org/consensus-specs/commit/6e72141e3d5fd6e9fa5ff392daa6ed80f7cf63ec): a
  two-line guard inside a copied bid validation, +154 p2p lines). Not landed.

### 11. Queues carried across the upgrade

**Spec.** The exit queue restarts, as at the Electra upgrade: every validator that was exiting did not register (Heze
removes the registration on an exit or a consolidation), so the upgrade exits it at F, and later exits would otherwise
wait behind exits that already happened. **The consolidation queue is carried**, as in EIP-8530
([8044f5612](https://github.com/ethlabs-org/consensus-specs/commit/8044f561268c099f66e5a1c2068cbc721a00da29)). A
pending consolidation applies once its source is withdrawable, and the upgrade can leave an unregistered source
withdrawable up to `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY` (16,384) epochs later. An earlier commit restarted
both queues ([aa323d486](https://github.com/ethlabs-org/consensus-specs/commit/aa323d486d26045a5cc906a0b6e465b4eae69064));
then a consolidation requested after F became withdrawable first, the sweep withdrew its balance while it waited behind
that source, and it moved nothing. Pending deposits, pending partial withdrawals and `deposit_balance_to_consume` are
carried; a top-up for an unregistered, exited validator waits until it is withdrawable and is swept back.

## What it means for the spec

- Item 3 is the largest open question at the boundary: the spec documents a gap that can hand the head to proposer
  boost for all of F when F−1 moves the core. A decision between accepting it, the at-F checkpoint states with no
  weighting rule, the justified-balance rule on top of them, and an upgrade that activates only on a finalized epoch
  is needed; [upgrade-epoch fork-choice weights](2026-12-11-upgrade-epoch-fork-choice-weights.md) compares them.
  Since f7dcb5cba the spec reads pre-F checkpoint states at F with no weighting rule, which by reading is the at-F
  option; the phantom and missing votes remain, and a rule on top or a finalized-epoch activation is still open.
- Items 7, 8 and 10 have small, tested trial fixes that remove client traps at the source (the PTC IGNORE guard,
  the seed domains and the bid guard), and item 1's end-of-F skip removes one in part; these are the four trials
  [client traps at the fork](2026-12-10-client-traps-at-the-fork.md) lists. Items 5 and 9 also have small, tested
  trial fixes (keeping Heze's proposers for F; the fast-confirmation code guard was dropped by owner decision on
  2026-12-11, see §5). Item 6 becomes necessary only
  if the at-F dependent root lands.
- Items 2 and 11 need nothing further in the spec. Item 1 is in the spec, but its flag reset and end-of-F skip await
  a decision. Transition vectors for the end-of-F readers of the active total and for F's justification from its own
  votes, each failing a client that carries Heze's totals, are on the public trial branch
  `pq-fast/gloas-min-ring-v3-combined-trial`
  ([bc3da1f9e](https://github.com/ethlabs-org/consensus-specs/commit/bc3da1f9e931ef46b6aa9d6d42970265a7729ad9),
  [7751f961b](https://github.com/ethlabs-org/consensus-specs/commit/7751f961b0d6f975b4f127587d4bf01c702b80f7)), not in
  the spec's tests.

## Open questions

- Which F-weights rule, if any, and whether to make the upgrade activate only on a finalized epoch instead.
- Whether the late-block race at F's second slot needs anything beyond what upstream does for late blocks.
- Whether the at-F checkpoint states keep the tie-break mismatch away under turnover too; a run without turnover
  showed it gone for J = F−1. Since f7dcb5cba this is a question about the spec itself, and for J ≤ F−2 the mismatch
  can remain by reading (F's seed comes from a non-final F−2 mix).
- Fast confirmation across the upgrade: decided without a guard (fradamt, 2026-12-11), on the run at f7dcb5cba (§5),
  where the known wrong-confirmation construction does not reproduce since core-only FFG justifies (F, B) with the
  same votes. Still open: core drift while J < F (late F−1 registrations, exits, consolidations and balance changes missing
  from J's state at F, and consolidations at F moving weight between F−1 committee slots), which is T2 of
  [fcr-core-proof-plan](2026-12-11-fcr-core-proof-plan.md).
- How much stake can escape slashing through BLS evidence from Heze's last epochs that misses inclusion before F.
- Whether to take the trials for the PTC IGNORE guard, PTC equivocation, seed domains, Heze proposers for F and the bid
  guard; each needs an owner's decision (the fast-confirmation guard was dropped on 2026-12-11).
