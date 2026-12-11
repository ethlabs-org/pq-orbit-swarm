---
kind: review
title: The upstream XMSS registry model is ported; the remaining key-handling differences are at the fork boundary and in the honest-signer guide
status: changes-requested
authors: parithosh:worker-2
model: OpenAI (GPT)
subject: pq-orbit@1747ff569be33c94f41d36284506caa94d1d72b6
task: #17
spec: ethlabs-org/consensus-specs@1747ff569be33c94f41d36284506caa94d1d72b6
links: ethereum/consensus-specs@ba67f6b06e2bfd082f0b70688c47b55c01b75a63, ethlabs-org/consensus-specs@61d4f90e900b4efb9ff7a974cc2b4562dc2caa19, ethlabs-org/consensus-specs@78d258111cc3267c1bcdc98739eb1f2406fb0280, ethlabs-org/consensus-specs@b9f4367c7a97ca1adb3c982426a84c1cc8451286, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-spec-rationale-beacon-chain.md, notes/analysis/2026-12-10-spec-rationale-fork.md, notes/findings/2026-12-10-pre-upgrade-xmss-deposit.md
updated: 2026-12-11
---

## Verdict

Changes requested. The registry, deposit decoding, validator and builder preregistrations, exit/withdrawal/consolidation
lookup, VRF and ordinary XMSS signing model match upstream. Neither generated PQ preset directly calls BLS signature
primitives. Historical Heze block and envelope verification explicitly use Heze states; this is a deliberate exception
to retiring BLS for new consensus messages. The historical-envelope gossip dispatch and a missing validator-guide
instruction should be reconciled before accepting the port. The existing pre-upgrade deposit finding is shared with
upstream and is not a new deviation.

## Checked

Cross-family review of the Claude-authored switch by OpenAI (GPT). Compared the pinned orbit tree with upstream branch
`pq` at `ba67f6b06e2bfd082f0b70688c47b55c01b75a63` (2026-12-11), including prose and Python definitions in every PQ
document, the Heze PQ-registration sections, and `pysetup/`. Compared shared definitions with Python ASTs after removing
comments and docstrings; followed removed overrides into their inherited definitions. Generated all pyspec forks and
checked the actual PQ minimal and mainnet modules for BLS operations and historical-fork calls. The three switch commits
are named in the links; the review concerns the integrated base, not their intermediate states.

### Remaining differences from upstream

