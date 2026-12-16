---
kind: analysis
title: A shared parent can fix orbit duties for local ties but cannot settle an old split
status: final
authors: research:orbit-choice
task: -
spec: ethlabs-org/consensus-specs@eda0e51e7ff0411b57e2947a285225c4f5ad059a
links: notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-spec-rationale-fork-choice.md
updated: 2026-12-16
---

## Question

Can orbit attestations resolve disagreements without first choosing a chain to supply the voters? This extends the [history of the two-set rule](2026-12-10-core-only-finality.md) to comparisons during long justification delays.

## Method

Consider two viable block children at a single step of [Gloas head selection](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/specs/gloas/fork-choice.md#L619-L675). Fix the slot, store, justified checkpoint J and boost. Keep [core weights](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/specs/_features/pq/fork-choice.md#L325-L386) unchanged. This is a hypothetical comparator, not a change to the spec.

## Result

The parent supplies a common electorate for a recent split even with old J. For current epoch N, let d be the last slot of N−2. [The transition](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/specs/_features/pq/beacon-chain.md#L1933-L1953) fixes N's set on entry to N−1. The [committee seed](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/specs/phase0/beacon-chain.md#L1496-L1540) also depends on the completed N−2 mix. Thus all descendants of a PQ block at or after d share those duties. At d, advance a copy one slot. Require genuine PQ states for J and the parent, and a tagged N set. Otherwise abstain. A parent before d is insufficient even if every child seen so far skips d: an earlier child can still arrive.

For distinct block roots only, compare unchanged boosted weight, then orbit support, then root. Leave full versus empty alone. Count a validated N orbit duty only after its slot, once at J effective balance, with matching index and key in J and the duty state. Exclude J core, slashed validators and known equivocators. Require the shared dependent root and payload-aware support for the child. Keep duty evidence separately from global latest messages, ignoring conflicting records for a duty. Recompute on J changes and drop everything from the previous epoch at rollover.

Why filter before selecting a vote? Suppose J's root R is at slot 30 of the preceding epoch. One continuation skips slot 31 and the boundary, another fills slot 31. Both descend from R. [Viability](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/specs/phase0/fork-choice.md#L435-L474) can admit both with recent sources. Processing R through empty slots fixes a draw for the first continuation only. A validator can vote in J on the first and have a J+1 duty only on the second. Its later vote can [replace the earlier message](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/specs/gloas/fork-choice.md#L987-L1014) even inside a 32-slot window. Neither a membership mask nor an age test recovers that earlier evidence.

Current-epoch expiry excludes the last slot's duties entirely because votes first count one slot later. A rolling alternative takes the last 32 completed slots, applies the common-parent cutoff for each duty epoch and gives each identity only its newest eligible scheduled duty, zero if silent. To cap extra weight at B, scale each slot's scheduled balances down proportionally to at most B/32 before checking delivery, rounding down. The sum cannot reverse a boosted lead greater than B. This bound applies to a single comparison. It does not cover future changes to boost, balances or confirmation. Unlike the current-epoch rule, previous duties can still influence comparisons across different current shuffling roots.

## What it means for the spec

Keep core-only. In a fixed store the tie-only rule preserves every strict weight comparison and directly leaves old splits alone. It can replace an arbitrary root tie with wider support, but two nodes that previously agreed can split over one delayed vote for the lower root. Expiry alone can reverse the result. A changed head can affect subsequent proposals, votes and justification. No network convergence or fast-confirmation guarantee follows from the local ordering.

## Open questions

How often do ties with usable orbit evidence occur? Do they reduce reorgs relative to root ordering after accounting for differential delivery, stale core membership and checkpoint changes? A positive answer needs a multi-slot comparison with the same network inputs.
