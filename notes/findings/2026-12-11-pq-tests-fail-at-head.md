---
kind: finding
title: make test fork=pq passes on minimal at pq-orbit 81116d48b and fails 5 tests on mainnet, two random-operations tests reading committees outside the held epochs, two inherited tests of rules PQ changed, and a PQ test whose setup leaves 17 attesters for 32 slots
status: open
severity: medium
authors: casparschwa:coord, kevaundray:t241
task: #241
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: ethereum/consensus-specs#5982, ethlabs-org/consensus-specs#9, notes/analysis/2026-12-11-low-registration-fork.md, notes/analysis/2026-12-11-long-leak-and-recovery.md
updated: 2026-12-11
---

## Summary

At `pq-orbit` 81116d48b, `make test fork=pq` passes on minimal (1355 passed, 1669 skipped, none failed) and fails on
mainnet (5 failed, 1223 passed, 1796 skipped). The acceptance rules need both presets to pass, and upstream CI runs no
`pq` job. Since the first version of this record, pinned at 1747ff569, all 74 minimal failures are gone: 61 tests pass
now that the shared helpers keep the attesting set when they jump slots, and 13 are left out of PQ with a stated
reason. Of the 39 mainnet failures, 35 are gone the same way and 4 remain; one mainnet failure is new,
`pq/sanity/test_blocks.py::test_outside_attesting_set_proposes_blocks`. None of the five traces to an error in a PQ
rule: each comes from how a test builds its state or from an expectation PQ changed on purpose.

## Where

- `tests/core/pyspec/eth_consensus_specs/test/helpers/multi_operations.py`: `get_random_attester_slashings` draws the
  slot of each slashing's attestation from the last `SLOTS_PER_HISTORICAL_ROOT` slots (8192 on mainnet, 64 on
  minimal) and builds it with `get_valid_attestation`, which reads that slot's committees.
- `tests/core/pyspec/eth_consensus_specs/test/pq/sanity/test_blocks.py`: `test_outside_attesting_set_proposes_blocks`
  (`CORE_SIZE` 32, `ORBIT_SIZE` 0) moves every odd validator index outside the attesting set with
  `move_outside_attesting_set` (`helpers/pq/attesting_set.py`), after the genesis helper (`helpers/genesis.py`) put
  every validator in the core of epochs 0 and 1.
- `altair/unittests/validator/test_validator.py::test_is_sync_committee_aggregator` and
  `gloas/unittests/test_churn_limits.py::test_compute_weak_subjectivity_period_weighted_delta`, inherited tests that
  run under PQ on mainnet.
- `specs/_features/pq/beacon-chain.md`: `get_attesting_set` asserts `attesting_set.epoch == epoch` (the state holds
  `ATTESTING_SET_EPOCHS` = 3 sets: the previous, current and next epochs); `compute_ptc` concatenates the committees
  of a slot, and `compute_balance_weighted_selection` asserts `total > 0` on them.

## Evidence

Runs at 81116d48b, full `make test fork=pq` and `make test fork=pq preset=mainnet` with no `k` filter (the two slow
phase0 tests the earlier version left out of mainnet ran this time; the mainnet run took 26 minutes). Failures and
counts are from the junit report each run writes. The traces below come from prints added to a test and a helper in
a scratch copy, never committed.

### Failing tests at 81116d48b

Minimal: none.

Mainnet, by cause:

