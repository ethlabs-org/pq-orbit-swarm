---
kind: analysis
title: Why each beacon-chain function in pq-orbit is written as it is, the rationale cut from the spec's notes
status: final
authors: fradamt:readability
task: -
spec: ethlabs-org/consensus-specs@6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e
links: ethlabs-org/consensus-specs@ada64f49b593e04541d9dd43a50c42170a6aaf6c, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-upgrade-boundary.md
updated: 2026-12-11
---

## Question

Why is each constant and function of the PQ beacon chain (`specs/_features/pq/beacon-chain.md`, and
`weak-subjectivity.md`) written as it is? Until
[6ebfd376d](https://github.com/ethlabs-org/consensus-specs/blob/6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e/specs/_features/pq/beacon-chain.md)
the spec's notes carried this reasoning. The readability pass cuts each note to the one or two sentences an implementer
needs, as upstream specs do. This record keeps the rest.

## Method

Each section takes the note of one constant or function at 6ebfd376d, the `pq-orbit` commit the readability pass is based on, whose notes are uncut,
and keeps what the shortened note drops: the reasons, edge cases and design history. Where another record already
covers a topic, the section links to it. The shortened notes are on `pq-orbit` from ada64f49b (see `links`).
No behaviour changed.

## Result

### Introduction

The introduction now lists the EIPs and the three changes specific to PQ. It used to also explain each part of the
design:

- **Keys.** As in EIP-8530, the upgrade puts each XMSS public key registered in Heze in place of its validator's or
  builder's BLS public key, and gives the others a derived key that cannot sign. Execution layer requests name a
  validator or builder by `XMSS_DEPOSIT_PREFIX` followed by its XMSS public key. See
  [keys-and-registration](2026-12-10-keys-and-registration.md).
- **RANDAO.** XMSS signatures are not unique, so a proposer could grind a signature-based RANDAO reveal. A validator's
  record therefore also holds its VRF root, the root of a Merkle tree whose leaf for a slot commits to a secret for that
  slot. Its RANDAO reveal is the secret for the slot with the leaf's Merkle branch, a `VRFProof`, which the proposer
  committed to before the upgrade. The branch holds only commitments, so it reveals no other secret.
- **Exits.** A validator signs its voluntary exit with its XMSS key, and the system contract verifies the signature, so
  the voluntary exit request it emits carries none. Anyone can submit a signed exit. The block body no longer has
  `voluntary_exits`, since their BLS signatures could be forged.
- **Attestations.** A block carries at most `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` attestation signatures, counting
  those of its attester slashings. The proposer builds the attestations of its block from the single attestations it
  receives.
- **Attesting set.** Only the attesting set attests, which bounds the signatures a slot needs. Justification and
  finalization count the target votes of the core only, so the orbit, drawn anew each epoch, never takes part in a
  supermajority link. Everything else that weighs votes, and every churn limit, counts the attesting set; only the base
  reward counts all active stake. Candidates are the active validators that are not slashed. The core keeps its members
  that are still candidates, and an entrant with a higher effective balance than the lowest of them, or one filling a
  freed seat, enters within the entry budget. The orbit's votes count at their own effective balance, and its flag
  rewards and penalties are scaled so that in expectation a validator outside the core is paid as an attester. An active
  validator outside the attesting set still proposes, can be slashed, and exits, withdraws and consolidates as before.
- **Deposits.** As in EIP-8530, a deposit for a new validator names `XMSS_DEPOSIT_PREFIX` followed by its XMSS public key,
  and the first 36 bytes of its signature field are its VRF root. A deposit for a key that a validator holds tops it up;
  any other creates a validator with that key, whatever its balance, activated as before the upgrade. A new validator
  named by a BLS public key gets a derived key and is exited at once. A deposit carries no signature, so anyone who sees
  a deposit for a new key can get a deposit for the same key with its own withdrawal credentials applied first; only a
  preregistration protects against this. A new builder named by a BLS public key initiates its exit at once. A builder
  deposit names its key in the same format as a validator's.
- **Preregistrations.** As in EIP-8205, the holder of a key can first bind it to its withdrawal credentials and VRF root,
  with a preregistration signed by the key and verified by the system contract. While the binding is active, a deposit
  for the key is discarded unless it matches, and the matching deposit consumes the binding. Builders preregister the
  same way, with withdrawal credentials only.
- **Removed.** Sync committees, since their aggregate signatures are BLS, and with them the light client protocol, which
  this upgrade does not replace. `BLSToExecutionChange`, since its BLS signature could be forged. Payload attestations
  in blocks, whose aggregates are BLS; the payload timeliness committee, reduced to `PTC_SIZE_PQ` members, still
  broadcasts its votes, which fork choice uses.

### Constants and presets

- **`XMSS_RESERVED_LEAVES`.** The reserved leaves hold the proof of possession of an EIP-8483 registration at leaf 0,
  preregistrations and voluntary exits. *Changed after 6ebfd376d in [f7f5bf997](https://github.com/ethlabs-org/consensus-specs/commit/f7f5bf9973d8ff7c9474573d3bf4d8e84238cd39):
  `XMSS_RESERVED_LEAVES` is dropped, as in upstream pq.*

- **Incentivization weights.** Sync committees are removed, so their weight goes to the source and target flags. The
  weights still sum to `WEIGHT_DENOMINATOR`, and the flag weights to `WEIGHT_DENOMINATOR - PROPOSER_WEIGHT`. The
  proposer's reward for including attestations therefore keeps its denominator, and an epoch in which every validator
  attests issues the full base reward, as before the removal. Without sync aggregates, `process_block` no longer issues
  sync committee rewards, so issuance is unchanged. See [rewards-and-issuance](2026-12-10-rewards-and-issuance.md).
- **`ATTESTING_SET_EPOCHS`.** The state holds the attesting sets of the previous epoch, whose attestations blocks still
  include and rewards count, of the current one, and of the next, whose duties validators look ahead to.
- **`MAX_EFFECTIVE_BALANCE_PQ`.** Only a validator with compounding withdrawal credentials can choose a maximum above
  `MAX_EFFECTIVE_BALANCE_ELECTRA`. Every other one keeps `MAX_EFFECTIVE_BALANCE_ELECTRA`.
- **`MAX_ATTESTATION_SIGNATURES_PER_BLOCK`.** It is at least two slots of a full attesting set, so a block after a
  missed slot carries both slots' attestations. It bounds the attestation signatures of a block, those of attester
  slashings included, to about 1.85 MiB however votes split across heads. `MAX_ATTESTATIONS_ELECTRA` attestations leave
  room for several distinct votes per slot in such a block. See
  [networking-and-block-limits](2026-12-10-networking-and-block-limits.md).

### Containers

- **`Attestation`.** The signatures are in the order of the attesters' validator indices, so `get_indexed_attestation`
  passes them on to the `IndexedAttestation` unchanged. Bytes beyond the signatures of the attesters fail the length
  check of `is_valid_indexed_attestation`.
- **`ValidatorPreregistration`.** `expiry_epoch` is the absolute deadline computed when the preregistration is stored,
  so a later change to `PREREGISTRATION_EXPIRY_EPOCHS` affects only newly stored records.
- **`BeaconState`.** `process_attesting_set_update` writes the epoch after next over the oldest attesting set.
- **`AttestingSet`.** `orbit_candidate_count` scales the orbit's rewards (`scale_orbit_deltas`).
  *Changed after 6ebfd376d in [2aef45d3d](https://github.com/ethlabs-org/consensus-specs/commit/2aef45d3df72e8731ab5ae826485d18d6bd78667): the scaling moved to the end of `get_flag_index_deltas`, and
  `scale_orbit_deltas` is gone.*

### Helpers

- **`xmss_verify`.** No signature at a reserved leaf is accepted. Those leaves sign the messages that system contracts
  verify, such as the proof of possession at leaf 0. These messages are public and often made with tools other than the
  validator client, so a second message signed at one of these leaves would let anyone forge signatures at it.
  *Changed after 6ebfd376d in [f7f5bf997](https://github.com/ethlabs-org/consensus-specs/commit/f7f5bf9973d8ff7c9474573d3bf4d8e84238cd39): `xmss_verify` accepts a
  signature at any leaf, as upstream pq does. The validator guide's leaf counter starts a registered key at leaf 1,
  since leaf 0 signs the proof of possession, and exits and preregistrations are signed at a new leaf.*
- **`compute_vrf_leaf`.** A leaf commits to its index as well as its secret, so no two leaves of a tree are the same
  even if its secrets repeat. A validator cannot save work by repeating a small subtree instead of computing the whole
  tree.
- **`get_max_effective_balance`.** Zero, which a switch to compounding credentials leaves, means
  `MAX_EFFECTIVE_BALANCE_ELECTRA`, so those validators keep their credentials and their sweep. A stored value can only
  raise the maximum, never lower it below `MAX_EFFECTIVE_BALANCE_ELECTRA`. Heze does not read these bytes, so a
  validator whose deposit stored a lower value can hold up to `MAX_EFFECTIVE_BALANCE_ELECTRA` at the upgrade. A lower
  maximum would cut its effective balance at the next update and let the sweep withdraw the rest without exit churn.
  Lower sweep thresholds are EIP-8148's, not this fork's. A deposit can choose the value, including a deposit made before
  the upgrade, from which the value takes effect. The upgrade sets it to `MAX_EFFECTIVE_BALANCE_PQ` for a validator it
  merges above `MAX_EFFECTIVE_BALANCE_ELECTRA`. Nothing else changes it: an EIP-7251 switch request only switches `0x01`
  credentials to compounding, as before the upgrade. Every reader of the maximum effective balance goes through this
  function, so the effective balance still changes only in `process_effective_balance_updates`. See
  [maxeb-8192](2026-12-10-maxeb-8192.md).
- **`get_attesting_set`.** The assertion catches a read outside the epochs the state holds, which would otherwise return
  the attesting set of an epoch three apart. The upgrade writes an empty attesting set for the epoch before it.
- **`get_active_validator_indices`.** The function keeps its inherited name so that every inherited caller that weighs
  votes or totals active stake counts the attesting set: committees, the payload timeliness committee, builder payments,
  attestation rewards, the inactivity leak, the proportional slashing penalty, and every churn limit. Justification
  counts the core only (`process_justification_and_finalization`), and so does the weak subjectivity period. Only the
  base reward counts all active stake. `is_active_validator` keeps its meaning, so a validator outside the attesting set
  still proposes, can be slashed, and exits, withdraws and consolidates through the same churn. A slashed validator
  outside the attesting set adds its effective balance to `state.slashings` as any other, which raises the penalty
  measured against the stake of the attesting set.
- **`get_beacon_proposer_indices`.** Proposers are drawn from the attesting candidates, in the attesting set or not.
- **`get_base_reward_per_increment` and `get_total_active_stake`.** The base reward is the one total over all active
  stake, so a change of the attesting set changes no validator's base reward.
- **`get_attester_base_reward`.** The proposer's reward for including an attestation is built from the base rewards of
  its attesters. The reward of an orbit validator is multiplied as its flag rewards are, so the proposer is paid in
  expectation as if every candidate attested.
- **`remove_validator_preregistration`.** Removal preserves the order of the remaining records, which the state root
  commits to.

### The core

See [core-entry-and-churn](2026-12-10-core-entry-and-churn.md) for the analysis behind these rules.

- **`get_core_entry_churn_limit`.** The entry budget of the core is this displacement churn, half the consolidation
  churn, plus the effective balance of the core validators that left, which funds the seats they freed.
  `compute_weak_subjectivity_period` counts the displacement churn in full, since an entrant joins the attesting set and
  the validator it replaces leaves it. It also counts exit churn in full, since the seat an exit frees refills.
- **`get_core_rank`.** Validators rank by effective balance, and on a tie by a hash of the epoch's orbit seed and their
  index, drawn anew each epoch. Ranking ties by index would put the validators with the lowest indices first in line for
  every freed seat, and would close a core of validators at the same effective balance to every other validator at that
  balance. With the hash, a candidate tied with the lowest-ranked core validator displaces it if it ranks higher, within
  the entry budget, so tied validators rotate through the core at the pace of core entry churn.
- **`update_core` and its helpers** (`get_core_entry_budget`, `get_qualified_core_entrants`,
  `compute_funded_core_entrants`, `get_displaced_core_validators`, `compute_updated_core`). Entrants enter in order of rank, into a free seat or in place of the
  last-ranked core validator, while the entry budget covers their effective balance. The budget is what waiting entrants
  accumulated, plus `get_core_entry_churn_limit`, plus the effective balance of the core validators that left by exiting
  or being slashed. What leaves the core funds the seats it frees, and an entrant larger than that waits for the excess.
  An entrant that does not fit keeps the budget for the next epoch, so a validator of up to `MAX_EFFECTIVE_BALANCE_PQ`
  enters in time. Once no entrant waits, nothing accumulates. The effective balance entering the core over any run of
  epochs is therefore at most the budget carried into them, plus their churn, plus what left the core. The carry is at
  most `MAX_EFFECTIVE_BALANCE_PQ`.
- **`update_core` during an inactivity leak (`is_core_entry_frozen`).** An activation needs a finalized eligibility epoch, so no validator enters
  the core during a leak, and the budget gains no churn. It keeps the effective balance of the core validators that
  leave, up to `MAX_EFFECTIVE_BALANCE_PQ`, so their seats refill once the leak ends: at once up to that balance, then
  from later departures and churn. The cap keeps core entry after a leak stricter than activation after a stall, where
  every validator whose eligibility epoch becomes finalized activates at once. A core that the leak has emptied takes
  entrants within the budget, since justification counts only the core: an empty core would justify with no votes,
  since its total is floored at `EFFECTIVE_BALANCE_INCREMENT`.
- **`process_attesting_set_update`.** The attesting set of the epoch after next is fixed when its seed is, from the
  effective balances, registrations and finality of the state at the end of the current epoch. Its committees, and the
  duties of its validators, are therefore known an epoch ahead, as its proposers are, and caches keyed by the seed or the
  dependent root stay correct. It runs once effective balances are final.

### Epoch processing

- **`process_justification_and_finalization`.** Only the target votes of the core count, against the stake of the
  current epoch's core. The core changes within the churn limits, as the active set does in Heze, except that the seat
  of a slashed validator refills outside them, funded by its effective balance (`update_core`); the validator that left
  is slashable already. Two conflicting finalized checkpoints therefore make at least a third of the core's stake
  slashable, less what churned between them. The orbit is drawn anew each epoch, so counting its votes would subtract up
  to its weight from that bound. Its votes are still paid, and count neither here nor in fork choice. See
  [core-only-finality](2026-12-10-core-only-finality.md) and
  [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md).
- **`process_rewards_and_penalties`.** An orbit validator is one of `orbit_candidate_count` validators that could have
  been drawn, so its flag rewards and penalties are scaled by that count over the orbit size. In expectation a
  registered validator outside the core is then paid and penalized as an attester for the same record. Its inactivity
  penalty is not scaled: the leak has to drain only the core, whose votes justify, and it does so as in Heze. The
  inactivity score of a validator outside the core moves only in the epochs it is in the orbit, so over a leak it loses
  about (orbit size)² / (candidate count) of what a core validator loses.
  *Changed after 6ebfd376d in [2aef45d3d](https://github.com/ethlabs-org/consensus-specs/commit/2aef45d3df72e8731ab5ae826485d18d6bd78667): the PQ `process_rewards_and_penalties` is gone, and
  `get_flag_index_deltas` scales the orbit's flag rewards and penalties at its end, with identical results.*
- **`get_flag_index_deltas`.** The previous epoch's participating stake is weighed against the total of the previous
  epoch's attesting set, whose members it holds, not against the current epoch's. The orbit is drawn anew each epoch,
  so the current epoch's attesting set can hold less stake than the previous epoch's participants, and a reward share
  above 1 would overpay.
- **`process_preregistration_expiry`.** Expiry is evaluated against the epoch of the latest payload, since its execution
  requests are applied only in the next block. A preregistration is therefore kept until every payload before its
  `expiry_epoch` has had its requests checked against it, even across empty epochs.

### Block processing

- **`apply_pending_deposit`.** Deposits carry no signature, so a deposit for a new validator is not verified. The
  validator of a legacy deposit is exited without exit churn since it was never active, and becomes withdrawable after
  `MIN_VALIDATOR_WITHDRAWABILITY_DELAY` epochs, as after any exit.
- **`process_randao`.** The proposer committed to its secrets when its VRF root was registered, so it cannot grind the
  reveal and can only withhold its block, as with BLS. Heze lets a validator update the VRF root of its registration
  without a new XMSS key (ethereum/consensus-specs#5956), so a validator can change its VRF root until the upgrade, but
  not after.
- **`apply_parent_execution_payload`.** It queues the builder payment, processes the parent's execution requests, and
  updates payload availability and the latest block hash. `process_parent_execution_payload` calls it during block
  processing, and the validator calls it during block production before computing withdrawals. PQ registration
  requests stay part of the payload's execution requests, whose root the bid commits to, but are not processed:
  registration ends at the upgrade.

- **`process_parent_execution_payload`.** The bid of a full parent from before the upgrade commits to the Heze
  `ExecutionRequests` type, so the parent's requests are checked against that type, and it cannot include voluntary exit
  or preregistration requests. The upgrade assumes that `HEZE_FORK_EPOCH < PQ_FORK_EPOCH` and that the chain has a block
  after the Heze upgrade, so the bid of a full parent is never a Gloas bid. Otherwise a block after the upgrade can build
  on such a parent only as empty.

### Weak subjectivity: `compute_weak_subjectivity_period`

Entry into the core counts at weight 1, as consolidation churn does: an entrant joins the attesting set, and the
validator it replaces leaves it while staying slashable. Exit churn counts at weight 1, not 2/3: an exit also frees a
core seat, which a new validator fills, funded by the effective balance that left, as an activation that weighs 1/3.
After an inactivity leak, at most `MAX_EFFECTIVE_BALANCE_PQ` that left the core during it enters at once (`update_core`).
The total is the stake of the core, whose votes justify. The orbit is drawn anew each epoch, but it takes no part in
justification, so its turnover needs no term. The churn limits count the attesting set, so they are slightly larger than
limits on the core alone would be, which only shortens the period.

## What it means for the spec

Nothing changes in behaviour. When a note in `beacon-chain.md` changes meaning, update the section here in the same
change.

## Open questions

None beyond those in the linked records.
