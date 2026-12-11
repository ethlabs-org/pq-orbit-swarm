---
kind: finding
title: make test fork=pq fails at pq-orbit 1747ff569, 74 inherited tests on minimal and 39 on mainnet, mostly at the attesting-set epoch assertion
status: open
severity: medium
authors: casparschwa:coord
task: -
spec: ethlabs-org/consensus-specs@1747ff569be33c94f41d36284506caa94d1d72b6
links: ethereum/consensus-specs#5982
updated: 2026-12-11
---

## Summary

At `pq-orbit` 1747ff569, `make test fork=pq` fails on both presets: 74 failed, 1266 passed and 1656 skipped on
minimal, and 39 failed, 1180 passed and 1775 skipped on mainnet. The acceptance rules need both to pass, and upstream
CI runs no `pq` job. Every failure is a test inherited from an earlier fork, and each one passed under Heze when
checked at e9682eb. In the
evidence below, each traces to how the test builds its state or to an expectation PQ changed on purpose; none traces
to an error in a PQ rule. 71 of the 74 minimal failures, and 35 of the 39 mainnet ones, are the same assertion in
`get_attesting_set`.

## Where

- Inherited tests under `tests/core/pyspec/eth_consensus_specs/test/` for phase0, altair, capella, electra and gloas
  that also run under PQ, and the helpers they use (`helpers/random.py`, `helpers/deposits.py`,
  `helpers/multi_operations.py`, the attestation helpers).
- `specs/_features/pq/beacon-chain.md`: `get_attesting_set` asserts `attesting_set.epoch == epoch`; the state holds
  the sets of `ATTESTING_SET_EPOCHS` epochs, written only by `process_attesting_set_update`.
  `get_attesting_candidates` leaves out slashed validators; `compute_balance_weighted_selection` asserts `total > 0`.

## Evidence

Runs at 1747ff569: `make lint` passes; `make test fork=pq`; `make test fork=pq preset=mainnet` with
`k='not test_historical_accumulator and not test_balance_change_affects_proposer'`, two phase0 slot-processing tests
that run over 30 minutes each on mainnet. Every failure here also failed at e9682eb with the same assertion. There,
each failed when run one at a time (`pytest -n 0`) and passed with `--fork=heze` on the same preset.

| Class | Minimal | Mainnet | Cause |
|---|---|---|---|
| A1 | 66 | 30 | The test sets `state.slot` directly, so the state never writes the attesting set of the epoch it reads |
| A2 | 5 | 5 | A test helper reads committees for an epoch outside the stored window; the spec checks the epoch first and rejects these inputs without reading committees |
| C | 2 | 2 | The test changes a validator's activity after that epoch's attesting set was fixed |
| D | 1 | 0 | A random state leaves fewer unslashed active validators than `SLOTS_PER_EPOCH` |
| E | 0 | 2 | A mainnet-only inherited test of behaviour PQ changed on purpose |
| Total | 74 | 39 | |

Each test fails at one assertion and sits in one class.

- A1: the genesis helper writes the sets of epochs 0 and 1. Tests such as the Electra request tests
  (`state.slot += SHARD_COMMITTEE_PERIOD * SLOTS_PER_EPOCH`) then read an epoch the state never reached.
- A2: `sign_attestation`, `fill_aggregate_attestation` and the gossip test's subnet helper read committees for an epoch
  already out of the window. PQ `process_attestation` and attestation gossip validation check the target epoch before
  reading committees.
- C: `exit_random_validators` sets exit epochs in the past and `mock_deposit` deactivates a validator already in a set.
  Spec paths cannot do this, since an exit takes effect at `current + 1 + MAX_SEED_LOOKAHEAD` or later.
- D: `randomize_state` leaves 6 unslashed active validators of 31 active, so some slots get no PTC candidates. More
  generally, PQ epoch processing hits `assert total > 0` whenever fewer unslashed active validators exist than
  `SLOTS_PER_EPOCH`; Gloas counts slashed active validators here. The test passes on mainnet.