| Class | Test | Assertion |
|---|---|---|
| A2 | `phase0/sanity/test_blocks.py::test_full_random_operations_1[mainnet]` | `assert attesting_set.epoch == epoch` in `get_attesting_set` (built spec `tests/core/pyspec/eth_consensus_specs/pq/mainnet.py:8180`), from `get_beacon_committee`, via `helpers/attestations.py:255` (`fill_aggregate_attestation`), `helpers/attester_slashings.py:12`, `helpers/multi_operations.py:105` (`get_random_attester_slashings`) |
| A2 | `phase0/sanity/test_blocks.py::test_full_random_operations_3[mainnet]` | The same, along the same path |
| E | `altair/unittests/validator/test_validator.py::test_is_sync_committee_aggregator[mainnet]` | `AttributeError: module 'eth_consensus_specs.pq.mainnet' has no attribute 'is_sync_committee_aggregator'` at `test_validator.py:332` |
| E | `gloas/unittests/test_churn_limits.py::test_compute_weak_subjectivity_period_weighted_delta[mainnet]` | `assert Epoch(258) == Epoch(259)` at `test_churn_limits.py:81` |
| F | `pq/sanity/test_blocks.py::test_outside_attesting_set_proposes_blocks[mainnet]` | `assert total > 0` in `compute_balance_weighted_selection` (built spec `mainnet.py:6404`), from `compute_ptc`, `process_ptc_window`, `process_epoch`, `process_slots` at `pq/sanity/test_blocks.py:55` |

- A2, a helper reads committees of an epoch the state no longer holds. `run_test_full_random_operations` moves the
  state `SHARD_COMMITTEE_PERIOD` epochs ahead with `advance_past_shard_committee_period`, which since a8c87b37b keeps
  the attesting sets of the epochs around the new slot, so the step that failed at 1747ff569 passes. The block's
  attester slashings then fail. Trace on mainnet: the state is at epoch 256 and holds the sets of epochs 255, 256 and
  257; the slot range covers epochs 0 to 255; `_1` draws one slashing at slot 7482 (epoch 233) and `_3` one at slot
  5334 (epoch 166), and `get_attesting_set` rejects both epochs. `_0` draws no slashing, and `_2` is left out of PQ.
  Minimal passes by chance: its range covers epochs 56 to 63 of a state at epoch 64, `_1` draws slot 507 (epoch 63,
  held) and `_3` draws no slashing. The spec is right to reject: PQ `process_attester_slashing` reads no committees,
  and an attestation of a past epoch needs the attesting set of that epoch, which the state drops after one epoch.
- E, as at 1747ff569: PQ has no sync committee (the neighbours of `test_is_sync_committee_aggregator` in its file
  already leave out PQ), and the weak subjectivity test expects Gloas's formula over all active balance where PQ
  counts the core's balance only.
- F, the test leaves fewer attesters than slots. Trace on mainnet (256 validators, `SLOTS_PER_EPOCH` 32):

  | Point in the test | Held attesting sets (epoch, core size) |
  |---|---|
  | Genesis | (0, 256), (1, 256) |
  | After `set_fork_in_past`, epoch 3 | (2, 32), (3, 32), (4, 32) |
  | After moving the 128 odd indices outside | (2, 17), (3, 17), (4, 17) |
  | End of epoch 3, `process_ptc_window` fills epoch 5 | (3, 17), (4, 17), (5, 17) |

  The genesis helper puts all 256 validators in the core of epochs 0 and 1. The first updates cut the core to the 32
  best ranked (`compute_core_indices_and_update_churn`: the target is the top `CORE_SIZE`). The test then moves out
  every odd index, 15 of those 32, so the core keeps 17, and with entry churn off
  (`CONSOLIDATION_CHURN_LIMIT_QUOTIENT` 2^40) no validator enters. With no orbit the attesting set is those 17. Epoch 5
  has 32 slots of one committee each, so 15 slot committees are empty; the first, slot 160, reaches
  `compute_balance_weighted_selection` with no candidate. On minimal (64 validators, 8 slots) the same steps leave a
  core of 16 of the top 32, enough for 8 slots, so it passes there, but with a core of 16 where the docstring describes
  "a full core". So the cause is the test's setup, not a spec bug, and not a fixture with no validator outside the
  attesting set: the test does put validators outside, but takes them out of a core already cut to `CORE_SIZE`
  rather than out of the validators the core leaves out. The spec's behaviour with fewer attesters than slots is
  known: [low-registration-fork](../analysis/2026-12-11-low-registration-fork.md) and
  [long-leak-and-recovery](../analysis/2026-12-11-long-leak-and-recovery.md) hit the same assertion at toy sizes and
  find that on mainnet it needs fewer than 32 attesting-set candidates in all.