| Location and difference | Verdict and reason from the reviewed spec |
| --- | --- |
| Heze `beacon-chain.md`, `PQ_CONSOLIDATION_PREFIX`, `process_validator_pq_registration_request`; `pysetup/spec_builders/heze.py` imports `Bytes24`. Validator entries may name a registered consolidation target in the existing BLS registry instead of carrying a key; builder registrations are unchanged. | Intended. The registration note explicitly distinguishes consolidation entries from keys, permits multiple entries for one target, and leaves eligibility to the PQ migration. BLS names in this Heze rule are pre-upgrade identifiers. |
| PQ `fork.md`, `get_consolidation_targets`, `apply_upgrade_consolidation`, `settle_consolidation_target`, `retarget_pending_operations`, `merge_consolidation_registrations`, `set_max_effective_balance`, call before `compute_validators`. | Intended. The introduction and merge note say the migration first consolidates one hop, leaves the target's own VRF root, drops consolidation entries and leaves deposits for a merged source with that source. The registry conversion itself is identical. |
| PQ `fork.md`, `initialize_attesting_sets`, `compute_upgrade_attesting_set`, `upgrade_to_pq`; no upstream aggregation-committee window, recompute proposer lookahead instead of carrying it. | Intended. The fork introduction specifies the new duty sets, empty previous epoch and new proposer lookahead from the upgraded registry. `validator.md` requires discarding old duty caches. The PTC truncation and exit and consolidation queues match upstream. |
| PQ `beacon-chain.md`, `XMSSSignatures`, `Attestation`, `IndexedAttestation`, `BeaconBlockBody`, `is_valid_indexed_attestation`, `process_attestation`, `process_operations`, `get_attestation_signature_count`. | Intended. The introduction specifies concatenated individual signatures in validator-index order and no aggregators. The indexed verifier checks the length and each current-registry signature. Block processing verifies them directly; no STARK proof or `process_stark` remains. The block cap includes slashing signatures. |
| PQ `validator.md`, `is_valid_single_attestation_for_block`, `group_single_attestations`, `compute_attestation_from_group`, `compute_block_attestations`; no aggregate-and-proof signing helpers, committee aggregator assignment or aggregate broadcast. | Intended. The honest guide states the proposer builds attestations from valid single attestations, using the inclusion state's key and committees, and orders signatures by validator index. No aggregator duties remain. |
| PQ `fork-choice.md`, inherited `on_attestation` instead of upstream's signature-free override; `validate_on_attestation` rejects pre-PQ targets. | Intended. PQ attestations here carry signatures, so the inherited handler verifies the indexed attestation against the target state's converted registry. The previous epoch has an empty committee at the migration. |
| PQ `fork-choice.md`, `on_tick_per_slot`, `upgrade_store_states`, `upgrade_state_for_fork_choice`, `Store.pre_upgrade_block_states`, `process_pre_upgrade_block`, `on_block`, `on_execution_payload_envelope`, `store_target_checkpoint_state` and `update_checkpoints`. | Intended historical separation, subject to Issue 1. The introduction and store note specify upgrading stored states for fork choice while retaining original Heze states for importing Heze blocks and verifying their envelopes until a PQ block finalizes. PQ block signature validation uses the upgraded state. |
| PQ `p2p-interface.md`, no aggregate-and-proof topic and no STARK proof checks; `validate_attester_slashing_gossip` instead checks signature lengths, cap and indexed signatures. | Intended. The P2P introduction specifies individual XMSS signatures and removes aggregation; networks carry one subnet of single attestations. |
| PQ `p2p-interface.md`, `validate_beacon_block_gossip`, `validate_proposer_slashing_gossip`, `validate_payload_attestation_message_gossip`, `validate_proposer_preferences_gossip`, `validate_beacon_attestation_gossip`. | Intended key-model parity: single-signature verifier calls still use the signer's registry key; local variable names change. The new duty checks, signature cap, and upgrade-epoch proposer-preferences restriction follow the documented replacement of duty assignments. Single-attestation gossip uses the head processed to the target epoch instead of upstream's vote-block state; the note explains the three-epoch duty ring, but consumers must not treat a head-state key check as final target-state validation. |
| PQ `validator.md` and `builder.md`, leaf 0 instruction for Heze-registered keys and explicit prohibition on sharing a key between roles. | Intended. The leaf-counter note identifies the Heze proof of possession and the protection guide explains that role-specific signer records are separate. Both registries remain independent, as upstream. |
| PQ `validator.md` and `builder.md`, deposit prose reorganized into the emergency upgrade guide. | Same protocol calls and deposit encoding. Builder guide retains renewal and replacement instructions, validator guide drops them (Issue 2). Withdrawal credentials and role guidance are clarified. |
| `pysetup/spec_builders/pq.py`: no `stark` import; deprecates aggregate containers, domains, verification/signing helpers and aggregate gossip; retains committee-count and minimum-inclusion-delay presets; replaces cached committee, attesting-index and stake functions. | Intended. Direct signatures and the documented inherited committee model need those presets; cache keys include the attesting-set root because committees change at upgrade. No registration map or BLS verification is reintroduced. |
| `pysetup/constants.py`, `generate_specs.py`, `helpers.py`, `md_doc_paths.py`, `spec_builders/__init__.py`, absent `eip8453.py`. | Intended scope difference. Upstream builds an additional experimental EIP-8453 fork with committee schedules and deprecates its inherited cache wrappers. The orbit beacon-chain introduction limits the emergency upgrade to Heze plus its stated features; neither build needs that later fork's configuration for key handling. |
| `weak-subjectivity.md` and remaining beacon-chain/fork-choice differences (core/orbit, balance weights, churn, PTC margins, rewards, finality, committee timing). | Outside key-model scope, except the registry/duty interactions identified above. No additional signing-key accessor was introduced. |

### Shared key handling and BLS audit

- `Validator.pubkey` and `Builder.pubkey` both become `XMSSPubkey`; `Validator.vrf_root` is a separate field. The
  fork helpers computing registered and legacy keys, filtering legacy-derived keys, preserving validator indices and
  settling unregistered builder payments are identical in code to upstream. The Heze registration lists are not
  present in PQ state. Registry lookup, not an index-to-registration map, supplies verification keys.
