---
kind: finding
title: An identical resubmission by a consolidation target after the finalized slot is restamped and filtered, which drops the target's key and every source's edge at once
status: open
severity: low
authors: parithosh:worker-5
task: #247
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, notes/findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md, notes/analysis/2026-12-11-fork-side-consolidation-merge.md
updated: 2026-12-14
---

## Summary

Heze restamps a registration's `slot` when its source resubmits, even with
identical bytes. The finality filter at the upgrade keeps only rows written at
or before the finalized slot, so a target that resubmits its identical
self-registration after that slot loses its own key — and, because
`get_consolidation_targets` matches against surviving self-rows, every source
consolidating into that target loses its edge in the same step: the whole star
is treated as unregistered and exits. The restamping itself is the open owner
question recorded in the unfinalized-registrations finding; this finding adds
the consolidation amplification on the fork side.

Against the accepted baseline (SWARM.md, "Rating findings against the accepted
baseline") this is the target owner's own action, and every source consolidated
into that target by choice, so it affects no owner that did not consent to that
target. It is recorded as a **usability concern**, not a consensus risk: an
honest retry has the effect of a deliberate change. It is already on the
owners' list as "make an identical re-registration a no-op".

## Where

- `specs/heze/beacon-chain.md` at the SHA above: the overwrite restamps
  `slot` unconditionally (L775–783).
- `specs/_features/pq/fork.md`: the filter drops the restamped row
  (`remove_unfinalized_registrations`, L178–191); the target then has no
  self-row, so no source's consolidation matches (`get_consolidation_targets`,
  L88–109); the target and its sources all take the unregistered path in
  `compute_validators` (L310–320).

## Evidence

A targeted pyspec run at the SHA above, on the minimal preset
(`probe_merge.py` scenario B in the folder of the analysis record this finding
links): 64 validators all self-registered before the finalized slot; one target
resubmits its identical self-registration one slot after it; five sources
consolidate into it. After `upgrade_to_pq`, the target holds a derived key and
is exited at the fork epoch, the five sources are exited as unregistered with
withdrawability at the fork epoch plus `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`
and their balances kept, all six are absent from the attesting set, and
balances are conserved. One operator action after the finality deadline removes
the whole star from the attesting set.

## Baseline

The same actor is the target owner, and the action is its own: resubmitting its
registration. With the same stake and authority, that owner could already
dissolve the same star by writing a *different* registration after the
finalized slot (the filter drops it and the edges with it) or by not
registering at all — both accepted, since the filter is built to keep only
rows written at or before the finalized slot, and the unfinalized-registrations
finding records the owners' open question about late identical retries rather
than any guarantee that a late row survives. The closest accepted alternative
is therefore the same outcome by a deliberate act.

Checked separately, dimension by dimension:

- **Who is affected:** only the target's own star. Every source consolidated
  into that target by choice, so no owner that did not consent to that target
  is touched; the sources' edges to other targets are unaffected.
- **Fund destination and withdrawal timing:** identical to the baseline case of
  a deliberate late change — run B conserves balances and gives the sources the
  same withdrawability at F + 16,384 epochs. Nothing added.
- **Scale and reversibility:** bounded by the operator's own rows; nothing
  spreads beyond the star.

What the finding adds over the baseline is the trap: an operator who refreshes
*identical* registration bytes after the finality deadline — the deadline the
Heze validator guide states — gets the effect of a deliberate change without
making one. An honest retry silently dissolves every consolidation into that
validator. **A usability concern, not a consensus risk**; the severity rates
only that added confusion, so it stays low.

## Proposed fix

The fork-side cost closes with whichever rule the owners pick for the open
resubmission question: treating an identical resubmission as a no-op (keeping
the earlier `slot`) in Heze removes both the lost key and the dropped edges —
it is already on the owners' list as "make an identical re-registration a
no-op". Without that, operator tooling should warn that resubmitting identical
registration bytes after the finality deadline — the deadline the Heze
validator guide states — also dissolves consolidations into that validator.

## Resolution

Open.