- F on the #114 branch: [ethlabs-org/consensus-specs#9](https://github.com/ethlabs-org/consensus-specs/pull/9)
  (`kevaundray:work/114-genesis-core-cap`@1d0d6ac42dc0fec55ffdd0821806d79867d43ded, 81116d48b merged in, open,
  not yet merged) starts the PQ test genesis from `initialize_attesting_sets`, so the core holds at most `CORE_SIZE`
  validators, and changes this test to move outside only the validators the full core leaves out
  (`get_outside_core`), then asserts the core is still `CORE_SIZE`. With the same trace there, the held cores stay at
  32 after moving 224 validators (mainnet) or 32 (minimal) outside, and the test passes on both presets. That branch
  fixes F in the test, so F needs no separate change.

### Changes since 1747ff569

43 commits. The earlier version listed 74 minimal and 39 mainnet failures in classes A1 (66 and 30), A2 (5 and 5), C
(2 and 2), D (1 and 0) and E (0 and 2).

- Fixed, the test now passes: 61 minimal and 23 mainnet tests of class A1. 0dbf77001 (`tests: keep the attesting set
  when shared tests jump slots`) adds `set_slot_without_processing` and `advance_past_shard_committee_period`, which
  keep the attesting sets of the epochs around a new slot, and uses them in the Electra consolidation and withdrawal
  request tests, the historical summaries test, the pending deposits test and `test_historical_batch` (58 tests).
  a8c87b37b (`tests: keep the attesting set in the random operations helper`) uses the second in the random operations
  helper: `test_full_random_operations_0`, `_1` and `_3` pass on minimal.
- Fixed by leaving PQ out, with a stated reason in its own commit: 13 tests, 75c51dd2d (`tests: skip PQ for shared
  tests that need state the ring does not keep`), on both presets: all five of A2, both of C, D, and five of A1
  (`test_123_ok_support`, `test_123_poor_support`, `test_full_random_operations_2`, `test_high_proposer_index`,
  `test_process_pending_deposits_withdrawable_validator`). Twelve of them failed on mainnet before; D passed there.
  The commit gives D's reason as rewards and penalties that follow Gasper, not the core and orbit rules.
