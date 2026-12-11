---
kind: finding
title: The PTC of the upgrade epoch and the next is Heze's draw, so below about 70–73% registration it lacks 17 key holders in an expected slot of the 64, below 50% in most slots, and with key merges at any registration; drawing it from the upgraded state removes the empty seats
status: open
severity: low
authors: casparschwa:orbit-10
task: #49
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: ethereum/consensus-specs#5982, notes/analysis/2026-12-11-low-registration-fork.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-upgrade-boundary.md
updated: 2026-12-11
---

## Summary

`upgrade_to_pq` keeps the PTC window that Heze drew for the upgrade epoch F and for F+1, cut to its first 32 seats.
Seats held by validators that did not register, that were exiting, or that merged into another validator at the fork
cannot vote, since those validators hold a legacy key no one can sign with. A timely payload over the PTC needs 17 of
32 seats, so the PTC loses its majority in an expected slot of F and F+1 once about 30% of Heze's active stake has no
key: below about 72.5% of today's stake registered with today's exit queue still in Heze at F, about 70% if it has
emptied, and in most slots below 50%. With key merges, the sources'
seats are empty too: 36 of the 64 slots fail even with everyone registered. The upgrade already redraws the proposers
of F and F+1 from the upgraded state for the same reason; drawing the PTC there too gives every seat to a key holder.

## Where

- [`upgrade_to_pq`](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L498-L587)
  in `specs/_features/pq/fork.md`: `ptc_window` keeps `ptc[:PTC_SIZE_PQ]` of each of Heze's committees, while the
  proposer lookahead of F and F+1 is recomputed after `initialize_attesting_sets`.
- `compute_validators` and `merge_consolidation_registrations` in the same file give unregistered validators and merge
  sources `compute_legacy_xmss_pubkey`.
- Gloas's `payload_timeliness` and `payload_data_availability` need more than `ptc_size // 2` matching votes, where
  `ptc_size` counts every seat, empty ones included (17 of 32):
  [gloas fork-choice.md L341-L344](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/gloas/fork-choice.md#L341-L344).
  PQ's `has_payload_vote_margin` (votes for minus votes against above 12 of 32) does not bind when empty seats cast
  nothing.

## Evidence

- **Run** (minimal preset, at the SHA above): `spec_runs.py` in
  `notes/analysis/2026-12-11-low-registration-fork/` builds Heze states with 30, 50 and 70% of stake registered, in
  four orders, with and without key merges, and runs the spec's `upgrade_to_pq`. In all 24 runs a seat of F's or
  F+1's window can vote exactly when its holder kept a key: 1,170 of 3,072 seats over all runs, against 1,188
  expected from the registered share. Calling PQ's `compute_ptc` on the upgraded state for every slot of F and F+1
  gave seats only to key holders, in all 21 runs whose attesting set is large enough to draw a PTC.
- **Model** on the finalized mainnet validator set of 2026-12-11 (slot 15,844,256): per slot, seats able to vote are
  Binomial(32, q), q the share of Heze's active stake that keeps a key
  ([ptc-at-32](../analysis/2026-12-11-ptc-at-32.md) checked this against Heze's own draw).

| Registered share of today's stake | q | Slots below 17, per slot | Expected over the 64 slots of F and F+1 | At least one |
| ---: | ---: | ---: | ---: | ---: |
| 99.4% (everyone who can) | 95% | 1e-13 | 7e-12 | 7e-12 |
| 74% | 71% | 1% | 0.62 | 46% |
| 70% | 67% | 3.2% | 2.1 | 88% |
| 50% | 48% | 66% | 42 | 100% |
| 30% | 29% | ~100% | 64 | 100% |
| 99.4%, every owner merges to 8,192 | 50% | 56% | 36 | 100% |

A slot without 17 votes cannot keep a timely payload ahead of a boosted next proposer that builds on the empty
payload; the builder still pays its bid. Liveness is not affected, since empty seats cast no "no" votes.

## Proposed fix

After `initialize_attesting_sets(post)` in `upgrade_to_pq`, fill the window's entries for F and F+1 with PQ's
`compute_ptc` on the upgraded state, keeping F−1's (the window holds F−1, F and F+1, and `get_ptc` reads F at offset
`SLOTS_PER_EPOCH` and F+1 at `2 * SLOTS_PER_EPOCH`):

```python
    # [New in PQ]
    for i, ptc_epoch in enumerate((epoch, epoch + 1)):
        start_slot = compute_start_slot_at_epoch(Epoch(ptc_epoch))
        for offset in range(SLOTS_PER_EPOCH):
            post.ptc_window[(i + 1) * SLOTS_PER_EPOCH + offset] = compute_ptc(
                post, Slot(start_slot + offset)
            )
```

This is what Gloas's own upgrade does with `initialize_ptc_window`, and what this upgrade does for proposers. It
makes the merge-source remap trial of [ptc-at-32](../analysis/2026-12-11-ptc-at-32.md) unnecessary. Costs: the PTC
duties of F and F+1 come from the upgraded state, like their proposer duties, so they are known only once F−1's last
block is; a node that cached Heze's PTC for F or F+1 holds a stale view, which the PTC IGNORE trial of
[upgrade-boundary](../analysis/2026-12-10-upgrade-boundary.md) §7 already handles; and a test that the window's F and
F+1 entries equal `compute_ptc` on the upgraded state. The rest of the window behaviour is unchanged. Not built as a
branch here; the run above calls `compute_ptc` on the upgraded state and checks its seats.

The alternative is to accept the exposure: it lasts 64 slots and costs payload protection only, and it matters only
if registration is below about 70–73% or owners merge.

## Resolution

Open.
