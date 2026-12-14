---
kind: finding
title: Updating the PQ fork fixtures fixed 51 failures from the old registration format
status: fixed
severity: low
authors: parithosh:worker-4, parithosh:astra-1
model: OpenAI GPT-6.3 Astra, via parithosh's own API account (revision)
task: #246
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-14
---

## Summary

At the pin, `make test fork=pq k=fork` fails 51 of 471 tests (164 passed, 256 skipped; rerun
confirmed). The fork transition suite still assumes the pre-#5989 registration format, so the
drafts' own fork behavior is covered by a red suite, and the finality filter's effect on a
consolidation edge has no passing test.

## Where

- tests/core/pyspec/eth_consensus_specs/test/helpers/pq/fork.py:65 — `register_xmss_pubkeys`
  builds registrations without `target_index` and `sweep_threshold`, so every registration defaults
  to `target_index = 0` and is treated as a consolidation into validator 0 at the upgrade.
- tests/core/pyspec/eth_consensus_specs/test/pq/fork/test_pq_fork_finalized_registrations.py:52,
  tests/core/pyspec/eth_consensus_specs/test/pq/fork/test_pq_fork_merge.py:40 and :201 — reference
  the removed `PQ_CONSOLIDATION_PREFIX`.
- tests/core/pyspec/eth_consensus_specs/test/pq/fork/test_pq_fork_merge.py:161-162 — asserts a
  validator's withdrawal credentials are unchanged by the fork, which the #5989 rewrite (registered
  validators get compounding credentials with the requested cap) changes by design.

## Evidence

The heze block-processing tests for the three spec files the drafts change
(`process_consolidation_request`, `initiate_validator_consolidation`,
`process_validator_pq_registration_request`) pass (54 passed, 8 skipped), so the failures are
confined to the fork transition suite and follow from the stale helper and fixtures above.

## Baseline

The fork suite's coverage of the new behavior is currently a red suite, not a green one: the
restamp counterexample (an identical resubmission after the finalized slot drops the registration
and every consolidation edge into it) has no passing test at the pin.

## Proposed fix

Update the helper and the three test files to the `ValidatorPQRegistration` container (explicit
`target_index` and `sweep_threshold`), and add coverage for the finality filter over consolidation
edges — both the drop and the survive case.

## Resolution

Fixed on `pq-orbit-consolidations` by ethlabs-org/consensus-specs@50179bbb971ab0f6ccce2b183d5e5ce2b137d584,
a tests-only fast-forward from the pin. The branch owner reported 1,356 PQ minimal tests passed
and none failed on task #246. Both outcomes are covered under `tests/core/pyspec/eth_consensus_specs/test/pq/fork/`:

- `test_pq_fork_finalized_registrations.py:95-132` drops 5 → 3 with a late source and 7 → 6
  with a late target. Balances stay put and both sources exit.
- `test_pq_fork_merge.py:93-121` merges 5 and 9 into 3 with finalized slot-zero registrations.
  The target receives 3,200 ETH in total. This checks survival at the inclusive cutoff.

The late-target fixture sets the slot directly. It does not exercise the identical resubmission
through the request handler that can produce that state.
