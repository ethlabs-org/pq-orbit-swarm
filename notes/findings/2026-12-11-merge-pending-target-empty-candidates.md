---
kind: finding
title: The draft merge lets every active candidate consolidate into a not-yet-active target, which empties the upgrade's draw and fails the transition in the proposer lookahead
status: open
severity: low
authors: parithosh:worker-5
task: #247
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5989, #251, notes/analysis/2026-12-11-fork-side-consolidation-merge.md, notes/analysis/2026-12-11-registration-consolidations-5987.md
updated: 2026-12-14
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

Against the accepted baseline (SWARM.md, "Rating findings against the accepted
baseline") this is not added disruption: owners can already remove their own
active weight by not registering, and a merge into a pending target matches
that for active weight. The finding is recorded as a **proof obligation** and
a **gap in the readiness condition**, not as a severity finding; the Baseline
section below rates the added harm dimension by dimension.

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

## Baseline

The same actors — the consolidating owners, with the same stake and authority —
can already remove their own active weight from the upgrade's draws by not
registering. That is the closest accepted alternative, and acceptance is
clear: the filter and the readiness discussion treat registration as voluntary
(SWARM.md's own example names not registering as what owners can already do),
and EthLib PR #37, reviewed by the integrator (swarm #251), carries a
`pendingBaseline` proof that consolidating into a pending target leaves the
same active actual-balance total as not registering, with eligible keys fixed.
The empty-candidates run therefore matches that baseline for active weight and
adds no new way to disrupt the fork. What it disproves is the readiness
premise as written: `specs/_features/pq/fork.md` L48–49 says "The upgrade
needs at least one validator whose registration is finalized", which the
integrator's ruling on #251 restates — active, unslashed candidates are needed
in the upgrade epoch and in the next — and the code agrees, since
`get_attesting_candidates` (pq `beacon-chain.md` L1396–1404) selects on
`is_active_validator` and `not slashed`.

Checked separately, dimension by dimension:

- **Fund destination:** the merge conserves balances into the target (run A) —
  the destination the owners chose when they submitted the consolidations, and
  the same mechanics as any consolidation into an active target. Nothing added.
- **Withdrawal timing:** the sources exit at F with withdrawability at F
  itself (fork.md L125–130; run A), the merge path's accepted rule for any
  consolidation consumed at the upgrade, with no churn. Nothing added by the
  empty-candidates shape; consolidation-as-exit is the actor's own choice.
- **Effects on other owners:** no other owner's funds or keys are touched. The
  remaining effect, the transition failing for everyone, is the readiness gap
  itself rather than a new power over others' stake.

What the finding adds over the baseline is a **proof obligation** — the
readiness premise must be restated as non-empty active, unslashed candidates
at F and F+1 and proved for the executable upgrade — and a **gap in the
readiness condition**: the weaker sentence at fork.md L48–49 is still in the
draft and does not imply the code's requirement. The severity rates only that:
no new consensus risk, so this is a proof obligation and readiness gap, not a
severity finding.

## Proposed fix

Restate the readiness premise and fix the sentence, then decide the gate
separately. The docs half is the smallest change: replace the fork.md L48–49
sentence with the restated premise (active, unslashed candidates are needed at
F and F+1; "at least one validator whose registration is finalized" is not
enough) — a proposal already with the owners via #251 — and carry the restated
premise into the readiness condition so it is proved, not assumed. If the
owners want a stronger guarantee, add a gate to `upgrade_to_pq` after the
merge: either check that `get_attesting_candidates` for the upgrade epoch is
non-empty and fail with a clear error, or reject consolidations into targets
that are not active at F in `get_consolidation_targets` (the source is then
treated as unregistered, as any stale edge is); the check costs one pass over
the validators at the upgrade. Which of the two behaviours the owners want —
fail loudly, or strand the sources — is a design choice; today's silent crash
serves neither.

## Resolution

Open.
