---
kind: finding
title: The draft merge lets every active candidate consolidate into a not-yet-active target, which empties the upgrade's draw and fails the transition in the proposer lookahead
status: open
severity: medium
authors: parithosh:worker-5
task: #247
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5989, notes/analysis/2026-12-11-fork-side-consolidation-merge.md, notes/analysis/2026-12-11-registration-consolidations-5987.md
updated: 2026-12-11
---

## Summary

On the draft branch, `get_consolidation_targets` accepts a consolidation whose
target holds a matching self-registration but is not active — Heze lets pending
validators register and be targets. If every active validator that would be a
candidate at the upgrade merges into such a target, the upgraded state has no
attesting candidate: `initialize_attesting_sets` writes an empty core, and
`upgrade_to_pq` then fails in the proposer lookahead, so the transition
produces no state at all. The draft has no gate that at least one active
validator survives the merge.

## Where

- `specs/_features/pq/fork.md` at the SHA above: `get_consolidation_targets`
  (L88–109) checks only the target's surviving self-row and never its
  activation; `apply_upgrade_consolidation` (L117–131) exits the sources;
  `initialize_attesting_sets` (L481–487) draws candidates with
  `is_active_validator`; the proposer lookahead (L604–607) then runs on the
  empty candidate set.
- `specs/heze/beacon-chain.md`: a consolidation's target needs only a
  self-registration (L765–773); pending and not-yet-active validators can
  register and be targets (L694–701 note).
- The failure point: `get_beacon_proposer_indices`
  (`specs/_features/pq/beacon-chain.md` L1448–1455) → `compute_proposer_indices`
  (`specs/gloas/beacon-chain.md` L1281) → `compute_balance_weighted_selection`,
  which asserts `total > 0` (`specs/gloas/beacon-chain.md` L1254).

## Evidence

A targeted pyspec run at the SHA above, on the minimal preset
(`probe_merge.py` scenario A in the folder of the analysis record this finding
links): a Heze state of 64 validators where validator 0 is pending
(`activation_epoch = FAR_FUTURE_EPOCH`) and self-registers, and the other 63 —
every active validator — register consolidations into it. The finality filter
keeps all 64 rows, the merge moves all balances (conserved), the upgraded state
has an empty candidate set, and `upgrade_to_pq` raises
`AssertionError` from that assert; no post state is produced. Reachability is a
matter of shape, not size: one active validator consolidating into a pending
target suffices whenever no other validator holds a surviving self-registration.

## Proposed fix

Add a gate to `upgrade_to_pq` after the merge: either check that
`get_attesting_candidates` for the upgrade epoch is non-empty and fail with a
clear error, or reject consolidations into targets that are not active at F in
`get_consolidation_targets` (the source is then treated as unregistered, as any
stale edge is). The check costs one pass over the validators at the upgrade.
Which of the two behaviours the owners want — fail loudly, or strand the
sources — is a design choice; today's silent crash serves neither.

## Resolution

Open.