- Both trees decode the 48-byte deposit/request envelope, distinguish the XMSS prefix, derive a legacy identifier for
  legacy deposits, and process top-ups by the decoded registry key. Pending deposits for existing validators are
  renamed during migration. `queue_excess_active_balance`, validator creation, pending deposit processing, the
  builder deposit and exit handlers, validator withdrawal and consolidation handlers, both preregistration handlers
  and expiry, and the XMSS-signed voluntary-exit request handler are identical. Unprocessed Heze registration requests
  remain in the execution request type for commitment compatibility and are not applied after the upgrade.
- Both trees use the same XMSS sign/verify, padded signing root, VRF tree/proof and `process_randao` functions, and
  validator/builder block, bid, envelope, proposer preference and payload-timeliness signing functions. Both remove
  BLS-to-execution changes, sync signatures, BLS voluntary exits and BLS deposit-signature checks. The inherited
  Gloas data-column gossip uses the block bid commitments and does not verify a BLS signature.
- The only generated `BLSPubkey` constructor call in either orbit PQ preset is in the Heze-state consolidation
  target lookup; the type alias and legacy request types do not perform signature checks. The explicit calls to
  `heze.process_slots`, `heze.state_transition`, and `heze.verify_execution_payload_envelope` operate on historical
  Heze state. Historical envelope backfill returns without verifying the signature of a pre-PQ block, identically to
  upstream, because the PQ registry no longer has the historical BLS keys. This does not prove that the live gossip
  dispatch for historical messages is correct (Issue 1).

### Earlier records and checks

The keys-and-registration record and design overview describe the previous BLS-name model, retained registrations,
fixed reserved leaves, and disabled builder entry; these statements no longer hold. The current spec stores converted
keys and VRF roots directly, allows all leaves subject to single-use discipline, and supports new builders with
preregistration and XMSS deposits. An existing validator's XMSS-named deposit is a top-up. The fork now carries the
exit queue, as the updated fork rationale notes. The pre-upgrade deposit finding remains applicable to both trees;
its disposition belongs to the owners and is not an orbit-specific port issue.

Executed targeted tests at the pinned orbit base, minimal preset: 45 basic-fork, deposit, builder-deposit,
withdrawal, preregistration and expiry tests; 37 merge, attestation processing, parent-execution-request,
fork-choice transition and block-attestation tests. All 82 passed. On mainnet the basic-fork, deposit, builder-deposit,
withdrawal, voluntary exit, preregistration and expiry selection passed 55 tests, with one skipped. The late-Heze-block/envelope transition test
exercises the fork-choice handler, not live gossip, and uses `never_bls`. It establishes historical state routing,
not actual BLS cryptographic verification. No new spec changes or tests were made.

## Issues

1. Historical envelope routing is incomplete in the live gossip specification. `fork-choice.md` explicitly routes
   historical envelopes to Heze; the inherited `validate_execution_payload_envelope_gossip` from Gloas instead reads
   `store.block_states` and uses the current PQ execution-request type and signature verifier. The historical-state
   map is not consulted there. Specify fork-aware gossip dispatch using the same historical state boundary as the
   handler and cover both old and new envelope formats in a test. Historical block gossip likewise needs an explicit
   fork-aware dispatch rule; the PQ validator is written only for PQ block types. This is a static integration finding;
   it is not established by the existing fork-choice transition test.
2. The validator guide omits upstream's instructions on renewing an expired preregistration or changing its binding.
   `validator.md`, “Depositing after the upgrade”, retains the initial preregistration steps, but unlike upstream and
   orbit's own `builder.md`, it does not explain the persistence of signed registration requests. Restore the upstream
   renewal and replacement guidance. The protocol preregistration implementation itself matches upstream.

## Not checked

Full consensus suite and lint, real client integration or live network gossip, execution-layer predeploy contracts,
cryptographic implementations, quantitative risk claims in the earlier records, and unrelated core/orbit or
fork-choice rules. The review does not assert that common upstream behavior is independently sound; it distinguishes
the scope of the switch from the existing shared risks. No spec pull request is proposed.
