---
kind: analysis
title: Why pq-orbit's upgrade function is written as it is, the rationale cut from the spec's notes
status: final
authors: fradamt:readability, casparschwa:notes
task: -
spec: ethlabs-org/consensus-specs@6ece4b7bb46878364564bfba8528c0cb104136f3
links: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3, ethlabs-org/consensus-specs@d26e203cecbdb36c7430a9c796704e993271130e, ethlabs-org/consensus-specs@a0957e45864dae18799b2e62b34e0b1d1aa95ec4, ethlabs-org/consensus-specs@2d1fdc407237e9737dfcbd4c13a7725b87b65701, ethlabs-org/consensus-specs@c0c327dd19e250d26865a87a21660a200e089773, ethlabs-org/consensus-specs@ada64f49b593e04541d9dd43a50c42170a6aaf6c, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, ethlabs-org/consensus-specs@f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef
updated: 2026-12-11
---

## Question

Why is the PQ upgrade (`specs/_features/pq/fork.md`) written as it is? Until
[6ebfd376d](https://github.com/ethlabs-org/consensus-specs/blob/6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e/specs/_features/pq/fork.md)
the introduction and notes carried this reasoning. The readability pass cuts them to what an implementer needs. This
record keeps the rest.

## Method

Each section takes the text of one part of `fork.md` at 6ebfd376d, the `pq-orbit` commit the readability pass is based
on, and keeps what the shortened text drops. Where another record covers a topic, the section links to it. No behaviour changed.

## Result

### Keys

As in EIP-8530, the upgrade puts each XMSS public key registered in Heze in place of the BLS public key of its validator
or builder, with a validator's VRF root next to it, and removes the registrations from the state. Validators and
builders keep their indices. See [keys-and-registration](2026-12-10-keys-and-registration.md).

### `merge_consolidation_registrations`

- **Heze format and qualifying rules.** Heze lets a validator register, in place of a key, PQ data that starts with
  `PQ_CONSOLIDATION_PREFIX` and names a target by its BLS public key. The upgrade consolidates it into that target, with
  no churn, if the target holds a key registration, has compounding withdrawal credentials and shares the source's
  withdrawal address. An entry whose target does not qualify (for example one that exited, has non-compounding
  credentials, has another withdrawal address or replaced its own key with a consolidation entry) is dropped, so only
  one hop is followed: chains stop at the last hop, and cycles and self-targets drop out.
- **Immediate effective balance and stored cap.** The target takes the source's balance, and its effective balance is
  set from its new balance at once, up to `MAX_EFFECTIVE_BALANCE_PQ`. If the consolidated effective balance exceeds
  `MAX_EFFECTIVE_BALANCE_ELECTRA`, the target takes `MAX_EFFECTIVE_BALANCE_PQ` as its stored maximum effective balance
  through `set_max_effective_balance`, so the attesting set and the proposers are drawn by the consolidated stake. The
  sweep withdraws any balance above its effective balance. See [maxeb-8192](2026-12-10-maxeb-8192.md).
- **Source exit and pending operations.** The source is exited and made withdrawable at the upgrade epoch with no
  balance, zero effective balance and no churn. Queued consolidations whose target is a merged source, and queued
  partial withdrawals from a merged source, move to the target. A pending deposit for a merged source stays on the
  source, where it is applied and returned by the sweep.
- **Cleanup and VRF root.** Every consolidation entry is removed from `validator_pq_registrations`, leaving only key
  registrations. A consolidation entry holds no VRF root, so the target keeps the VRF root of its own registration.
- **Decomposition.** The readability pass splits `merge_consolidation_registrations` into `get_consolidation_targets`,
  `apply_upgrade_consolidation`, `settle_consolidation_target` and `retarget_pending_operations`, partitioning the
  registrations once. Heze keeps at most one registration per validator, so a source has one target and the result is
  unchanged.

### Unregistered validators and builders

- A validator that did not register gets a key derived from its BLS public key, which no one can sign with. It is exited
  at the upgrade and becomes withdrawable `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY` epochs later, unless it was
  already due to become withdrawable sooner, as in EIP-8530. The exits consume no churn.
- A slashed validator keeps its withdrawable epoch (`compute_validators`), so `process_slashings` still applies its
  penalty before the sweep.
- A validator with `0x00` withdrawal credentials has no withdrawal address, so its balance stays locked until a later
  upgrade adds a quantum-safe way to set one.
- Registration ends at the upgrade: an unregistered validator cannot register later.
- A builder that did not register gets a derived key too, so the upgrade exits it, as in EIP-8530: it becomes
  withdrawable at the upgrade epoch and the builder sweep withdraws its balance. Its pending payments that reached the
  quorum are paid as withdrawals, and its other pending payments are cleared, since it can no longer sign the envelope
  that would settle them.

### Attesting sets at the upgrade

- The registered validators active in an epoch are the candidates of its attesting set: those active at the upgrade for
  the upgrade epoch, and also those activated at the next epoch for the next.
- The core of the upgrade epoch is the `CORE_SIZE` largest, ties broken by the upgrade epoch's seed (`get_core_rank`),
  with no entry budget.
- **`compute_upgrade_attesting_set`:** the next epoch keeps the upgrade epoch's core, ranked with the upgrade epoch's
  seed, less any validator that is no longer a candidate. With no entry budget at the upgrade, ranking the next epoch's
  core anew would let a validator activated at the next epoch, or one tied at the cut under another seed, take a seat
  without the budget. A validator activated at the next epoch can be drawn into its orbit, but it enters the core only
  through `update_core`. See [upgrade-boundary](2026-12-10-upgrade-boundary.md) §2 and
  [core-entry-and-churn](2026-12-10-core-entry-and-churn.md).
- No registered validator is exiting or slashed, since Heze removes the registration of a validator that initiates an
  exit or a consolidation, and slashing initiates an exit. Every other registered validator is active outside the
  attesting set. A registered validator that was not yet active keeps waiting and is activated as before.

### The epoch before the upgrade

The attesting set starts at the upgrade epoch, so the epoch before it is left to Heze. In the upgraded state no validator
attests in it, so the committees a later state computes for it are empty, and no attestation whose target is before the
upgrade epoch can be included after the upgrade. Its BLS votes count in justification only through the processing of
that epoch, before the upgrade; if it is not justified then, it never is. At the end of the upgrade epoch no validator is
rewarded for it, and only a slashed validator is penalized, since participation flags are not counted.
[upgrade-boundary](2026-12-10-upgrade-boundary.md) §1.

### Duties and caches

The committees of the epoch before the upgrade, the upgrade epoch and the next change at the upgrade, after their seeds
are fixed. Duties, committees and committee caches for them must therefore be computed from the upgraded state.

Since [f7dcb5cba](https://github.com/ethlabs-org/consensus-specs/commit/f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef), fork
choice keeps the Heze states of blocks from before the upgrade, so fast confirmation reads the committees of slots
before the upgrade from those Heze states, where they are Heze's real committees, and the spec no longer tells it not
to confirm across the upgrade ([upgrade-boundary](2026-12-10-upgrade-boundary.md) §5).

*Superseded at f7dcb5cba, which keeps Heze block states in fork choice; the reasoning before it:* Fast
confirmation reads the committees of slots before the upgrade from upgraded states, where they are empty, so it should
not confirm a block across the upgrade until the justified checkpoint is at or after the upgrade epoch
([upgrade-boundary](2026-12-10-upgrade-boundary.md) §5).

### Pending deposits

Pending deposits are kept. A deposit for an existing validator is renamed to its XMSS public key, so it stays a top-up.
A deposit for a new validator keeps its BLS public key, so the validator it creates is exited at once. A top-up for an
unregistered validator that is exited is postponed until the validator is withdrawable, as for any exiting validator,
and is then applied without consuming churn, so the sweep withdraws it. Every other pending deposit is applied as a
deposit made after the upgrade is.

### Queues

The exit queue starts again at the upgrade, as at the Electra upgrade. Every validator that was exiting did not
register, since Heze removes the registration on an exit or a consolidation, so the upgrade exits it at the upgrade
epoch, and the queue holds no exit still to come. Without the reset, later exits and partial withdrawals would wait
behind exits that already happened. *Changed after 6ebfd376d in
[1747ff569](https://github.com/ethlabs-org/consensus-specs/commit/1747ff569be33c94f41d36284506caa94d1d72b6): the upgrade carries the exit queue over, as upstream pq does,
and no longer resets it.*

The consolidation queue is carried, as in EIP-8530. A pending consolidation applies in queue order once its source is
withdrawable, and the upgrade can leave a source withdrawable up to `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`
epochs later. A reset queue would make a later consolidation's source withdrawable first, so the sweep would withdraw
its balance while it waits behind that source, and the consolidation would move nothing.
[upgrade-boundary](2026-12-10-upgrade-boundary.md) §11.

### Registrations that are not finalized

The registrations are taken from the state the upgrade starts from, including those processed in epochs not yet
finalized, with no further finality check. Another branch can carry different registrations, or different keys for the
same validator. A registration rewritten after the last finalized checkpoint before the upgrade can therefore name
different keys on two branches, and since no validator registers after the upgrade, nothing ends the difference. A
conflict whose last shared finalized checkpoint is before the upgrade does not hold those validators' stake
accountable; one whose last shared finalized checkpoint is at or after the upgrade does. This is accepted. Heze stores no
epoch for a registration, so a check would need new state; an upgrade that activates only on a finalized epoch closes
it. See [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md).

### Proposers and the PTC window

The proposer lookahead is computed again from the upgraded state, as at the Fulu upgrade, with the same seeds. Every
proposer of the upgrade epoch and the next is therefore a registered validator, in the attesting set or not, and no slot
goes to an unregistered validator that is exited at the upgrade. The upgrade needs at least one validator whose
registration is finalized (so stated since [`81116d48b`](https://github.com/ethlabs-org/consensus-specs/commit/81116d48b8ff0fa50ff4d19b22045c64d5df71d3)), as every later epoch needs a candidate.

The PTC window is kept, so the votes it assigns to unregistered validators are missed. Each committee keeps its first
`PTC_SIZE_PQ` members, which are the members `compute_ptc` selects for the smaller committee. This assumes
`PTC_SIZE_PQ <= PTC_SIZE`. [upgrade-boundary](2026-12-10-upgrade-boundary.md) §7.

### `initialize_attesting_sets`

The readability pass moves the attesting-set setup at the end of `upgrade_to_pq` into `initialize_attesting_sets`, and
builds the proposer lookahead with the plain loop of Fulu's `initialize_proposer_lookahead`. The result is unchanged.

### Implementer notes cut from the spec at 6ece4b7bb

These short notes were restored to `fork.md` for implementers (ethlabs-org/consensus-specs d26e203ce, by casparschwa) and
then trimmed out again (c0c327dd1), so this record is where they live. Each is explained at length in the section named.

- **The epoch before the upgrade** ("The epoch before the upgrade", "Duties and caches"): it gets an empty attesting
  set, so its BLS votes count in justification only through its processing before the upgrade; no validator is rewarded
  for it, and only a slashed validator is penalized, since its participation flags are not counted. No attestation whose
  target is before the upgrade epoch can be included in a block after the upgrade. Committees and stake totals of the
  epoch before the upgrade, the upgrade epoch and the next must be computed from the upgraded state.
- **The PTC window** ("Proposers and the PTC window"): votes the window assigns to unregistered validators are missed in
  the upgrade epoch and the next.
- **`0x00` credentials** ("Unregistered validators and builders"): a validator with `0x00` withdrawal credentials has no
  withdrawal address, so its balance stays locked until a later upgrade adds a quantum-safe way to set one.
- **A Gloas parent after the upgrade.** The note on `apply_parent_execution_payload` keeps the assumption
  `HEZE_FORK_EPOCH < PQ_FORK_EPOCH` but no longer says what follows if it fails: the upgrade also assumes the chain has a
  block after the Heze upgrade, so the bid of a full parent is never a Gloas bid; otherwise a block after the upgrade can
  build on such a parent only as empty.

The paragraph on registrations taken with no finality check is not in the spec and is not pending: the upgrade now
applies only finalized registrations (`remove_unfinalized_registrations`, `pq-orbit` 895561cf3), which resolves the
finding [unfinalized-registrations-at-the-upgrade](../findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md).

## What it means for the spec

Nothing changes in behaviour. When `fork.md` changes meaning, update the section here in the same change.

## Open questions

None beyond those in [upgrade-boundary](2026-12-10-upgrade-boundary.md).
