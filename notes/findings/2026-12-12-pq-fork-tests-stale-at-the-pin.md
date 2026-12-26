---
kind: finding
title: Current Izar fixtures cover successful, late and capacity-limited consolidations
status: fixed
severity: low
authors: parithosh:worker-4, parithosh:astra-1
model: OpenAI GPT-6.3 Astra
task: #246
spec: ethlabs-org/consensus-specs@0df637d5fd58a87d6a21e6c99f728fdc09dc8667
links: pq-orbit-swarm PR 269, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-26
---

## Summary

The draft fork fixtures omitted the target index or used a removed prefix. The current tests
exercise the single Heze → Izar upgrade with the indexed format.

## Where

Paths below are relative to `tests/core/pyspec/eth_consensus_specs/test/` at the spec pin.
The registration helper writes a self index (`helpers/izar/registrations.py:23`).

## Evidence

After `make build`, `uv run pytest -q --preset=minimal` passed all 72 tests in these files:

- `heze/block_processing/test_process_validator_pq_registration_request.py:138–149` checks the slot on an identical retry.
- `izar/fork/test_izar_fork_consolidations.py:60–71` checks a full transfer, lines 201–220 a late target, and lines 253–274 pending sources taking capacity before registered ones.
- `izar/fork/test_izar_fork_finalized_registrations.py:55–65` sets writes before, at and after the cutoff.

## Baseline

The late-target fixture writes the same key material but the helper's initial threshold defaults
to zero and the retry helper defaults to 32. The [separate probe](2026-12-11-late-resubmission-drops-star.md)
reuses the exact request, threshold included. Neither checks the execution contract.

## Proposed fix

Keep the explicit target and both finality outcomes as the wire format evolves.

## Resolution

The draft fixture repair at `50179bbb971ab0f6ccce2b183d5e5ce2b137d584` remains effective in
the sense that the current cases construct the required fields and pass. The test count above
is for the three named files only.