- Remaining: on mainnet only, `test_full_random_operations_1` and `_3`, now class A2 (above), and the two E tests.
- New: `test_outside_attesting_set_proposes_blocks[mainnet]`, class F. The test and its setup are the same as at
  1747ff569, where it ran on mainnet and passed. There `update_core` displaced core validators only to seat entrants
  (`get_displaced_core_validators` returns none when no validator enters), so the 256-validator genesis core stayed
  whole and moving out the odd indices left 128 attesters. 8dc82d0e2 (`pq: write update_core as a ranked cut and an
  entry walk`) made the update cut the core to `CORE_SIZE` by rank first, which leaves 17. The same change is why the
  minimal run now has a core of 16 instead of the 32 the docstring describes (issue #114).

The per-test list of the earlier version, with each test's result now:

| # | Test | Class at 1747ff569 | Minimal at 81116d48b | Mainnet at 81116d48b |
|---|---|---|---|---|
| 1 | `capella/epoch_processing/test_process_historical_summaries_update.py::test_historical_summaries_accumulator` | A1 | passes (0dbf77001) | passes |
| 2 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_in_current_consolidation_epoch` | A1 | passes (0dbf77001) | not run on mainnet |
| 3 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_in_new_consolidation_epoch` | A1 | passes (0dbf77001) | not run on mainnet |
| 4 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_source_has_less_than_max_effective_balance` | A1 | passes (0dbf77001) | not run on mainnet |
| 5 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_target_has_less_than_min_activation_effective_balance` | A1 | passes (0dbf77001) | not run on mainnet |
| 6 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_with_compounding_credentials` | A1 | passes (0dbf77001) | not run on mainnet |
| 7 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_with_excess_target_balance` | A1 | passes (0dbf77001) | not run on mainnet |
| 8 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_with_insufficient_preexisting_churn` | A1 | passes (0dbf77001) | not run on mainnet |
| 9 | `electra/block_processing/test_process_consolidation_request.py::test_basic_consolidation_with_preexisting_churn` | A1 | passes (0dbf77001) | not run on mainnet |
| 10 | `electra/block_processing/test_process_consolidation_request.py::test_basic_switch_to_compounding` | A1 | passes (0dbf77001) | passes |
| 11 | `electra/block_processing/test_process_consolidation_request.py::test_consolidation_balance_larger_than_churn_limit` | A1 | passes (0dbf77001) | not run on mainnet |
| 12 | `electra/block_processing/test_process_consolidation_request.py::test_consolidation_balance_through_two_churn_epochs` | A1 | passes (0dbf77001) | not run on mainnet |
| 13 | `electra/block_processing/test_process_consolidation_request.py::test_consolidation_churn_limit_balance` | A1 | passes (0dbf77001) | not run on mainnet |
| 14 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_exceed_pending_consolidations_limit` | A1 | passes (0dbf77001) | not run on mainnet |
| 15 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_exited_source` | A1 | passes (0dbf77001) | not run on mainnet |
| 16 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_exited_target` | A1 | passes (0dbf77001) | not run on mainnet |
| 17 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_inactive_source` | A1 | passes (0dbf77001) | not run on mainnet |
| 18 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_inactive_target` | A1 | passes (0dbf77001) | not run on mainnet |
| 19 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_no_source_execution_withdrawal_credential` | A1 | passes (0dbf77001) | not run on mainnet |
| 20 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_not_enough_consolidation_churn_available` | A1 | passes (0dbf77001) | passes |
| 21 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_same_source_target` | A1 | passes (0dbf77001) | not run on mainnet |
| 22 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_source_address` | A1 | passes (0dbf77001) | not run on mainnet |
| 23 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_source_has_pending_withdrawal` | A1 | passes (0dbf77001) | not run on mainnet |
| 24 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_source_pubkey_is_target_pubkey` | A1 | passes (0dbf77001) | not run on mainnet |
| 25 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_source_with_bls_credential` | A1 | passes (0dbf77001) | not run on mainnet |
| 26 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_target_with_bls_credential` | A1 | passes (0dbf77001) | not run on mainnet |
| 27 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_target_with_eth1_credential` | A1 | passes (0dbf77001) | not run on mainnet |
| 28 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_unknown_source_pubkey` | A1 | passes (0dbf77001) | not run on mainnet |
| 29 | `electra/block_processing/test_process_consolidation_request.py::test_incorrect_unknown_target_pubkey` | A1 | passes (0dbf77001) | not run on mainnet |
| 30 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_partial_withdrawal_request` | A1 | passes (0dbf77001) | not run on mainnet |
| 31 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_partial_withdrawal_request_higher_excess_balance` | A1 | passes (0dbf77001) | not run on mainnet |
| 32 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_partial_withdrawal_request_lower_than_excess_balance` | A1 | passes (0dbf77001) | not run on mainnet |
| 33 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_withdrawal_request` | A1 | passes (0dbf77001) | passes |
| 34 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_withdrawal_request_with_compounding_credentials` | A1 | passes (0dbf77001) | passes |
| 35 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_withdrawal_request_with_first_validator` | A1 | passes (0dbf77001) | passes |
| 36 | `electra/block_processing/test_process_withdrawal_request.py::test_basic_withdrawal_request_with_full_partial_withdrawal_queue` | A1 | passes (0dbf77001) | not run on mainnet |
| 37 | `electra/block_processing/test_process_withdrawal_request.py::test_full_exit_request_has_partial_withdrawal` | A1 | passes (0dbf77001) | passes |
| 38 | `electra/block_processing/test_process_withdrawal_request.py::test_incorrect_inactive_validator` | A1 | passes (0dbf77001) | passes |
| 39 | `electra/block_processing/test_process_withdrawal_request.py::test_incorrect_source_address` | A1 | passes (0dbf77001) | passes |
| 40 | `electra/block_processing/test_process_withdrawal_request.py::test_incorrect_withdrawal_credential_prefix` | A1 | passes (0dbf77001) | passes |
| 41 | `electra/block_processing/test_process_withdrawal_request.py::test_insufficient_balance` | A1 | passes (0dbf77001) | passes |
| 42 | `electra/block_processing/test_process_withdrawal_request.py::test_insufficient_effective_balance` | A1 | passes (0dbf77001) | passes |
| 43 | `electra/block_processing/test_process_withdrawal_request.py::test_no_compounding_credentials` | A1 | passes (0dbf77001) | passes |
| 44 | `electra/block_processing/test_process_withdrawal_request.py::test_no_excess_balance` | A1 | passes (0dbf77001) | passes |
| 45 | `electra/block_processing/test_process_withdrawal_request.py::test_on_withdrawal_request_initiated_exit_validator` | A1 | passes (0dbf77001) | passes |
| 46 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_incorrect_source_address` | A1 | passes (0dbf77001) | passes |
| 47 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_incorrect_withdrawal_credential_prefix` | A1 | passes (0dbf77001) | passes |
| 48 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_on_exit_initiated_validator` | A1 | passes (0dbf77001) | passes |
| 49 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_queue_full` | A1 | passes (0dbf77001) | not run on mainnet |
| 50 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_high_amount` | A1 | passes (0dbf77001) | not run on mainnet |
| 51 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_high_balance` | A1 | passes (0dbf77001) | not run on mainnet |
| 52 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_low_amount` | A1 | passes (0dbf77001) | not run on mainnet |
| 53 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_pending_withdrawals` | A1 | passes (0dbf77001) | not run on mainnet |
| 54 | `electra/block_processing/test_process_withdrawal_request.py::test_partial_withdrawal_request_with_pending_withdrawals_and_high_amount` | A1 | passes (0dbf77001) | not run on mainnet |
| 55 | `electra/block_processing/test_process_withdrawal_request.py::test_pending_withdrawals_consume_all_excess_balance` | A1 | passes (0dbf77001) | passes |
| 56 | `electra/block_processing/test_process_withdrawal_request.py::test_unknown_pubkey` | A1 | passes (0dbf77001) | passes |
| 57 | `electra/epoch_processing/pending_deposits/test_process_pending_deposits.py::test_process_pending_deposits_withdrawable_validator` | A1 | left out of PQ (75c51dd2d) | left out of PQ |
| 58 | `electra/epoch_processing/pending_deposits/test_process_pending_deposits.py::test_process_pending_deposits_withdrawable_validator_not_churned` | A1 | passes (0dbf77001) | passes |
| 59 | `phase0/epoch_processing/test_process_justification_and_finalization.py::test_123_ok_support` | A1 | left out of PQ (75c51dd2d) | left out of PQ |
| 60 | `phase0/epoch_processing/test_process_justification_and_finalization.py::test_123_poor_support` | A1 | left out of PQ (75c51dd2d) | left out of PQ |
| 61 | `phase0/sanity/test_blocks.py::test_full_random_operations_0` | A1 | passes (a8c87b37b) | passes |
| 62 | `phase0/sanity/test_blocks.py::test_full_random_operations_1` | A1 | passes (a8c87b37b) | fails (A2) |
| 63 | `phase0/sanity/test_blocks.py::test_full_random_operations_2` | A1 | left out of PQ (75c51dd2d) | left out of PQ |
| 64 | `phase0/sanity/test_blocks.py::test_full_random_operations_3` | A1 | passes (a8c87b37b) | fails (A2) |
| 65 | `phase0/sanity/test_blocks.py::test_high_proposer_index` | A1 | left out of PQ (75c51dd2d) | left out of PQ |
| 66 | `phase0/sanity/test_blocks.py::test_historical_batch` | A1 | passes (0dbf77001) | passes |
| 67 | `phase0/block_processing/test_process_attestation.py::test_invalid_incorrect_head_and_target_included_after_max_inclusion_slot` | A2 | left out of PQ (75c51dd2d) | left out of PQ |
| 68 | `phase0/block_processing/test_process_attestation.py::test_invalid_incorrect_head_included_after_max_inclusion_slot` | A2 | left out of PQ (75c51dd2d) | left out of PQ |
| 69 | `phase0/block_processing/test_process_attestation.py::test_invalid_incorrect_target_included_after_max_inclusion_slot` | A2 | left out of PQ (75c51dd2d) | left out of PQ |
| 70 | `phase0/block_processing/test_process_attestation.py::test_invalid_old_source_epoch` | A2 | left out of PQ (75c51dd2d) | left out of PQ |
| 71 | `phase0/networking/test_gossip_beacon_attestation.py::test_gossip_beacon_attestation__reject_epoch_mismatch` | A2 | left out of PQ (75c51dd2d) | left out of PQ |
| 72 | `altair/epoch_processing/test_process_inactivity_updates.py::test_randomized_state_leaking` | C | left out of PQ (75c51dd2d) | left out of PQ |
| 73 | `phase0/epoch_processing/test_process_registry_updates.py::test_add_to_activation_queue` | C | left out of PQ (75c51dd2d) | left out of PQ |
| 74 | `phase0/epoch_processing/test_process_slashings.py::test_slashings_with_random_state` | D | left out of PQ (75c51dd2d) | left out of PQ |
| 75 | `altair/unittests/validator/test_validator.py::test_is_sync_committee_aggregator` | E | not run on minimal | fails (E) |
| 76 | `gloas/unittests/test_churn_limits.py::test_compute_weak_subjectivity_period_weighted_delta` | E | passes | fails (E) |


## Proposed fix

No spec change for any of the five.

- A2 (`test_full_random_operations_1` and `_3`): in the test helper. From PQ on, `get_random_attester_slashings`
  should draw each slashing's attestation slot from epochs whose attesting set the state holds (the previous and
  current epochs), not from the last `SLOTS_PER_HISTORICAL_ROOT` slots. A test fix in the `tests` stream; it also
  stops the minimal result from depending on the random draw.
- E (`test_is_sync_committee_aggregator`, `test_compute_weak_subjectivity_period_weighted_delta`): in the tests.
  Leave PQ out of each with a stated reason in its own commit (SWARM.md, "Forbidden shortcuts"), or give PQ its own
  test of the changed rule (PQ's weak subjectivity period over the core's balance).
- F (`test_outside_attesting_set_proposes_blocks`): in the test and the genesis helper, which
  [ethlabs-org/consensus-specs#9](https://github.com/ethlabs-org/consensus-specs/pull/9) (task #114) already changes;
  traced above, it passes on both presets there. Recheck F on mainnet once #9 lands; no other change is needed.
- Carried from the earlier version: PQ epoch processing fails at `assert total > 0` in `compute_ptc` whenever the
  attesting set has fewer members than `SLOTS_PER_EPOCH`, since a slot committee is then empty (Gloas draws committees
  from all active validators, slashed ones included). No failing test hits this from a reachable state now (F reaches
  it from a test setup, D is left out of PQ). The analyses linked above find that on mainnet it needs fewer than 32
  attesting-set candidates in all. Whether to state it as an accepted risk or give it a rule is an owner's call.

## Resolution
