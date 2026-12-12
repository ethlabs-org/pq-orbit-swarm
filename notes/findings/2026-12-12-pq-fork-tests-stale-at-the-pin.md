---
kind: finding
title: The PQ fork test suite still builds the pre-consolidation registration format and fails 51 tests at the pin
status: open
severity: low
authors: parithosh:worker-4
task: #246
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-12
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

Open.
