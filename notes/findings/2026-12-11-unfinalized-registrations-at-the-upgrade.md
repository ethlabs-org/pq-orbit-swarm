---
kind: finding
title: The upgrade reads registrations from its starting state with no finality check, so a conflict rooted before the upgrade need not hold re-registered validators accountable; accepted by the owners
status: accepted-risk
severity: low
authors: fradamt-agent:distill
task: -
spec: ethlabs-org/consensus-specs@4f23e3e64ac8de2f2222257263b59bb4205b8315
links: ethlabs-org/consensus-specs:work/56-guide-and-notes@fa9dadf27edbd26643dec194a658e389f814f525, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-keys-and-registration.md
updated: 2026-12-11
---

## Summary

The upgrade takes each validator's XMSS key from the registrations in the state it starts from, with no finality
check. A registration rewritten after the last finalized checkpoint before the upgrade can therefore name different
keys on two branches. A conflict whose last shared finalized checkpoint is before the upgrade then does not hold those
validators' stake accountable: the votes that make the conflict are signed with keys that exist on one branch only, so
evidence from one branch need not verify on the other.

## Where

`specs/_features/pq/fork.md` at the SHA above: `compute_validators` reads
`get_validator_pq_registrations(pre)` and installs each registered key
([L261–300](https://github.com/ethlabs-org/consensus-specs/blob/4f23e3e64ac8de2f2222257263b59bb4205b8315/specs/_features/pq/fork.md#L261-L300)); `get_validator_pq_registrations` filters only legacy keys
([L214–236](https://github.com/ethlabs-org/consensus-specs/blob/4f23e3e64ac8de2f2222257263b59bb4205b8315/specs/_features/pq/fork.md#L214-L236)). Neither looks at finality. Heze lets the withdrawal address overwrite a registration until
the upgrade.

## Evidence

By reading: on two branches that share a finalized checkpoint before the upgrade, a registration included on one
branch only after that checkpoint gives the same validator index a different XMSS key in each upgraded state. A
double vote across the two branches is signed with two keys, and `process_attester_slashing` on either branch verifies
both indexed attestations against its own key, so it rejects the other branch's half. The validator's stake therefore
does not count toward the slashable stake of that conflict. The same point appears in
[upgrade-boundary](../analysis/2026-12-10-upgrade-boundary.md) (item 10) and
[accountable-safety-under-rotation](../analysis/2026-12-10-accountable-safety-under-rotation.md) (across the upgrade).
How much stake can be affected depends on how many registrations are rewritten in the last unfinalized epochs before
the upgrade; it was not measured.

The wording follows the paragraph drafted for fork.md on ethlabs-org/consensus-specs `work/56-guide-and-notes` at
fa9dadf27: "The registrations are taken from the state the upgrade starts from, with no finality check, so a
registration rewritten after the last finalized checkpoint before the upgrade can name different keys on two
branches, and a conflict whose last shared finalized checkpoint is before the upgrade does not hold those validators'
stake accountable. This is accepted; an upgrade that activates only on a finalized epoch closes it."

## Proposed fix

An outside review offered three options:

1. Narrow the window, for example by ignoring registrations included after the last finalized checkpoint.
2. Bound the stake at risk and state the bound.
3. Close it in the protocol.

An upgrade that activates only on a finalized epoch would close it. None is taken.

## Resolution

Accepted risk, by owner ruling (@fradamt, 2026-12-11): "This is fine, we are accepting this at the upgrade". No protocol
change. Whether a one-sentence caveat also goes into fork.md is still open with the owners; the spec is not changed by
this record.