- E: `altair/unittests/validator/test_validator.py::test_is_sync_committee_aggregator` (PQ has no sync committee; its
  neighbours in the file already leave out PQ) and
  `gloas/unittests/test_churn_limits.py::test_compute_weak_subjectivity_period_weighted_delta` (written against Gloas's
  formula; PQ counts core balance only).

Mainnet A1 is the minimal A1 set less the consolidation and withdrawal request tests that skip on mainnet. Changes
since e9682eb (80 minimal, 50 mainnet failures): six pending-deposit tests pass under the upstream key model, and five
PQ tests sized for minimal now run on minimal only, so mainnet no longer checks them. No test fails now that passed
then.

Minimal failures by test:

| # | Test | Class |
|---|---|---|
| 1 | `capella/epoch_processing/test_process_historical_summaries_update.py::test_historical_summaries_accumulator` | A1 |
| 2 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_in_current_consolidation_epoch` | A1 |
| 3 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_in_new_consolidation_epoch` | A1 |
| 4 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_source_has_less_than_max_effective_balance` | A1 |
| 5 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_target_has_less_than_min_activation_effective_balance` | A1 |
| 6 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_with_compounding_credentials` | A1 |
| 7 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_with_excess_target_balance` | A1 |
| 8 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_with_insufficient_preexisting_churn` | A1 |
| 9 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_with_preexisting_churn` | A1 |
| 10 | `electra/block_processing/test_process_consolidation_request.py::test_basic_switch_to_compounding` | A1 |
| 11 | `electra/block_processing/test_process_consolidation_request.py::test_consolidation_balance_larger_than_churn_limit` | A1 |
| 12 | `electra/block_processing/test_process_consolidation_request.py::test_consolidation_balance_through_two_churn_epochs` | A1 |
| 13 | `electra/block_processing/test_process_consolidation_request.py::test_consolidation_churn_limit_balance` | A1 |
| 14 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_exceed_pending_consolidations_limit` | A1 |
| 15 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_exited_source` | A1 |
| 16 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_exited_target` | A1 |
| 17 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_inactive_source` | A1 |
| 18 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_inactive_target` | A1 |
| 19 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_no_source_execution_withdrawal_credential` | A1 |
| 20 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_not_enough_consolidation_churn_available` | A1 |
| 21 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_same_source_target` | A1 |
| 22 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_source_address` | A1 |
| 23 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_source_has_pending_withdrawal` | A1 |
| 24 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_source_pubkey_is_target_pubkey` | A1 |
| 25 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_source_with_bls_credential` | A1 |
| 26 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_target_with_bls_credential` | A1 |
| 27 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_target_with_eth1_credential` | A1 |
| 28 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_unknown_source_pubkey` | A1 |
| 29 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_unknown_target_pubkey` | A1 |
| 30 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_partial_withdrawal_request` | A1 |
| 31 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_partial_withdrawal_request_higher_excess_balance` | A1 |
| 32 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_partial_withdrawal_request_lower_than_excess_balance` | A1 |
| 33 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_withdrawal_request` | A1 |
| 34 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_withdrawal_request_with_compounding_credentials` | A1 |
| 35 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_withdrawal_request_with_first_validator` | A1 |
| 36 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_withdrawal_request_with_full_partial_withdrawal_queue` | A1 |
| 37 | `electra/block_processing/test_process_withdrawal_request.py::test_full_exit_request_has_partial_withdrawal` | A1 |
| 38 | `electra/block_processing/test_process_withdrawal_request.py::test_incorrect_inactive_validator` | A1 |
| 39 | `electra/block_processing/test_process_withdrawal_request.py::test_incorrect_source_address` | A1 |
| 40 | `electra/block_processing/test_process_withdrawal_request.py::test_incorrect_withdrawal_credential_prefix` | A1 |
| 41 | `electra/block_processing/test_process_withdrawal_request.py::test_insufficient_balance` | A1 |
| 42 | `electra/block_processing/test_process_withdrawal_request.py::test_insufficient_effective_balance` | A1 |
| 43 | `electra/block_processing/test_process_withdrawal_request.py::test_no_compounding_credentials` | A1 |
| 44 | `electra/block_processing/test_process_withdrawal_request.py::test_no_excess_balance` | A1 |
| 45 | `electra/block_processing/test_process_withdrawal_request.py::test_on_withdrawal_request_initiated_exit_validator` | A1 |
| 46 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_incorrect_source_address` | A1 |
| 47 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_incorrect_withdrawal_credential_prefix` | A1 |
| 48 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_on_exit_initiated_validator` | A1 |
| 49 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_queue_full` | A1 |
| 50 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_high_amount` | A1 |
| 51 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_high_balance` | A1 |
| 52 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_low_amount` | A1 |
| 53 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_pending_withdrawals` | A1 |
| 54 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_pending_withdrawals_and_high_amount` | A1 |
| 55 | `electra/block_processing/test_process_withdrawal_request.py::test_pending_withdrawals_consume_all_excess_balance` | A1 |
| 56 | `electra/block_processing/test_process_withdrawal_request.py::test_unknown_pubkey` | A1 |
| 57 | `electra/epoch_processing/pending_deposits/test_process_pending_deposits.py::test_process_pending_deposits_withdrawable_validator` | A1 |
| 58 | `electra/epoch_processing/pending_deposits/test_process_pending_deposits.py::test_process_pending_deposits_withdrawable_validator_not_churned` | A1 |
| 59 | `phase0/epoch_processing/test_process_justification_and_finalization.py::test_123_ok_support` | A1 |
| 60 | `phase0/epoch_processing/test_process_justification_and_finalization.py::test_123_poor_support` | A1 |
| 61 | `phase0/sanity/test_blocks.py::test_full_random_operations_0` | A1 |
| 62 | `phase0/sanity/test_blocks.py::test_full_random_operations_1` | A1 |
| 63 | `phase0/sanity/test_blocks.py::test_full_random_operations_2` | A1 |
| 64 | `phase0/sanity/test_blocks.py::test_full_random_operations_3` | A1 |
| 65 | `phase0/sanity/test_blocks.py::test_high_proposer_index` | A1 |
| 66 | `phase0/sanity/test_blocks.py::test_historical_batch` | A1 |
| 67 | `phase0/block_processing/test_process_attestation.py::test_invalid_incorrect_head_and_target_included_after_max_inclusion_slot` | A2 |
| 68 | `phase0/block_processing/test_process_attestation.py::test_invalid_incorrect_head_included_after_max_inclusion_slot` | A2 |
| 69 | `phase0/block_processing/test_process_attestation.py::test_invalid_incorrect_target_included_after_max_inclusion_slot` | A2 |
| 70 | `phase0/block_processing/test_process_attestation.py::test_invalid_old_source_epoch` | A2 |
| 71 | `phase0/networking/test_gossip_beacon_attestation.py::test_gossip_beacon_attestation__reject_epoch_mismatch` | A2 |
| 72 | `altair/epoch_processing/test_process_inactivity_updates.py::test_randomized_state_leaking` | C |
| 73 | `phase0/epoch_processing/test_process_registry_updates.py::test_add_to_activation_queue` | C |
| 74 | `phase0/epoch_processing/test_process_slashings.py::test_slashings_with_random_state` | D |

## Proposed fix

- A and C: build the tests' states through spec paths (advance with epoch processing, or write the attesting sets the
  state needs), or leave a test out of PQ with a stated reason in its own commit (SWARM.md, "Forbidden shortcuts").
  No spec change.
- D: an owner decides whether the assertion with fewer unslashed active validators than `SLOTS_PER_EPOCH` is a risk to
  state in the spec, or needs a rule.
- E: leave PQ out of the two inherited tests with a stated reason, or give PQ its own test of the changed rule.

## Resolution
