---
kind: finding
title: An identical late retry costs the target its registered key and skips every incoming consolidation
status: open
severity: low
authors: parithosh:worker-5, parithosh:astra-1
model: OpenAI GPT-6.3 Astra (recheck)
task: #247
spec: ethlabs-org/consensus-specs@0df637d5fd58a87d6a21e6c99f728fdc09dc8667
links: pq-orbit-swarm PR 267, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-26
---

## Summary

Retrying a target's identical self-registration changes its recorded slot. If that slot is
later than the start of the finalized epoch at migration, Izar installs the derived key and
skips transfers into the target, even from sources whose own writes met the cutoff.

## Where

Heze overwrites the slot in place (`specs/heze/beacon-chain.md:598–605`). Izar never restores
an older version (`specs/izar/fork.md:74–76,95–127`). Both pending and registered transfers
reject legacy targets (lines 165–172,235–250). Lines 271–289 set legacy exit timing.

## Evidence

In the minimal pyspec, start with 64 active self-registered validators at 32 ETH each with
distinct compounding addresses. At slot 0 set validator 0's threshold to 256 ETH and register
sources 1 through 5 into it. Keep the finalized slot at 0 and call `upgrade_to_izar` at epoch 1.
These are controlled pre-states, not a simulation of finality.

| Last action | Target balance | Sources retaining 32 ETH |
|---|---:|---:|
| No retry | 192 ETH | 0 |
| Repeat the target request at slot 0 | 192 ETH | 0 |
| Repeat the identical target request at slot 1, including threshold | 32 ETH | 5 |
| Repeat only source 1's request at slot 1 | 160 ETH | 1 |

All runs conserved balances. In the late target case all six retained their execution addresses,
exited at epoch 1, became withdrawable at 16,385 and were absent from the active set at epoch 1.
The sources are legacy even on success because they registered transfers instead of keys.
The retry additionally removes the target from active duties and leaves the funds at the sources.

## Baseline

The same withdrawal address could deliberately change the target's threshold at the same slot
for the same fee. That would give the same cutoff, destinations and withdrawal timing.
Izar explicitly specifies that a late update supersedes a finalized registration for both
targets and sources (`specs/izar/fork.md:74–76,202–204,543–546`), and Heze's
`test_process_validator_pq_registration_request__resubmission_updates_slot` confirms that
even an identical retry updates the slot.

Every affected source chose that target. The retry cannot redirect funds or invalidate unrelated
targets. There is no fallback to the earlier row at migration. The added risk is **usability**:
an operator can get the effect of a deliberate change while trying to confirm an existing one.

## Proposed fix

Extend the warning in `specs/izar/fork.md:543–546`: even an identical rewrite after the
finalized slot counts as a late write and also drops incoming transfers from other owners.

## Resolution

Open. The single Izar upgrade still exhibits the behavior. No change to retry semantics is assumed.
