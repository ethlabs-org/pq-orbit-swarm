---
kind: finding
title: The validator preregistration store drains 64 entries an epoch at full, so a contract fee target of two or more requests per payload holds it full at the minimum fee and every later preregistration is silently dropped
status: open
severity: low
authors: parithosh:worker-5
task: #68
spec: ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e
links: notes/reviews/2026-12-11-open-review-claude.md
updated: 2026-12-11
---

## Summary

The consensus layer stores at most `PREREGISTRATIONS_LIMIT` (2^19) validator preregistrations, drops each one
`PREREGISTRATION_EXPIRY_EPOCHS` (2^13) epochs after it was stored, and accepts at most
`MAX_VALIDATOR_PREREGISTRATION_REQUESTS_PER_PAYLOAD` (2^6, or 64) per payload. In steady state the store holds
inflow-per-epoch × 2^13 entries; once full it drains 2^19 / 2^13 = 64 entries an epoch, which is two per payload.
Whether the store can be held full is therefore decided by the execution-layer contract's fee target, and the
consensus spec does not state a target for the PQ preregistration request type.

EIP-8205's contract prices preregistration requests with a fee that rises exponentially only while demand exceeds
`TARGET_PREREGISTRATION_REQUESTS_PER_BLOCK = 1`, and its parameter note reasons that the store cannot be exhausted at
the target rate because it then stabilises at about half full (2^18 entries). That reasoning holds only while the
target stays below the drain of two per payload. If the contract for the PQ request type sets its target at two or
more per payload, demand at the minimum fee covers the drain: the store fills from empty in at most 2^13 epochs
(about 36 days at two per payload, faster above) and then stays full, and
`process_validator_preregistration_request` silently returns for every later request. The requester has already paid
the execution-layer fee, which is not refunded. With the store full, a plain deposit is again the only path for a new
key, which is the front-running the preregistration store exists to prevent.

The closest precedent for a PQ-material queue points the other way: EIP-8483 sets
`TARGET_VALIDATOR_PQ_REGISTRATION_REQUESTS_PER_BLOCK = 512`, which is 16 per payload. A PQ preregistration contract
sized in that style saturates the store in about 32 epochs. The consensus-layer cap of 64 per payload admits an
inflow 32 times the drain, so the preset pairing is safe only under a target the spec never states.

## Where

At `3d396fa7a`, `specs/_features/pq/beacon-chain.md`:

- `process_validator_preregistration_request` (L3043–L3068): returns silently when
  `len(state.validator_preregistrations) >= PREREGISTRATIONS_LIMIT` (L3052–L3053).
- `remove_validator_preregistration` (L2207–L2221): an entry is removed when
  `latest_payload_epoch >= preregistration.expiry_epoch`, with
  `expiry_epoch = current_epoch + PREREGISTRATION_EXPIRY_EPOCHS` (L3066).
- Presets (L521–L524): `MAX_VALIDATOR_PREREGISTRATION_REQUESTS_PER_PAYLOAD = 2^6`,
  `PREREGISTRATIONS_LIMIT = 2^19`, `PREREGISTRATION_EXPIRY_EPOCHS = 2^13`. EIP-8205's own preset keeps the same
  limit and expiry window but caps the payload at `2^2` requests.
- Builder preregistrations (L3071–L3097) share the shape: the same store limit and expiry against a smaller
  per-payload cap, with the same silent drop.

## Evidence

Exact rules and arithmetic, no run needed. The store's steady-state size is inflow-per-epoch × 2^13 epochs of
residence: an entry created at epoch e is removed at the first boundary with
`latest_payload_epoch >= e + 2^13`. At EIP-8205's stated target of one request per payload (32 an epoch), the store
stabilises at 32 × 2^13 = 2^18 entries, half full, matching the parameter note in the EIP. Holding it full needs a
sustained 64 an epoch = two per payload; above that rate it fills faster. At a target at or above two per payload the
fee never rises above its minimum, because the fee grows only on demand above the target. Every number here is from
the preset table and the two functions cited under Where, plus the EIP-8205 and EIP-8483 parameter tables.

Confidence: high in the arithmetic and the silent drop (exact rules); the exposure depends on the unstated contract
parameter, so the finding is low severity until a contract text picks the target.

## Proposed fix

State the constraint where the preset is defined: the execution-layer fee target for the PQ validator preregistration
request type must stay below two requests per payload, or size the store from the target,
`PREREGISTRATIONS_LIMIT <= target_per_payload × SLOTS_PER_EPOCH × PREREGISTRATION_EXPIRY_EPOCHS`, so that the store
cannot be held full at the minimum fee. One sentence in the preset table's note, or one line in
`spec-rationale-beacon-chain.md`, covers it; the builder store inherits the same sentence with its own numbers.

## Resolution

Open.
