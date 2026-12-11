---
kind: analysis
title: Why each fork-choice function in pq-orbit is written as it is, the rationale cut from the spec's notes
status: final
authors: fradamt:readability, casparschwa:notes
task: -
spec: ethlabs-org/consensus-specs@f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef
links: ethlabs-org/consensus-specs@f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef, ethlabs-org/consensus-specs@6ece4b7bb46878364564bfba8528c0cb104136f3, ethlabs-org/consensus-specs@d26e203cecbdb36c7430a9c796704e993271130e, ethlabs-org/consensus-specs@a0957e45864dae18799b2e62b34e0b1d1aa95ec4, ethlabs-org/consensus-specs@2d1fdc407237e9737dfcbd4c13a7725b87b65701, ethlabs-org/consensus-specs@c0c327dd19e250d26865a87a21660a200e089773, ethlabs-org/consensus-specs@ada64f49b593e04541d9dd43a50c42170a6aaf6c, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-11-upgrade-epoch-fork-choice-weights.md
updated: 2026-12-11
---

## Question

Why is each function of the PQ fork choice (`specs/_features/pq/fork-choice.md`) written as it is? Until
[6ebfd376d](https://github.com/ethlabs-org/consensus-specs/blob/6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e/specs/_features/pq/fork-choice.md)
the spec's notes carried this reasoning. The readability pass cuts each note to the one or two sentences an implementer
needs, as upstream specs do. This record keeps the rest.

## Method

Each section below takes the note of one function or section at 6ebfd376d, the `pq-orbit` commit the readability pass is based on, whose notes are
uncut, and keeps everything the shortened note drops: the reasons, edge cases and design history. Where another record
already covers a topic, the section links to it. The shortened notes are on
`pq-orbit` from ada64f49b (see `links`). No behaviour changed.

Re-checked against [f7dcb5cba](https://github.com/ethlabs-org/consensus-specs/commit/f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef)
("replace store-state rewrite with lazy get_checkpoint_state"), the first commit after 6ece4b7bb to touch the fork
choice. It does change behaviour at the upgrade: the store no longer rewrites Heze states, and checkpoint states are
read through a new `get_checkpoint_state`. The sections it touches say so, and the reasoning it replaces is kept below
them, marked superseded or removed. Every other section reads the same at f7dcb5cba.

## Result

### Introduction

- **Core-only weights.** Fork choice and fast confirmation count the votes of the core only, as justification does.
  The orbit attests and is paid, but its votes carry no weight in fork choice. See
  [core-only-finality](2026-12-10-core-only-finality.md).
- **Payload votes.** Blocks no longer carry payload attestations, so the votes of the payload timeliness committee reach
  fork choice only from the wire. The committee has `PTC_SIZE_PQ` members. Its thresholds come from the number of votes a
  block can receive. A payload vote margin protects a proposer that builds on an empty payload from members that
  equivocate (see `should_extend_payload` below).
- **States across the upgrade.** Since f7dcb5cba: fork choice and fast confirmation read checkpoint states to weigh
  votes and to verify attester slashings, and block states for committees. A block from before the upgrade keeps its
  Heze state in the store, as blocks from before every earlier Ethereum upgrade keep theirs, and a block or payload
  envelope from before the upgrade that arrives late is imported from its parent's Heze state like any other. Heze
  states have no attesting set, so every checkpoint-state read goes through `get_checkpoint_state`, which reads a
  checkpoint from before the upgrade at the upgrade epoch (see `get_checkpoint_state` below). `validate_on_attestation`
  still rejects an attestation whose target epoch is before `PQ_FORK_EPOCH`, since no block after the upgrade can
  include it.

  *Superseded at f7dcb5cba, which removes the store upgrade; the reasoning before it:* Fork choice and fast
  confirmation read states of the store: checkpoint states to weigh
  votes, and block states for committees and to verify attester slashings. Around the upgrade some of these are Heze
  states, which have no attesting set. From the first slot of the upgrade epoch, `on_tick_per_slot` therefore replaces
  each such state with its upgrade. `validate_on_attestation` rejects an attestation whose target epoch is before
  `PQ_FORK_EPOCH`, since no block after the upgrade can include it. The store keeps the Heze state of each block from
  before the upgrade. A block from before the upgrade, or its payload envelope, that arrives later (for example while a
  node syncs across the upgrade) is then still processed by Heze.
- **The justified core while the justified checkpoint is before the upgrade.** Since f7dcb5cba, the state of a
  justified checkpoint before the upgrade is its block's state processed to the upgrade epoch and upgraded there
  (`get_checkpoint_state`). Fork choice therefore weighs votes by the core that the upgrade forms from the justified
  block's state: the registrations up to that block, with ties at the core's cut broken by the upgrade epoch's seed
  as computed in that state. That seed (`get_seed` with `DOMAIN_ORBIT`) reads the RANDAO mix of the epoch two before
  the upgrade. When the justified checkpoint is the epoch just before the upgrade, the common honest case, every block
  of that earlier epoch is an ancestor of the justified block, so the mix and the seed are the chain's, and the
  tie-break difference described below is gone by reading. For an earlier justified checkpoint, the state carries
  forward whatever mix the justified block had (`process_randao_mixes_reset` copies it through empty epochs), which can
  differ from the chain's, so the tie-break difference can remain. The rest
  remains: the core misses what blocks after the justified block change (registrations, exits and the like), up to the
  whole core, so votes of validators that join the core only at the upgrade can weigh nothing and proposer boost alone
  can decide the head. An upgrade that activates only once an epoch shortly before it is finalized still limits the
  difference. This is the same checkpoint state as the trials' at-F upgrade, the base of option B in
  [upgrade-epoch fork-choice weights](2026-12-11-upgrade-epoch-fork-choice-weights.md), by reading.

  *Superseded at f7dcb5cba, which reads these states at the upgrade epoch instead; the reasoning before it:* A
  checkpoint state of an epoch before the
  upgrade is its block's state, processed to that epoch and upgraded in its own epoch (`store_target_checkpoint_state`).
  It forms its attesting sets from the validators registered by that epoch. Until the justified checkpoint reaches the
  upgrade epoch, fork choice therefore weighs votes by the core formed from the registrations up to the justified epoch,
  not up to the upgrade. The two cores differ in the validators that registrations in between move in or out. They also
  differ in validators tied at the core boundary, whose ties the justified state breaks with its own epoch's seed
  instead of the upgrade epoch's (`get_core_rank`). The difference can be the whole core: the upgrade forms the core with
  no entry budget, and one epoch's registrations (up to 1,024 a payload) can replace it. Votes of validators that join
  the core only at the upgrade then weigh nothing, and proposer boost alone can decide the head. An upgrade that
  activates only once an epoch shortly before it is finalized limits the difference to the registrations of those last
  epochs. [upgrade-boundary](2026-12-10-upgrade-boundary.md) §3 gives the runs and the weighting rules tried.

### `get_checkpoint_state`

*New at f7dcb5cba.* Phase 0 gains `get_checkpoint_state(store, checkpoint)`, which returns
`store.checkpoint_states[checkpoint]`, and the checkpoint-state reads of phase0, Gloas and fast confirmation go
through it: `get_proposer_score`, `get_weight`, `is_head_weak` and `is_parent_strong` in phase0, `get_weight`,
`is_head_weak` and `is_parent_strong` in Gloas, and fast confirmation's `get_previous_balance_source` and
`get_current_balance_source`, nine in all. `on_attester_slashing` also reads through it now, where it read the block
state of the justified checkpoint's root before. PQ's `is_head_weak` reads its justified state through it too.

PQ overrides it. A checkpoint from before the upgrade is read as `(PQ_FORK_EPOCH, root)`: the state of its block,
advanced to the first slot of the upgrade epoch (the upgrade happens inside `process_slots`, as at any upgrade), and
cached in `store.checkpoint_states` under that key by `store_target_checkpoint_state`, which is phase0's again.

- **Why pre-upgrade states stay as they are.** Every earlier Ethereum upgrade leaves blocks and checkpoints from
  before it with their pre-upgrade states, and clients store and dispatch states by the fork of their slot. The store
  rewrite it replaces (`upgrade_store_states`, below) put PQ states at Heze slots (checkpoint states upgraded in their
  own epochs), which such clients cannot hold, and needed a second map of Heze states, its own `on_block` branch and
  its own envelope check. Without it, PQ's `on_block` and `get_forkchoice_store` are upstream `pq`'s, whose only PQ
  changes are the `PTC_SIZE_PQ` vote lists and the removed `notify_ptc_messages`.
- **Why read a pre-upgrade checkpoint at the upgrade epoch.** A Heze state has no attesting set, so it has no core to
  weigh votes with and no core stake to take the boost and reorg thresholds from. The first state that has one is the
  upgrade's. Reading the checkpoint block's state at the upgrade epoch gives the core the upgrade itself would form
  from that block, ranked with the upgrade epoch's seed as that state computes it, so while the justified checkpoint
  is before the upgrade fork choice counts the validators the chain seats at the upgrade, less what later blocks
  change. The seed matches the chain's only when the justified checkpoint is the epoch just before the upgrade
  (Introduction).
- **Why cache under `(PQ_FORK_EPOCH, root)`.** Every checkpoint from before the upgrade with the same root maps to the
  same state, so one entry serves all of them, and it is the entry an attestation targeting `(PQ_FORK_EPOCH, root)`
  would store anyway: when the root is the last block before the upgrade, the justified state and the chain's target
  state at the upgrade are one state. Entries under the original key, such as a Heze anchor's, are left as they are.

### `Store`

*Removed at f7dcb5cba: PQ no longer modifies `Store`; `pre_upgrade_block_states` is gone, since block states from
before the upgrade are kept as Heze states in `block_states`. The text below is the rationale before it.*

`pre_upgrade_block_states` is needed only while a block from before the upgrade can still be imported or built on.
Once the block of the finalized checkpoint is from the upgrade epoch or later, a store can drop it.

### `upgrade_state_for_fork_choice`

*Removed at f7dcb5cba, with the store upgrade that used it; `get_checkpoint_state` advances a checkpoint block's
state across the upgrade with `process_slots` instead. The text below is the rationale before it.*

A Heze state is processed by Heze up to the start of `epoch`, or of the upgrade epoch if that is earlier, as a node
processes slots across the upgrade, and upgraded there.

### `upgrade_store_states`

*Removed at f7dcb5cba, with PQ's `on_tick_per_slot`, `update_checkpoints` and `store_target_checkpoint_state` that
served it: the store keeps Heze states, and checkpoint states from before the upgrade are read at the upgrade epoch
(`get_checkpoint_state`). The text below is the rationale before it.*

The store holds a state from before the upgrade as a Heze state, so the state is decoded as one. A checkpoint state of
an epoch before the upgrade is upgraded in its own epoch. A block state from before the upgrade is kept in
`pre_upgrade_block_states` and upgraded in the upgrade epoch. A block built on it, its committees, and the attester
slashings verified against it then use the attesting set of the upgrade.

### `on_block` and `process_pre_upgrade_block`

*Removed at f7dcb5cba: `process_pre_upgrade_block` and PQ's `on_execution_payload_envelope` are gone, and PQ's
`on_block` is upstream `pq`'s again (Gloas's, with `PTC_SIZE_PQ` vote lists and without `notify_ptc_messages`). A block
from before the upgrade is processed from its parent's Heze state like any block. The text below is the rationale
before it.*

A block from before the upgrade is processed by Heze from its parent's Heze state, and stored upgraded. The readability
pass moves this branch into `process_pre_upgrade_block`, unchanged. In the other branch, the upgrade of a block state
from before the upgrade is already at the first slot of the upgrade epoch, where a block can follow it, so
`process_slots` runs only when the state is behind the block.

### `payload_timeliness` and `payload_data_availability`

The threshold is taken from the number of votes the block can receive, the size of its payload timeliness committee,
rather than `PTC_SIZE`. A block from before the upgrade therefore keeps the threshold of its larger committee. Gloas now
does the same (ethereum/consensus-specs#5984), so the readability pass drops PQ's modified versions and inherits Gloas's.

### `should_extend_payload` and `has_payload_vote_margin`

Blocks no longer carry PTC votes. A PTC member that sends "no" to the next proposer and "yes" to everyone else can make
attesters overrule an honest proposer that built on the empty payload. When the proposer-boost block builds on the
beacon block `root` and chooses empty, the PTC view therefore overrules it only if, beyond a majority, the votes in
favour exceed those against by `PROPOSER_SCORE_BOOST` percent of the vote list. An attacker then needs more than half
that many equivocating members to overrule an honest proposer. In turn, a proposer with at least
`(100 - PROPOSER_SCORE_BOOST) / 2` percent of the committee can orphan a timely payload, where it needed half before.
[committee-security](2026-12-10-committee-security.md) prices the theft and griefing costs of this margin.

### `get_fork_choice_indices`

Fork choice counts the latest messages of the core of the epoch of `state` only. The orbit is drawn anew each epoch, so
its votes carry no weight in fork choice, as they carry none in justification. Committees, rewards and the payload
timeliness committee still count the whole attesting set.

### `calculate_committee_fraction`

The proposer boost and the reorg thresholds are fractions of the stake of the core of the epoch of `state`, whose votes
fork choice counts. A slot's committee weight is therefore its share of the core.

### `get_slot_committee`

A state holds the attesting sets of the previous, current and next epochs only. No single state holds the committees of
every slot that fast confirmation reads, which can be several epochs old after empty slots. The committees of a slot are
read from the state of its epoch on the head's chain: the state of the head's ancestor at the slot, processed to the
start of the slot's epoch if it is from an earlier one. The attesting set of an epoch is the same in every state that
holds it, so this gives the committees the head state would.

Since f7dcb5cba, blocks from before the upgrade keep their Heze states, so the committees of a slot before the upgrade
are read from a Heze ancestor and are the real Heze committees of that slot, no longer empty. PQ's `is_head_weak` reads
the committees of a head from before the upgrade from its Heze state the same way. The note telling fast confirmation
not to confirm across the upgrade is gone from the spec at f7dcb5cba
([upgrade-boundary](2026-12-10-upgrade-boundary.md) §5).

*Superseded at f7dcb5cba, which keeps Heze block states; the reasoning before it:* Committees of a slot before the
upgrade are read from an
upgraded state, in which they are empty. Fast confirmation should therefore not confirm a block across the upgrade
until the justified checkpoint is at or after the upgrade epoch
([upgrade-boundary](2026-12-10-upgrade-boundary.md) §5).

### `get_node_support_between_slots`, `compute_committee_weight_between_slots` and `get_equivocation_score`

A participant counts only if fork choice counts its vote (`get_fork_choice_indices`), so the support and the committee
weight it is compared with count the same validators. `compute_committee_weight_between_slots` drops upstream's shortcut
for a range that covers a whole epoch, because the total of an epoch's attesting set includes the orbit.

### `get_current_target_score`, `compute_honest_ffg_support_for_current_target` and `get_core_participants_till_now`

Fast confirmation estimates whether the current target will be justified, and justification counts the target votes of
the core only. Its FFG estimate therefore counts the core only: in `get_current_target_score`, in
`compute_honest_ffg_support_for_current_target`, and in the total that `will_no_conflicting_checkpoint_be_justified` and
`will_current_target_be_justified` compare it with. The weight of the committees so far, and the adversarial weight in
them, count the core only, as the support and the total do. The readability pass moves the computation of the core
participants so far into `get_core_participants_till_now`, unchanged.
*Changed after 6ebfd376d in [c9f305954](https://github.com/ethlabs-org/consensus-specs/commit/c9f3059545b856758a1883f6882e9af6e468870e): `compute_honest_ffg_support_for_current_target` is phase0's body with
the total taken from `get_total_core_balance`, so the committee and adversarial weights come from
`compute_committee_weight_between_slots` and `compute_adversarial_weight`, which count the core only, and
`get_core_participants_till_now` is gone.*

### Implementer notes cut from the spec at 6ece4b7bb

These short notes were restored to the spec for implementers (ethlabs-org/consensus-specs d26e203ce and a0957e458, by
casparschwa) and then trimmed out again (c0c327dd1), so this record is where they live. Each is explained at length in
the section named.

- **While the justified checkpoint is before the upgrade** (Introduction, "The justified core while the justified
  checkpoint is before the upgrade"). *Superseded in part at f7dcb5cba: the justified state is now its block's state
  at the upgrade epoch, so the core is formed from the registrations up to the justified block, ranked with the upgrade
  epoch's seed as that state computes it, which is the chain's seed only when the justified checkpoint is the epoch
  just before the upgrade; the rest of the note still holds. The note as cut:* fork choice weighs votes by the core that the
  justified checkpoint state forms from the registrations up to its own epoch, not up to the upgrade. The two cores
  can differ in every validator, so votes of validators that join the core only at the upgrade can weigh nothing, and
  proposer boost alone can decide the head. An upgrade that activates only once an epoch shortly before it is
  finalized limits the difference to the registrations of those last epochs.
- **Heze states in the store** (Introduction, "States across the upgrade", and `get_slot_committee`). *Superseded at
  f7dcb5cba: there is no separate map of Heze states; blocks from before the upgrade keep their Heze states in
  `block_states`, and a late one is imported like any block. The last sentence still holds. The note as cut:* the store
  keeps the
  Heze state of each block from before the upgrade, so a block from before the upgrade, or its payload envelope, that
  arrives later, as when a node syncs across the upgrade, is still processed by Heze. The attesting set of an epoch is
  the same in every state that holds it, so the committees read from the head's ancestors are the ones the head state
  would give.

The spec at 6ece4b7bb keeps the note on `get_forkchoice_store` that a node whose anchor is before the upgrade starts
from Heze's store, whose payload vote lists have `PTC_SIZE` entries. f7dcb5cba removes that note with the store
upgrade it pointed to: PQ no longer converts the store, so a node started before the upgrade keeps Heze's store, as
at earlier upgrades, and the spec no longer says so.

## What it means for the spec

The readability pass changes nothing in behaviour. The spec keeps one or two sentences per function, and this record
holds the reasoning. f7dcb5cba does change behaviour at the upgrade (Method); the sections above follow it. When a
note in `fork-choice.md` changes meaning, update the section here in the same change.

## Open questions

The fork-choice weights while the justified checkpoint is before the upgrade remain open; see
[upgrade-boundary](2026-12-10-upgrade-boundary.md) §3 and
[upgrade-epoch fork-choice weights](2026-12-11-upgrade-epoch-fork-choice-weights.md). At f7dcb5cba the spec reads
those checkpoint states at the upgrade epoch with no weighting rule on top.
