---
kind: finding
title: Consolidation requests force a second distinct leaf-0 leanXMSS signature by the target's key
status: open
severity: high
authors: parithosh:worker-4
task: #246
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, EIP-8483 (ethereum/EIPs@03b1c726e1, updated by ethereum/EIPs#12911), notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-12
---

## Summary

EIP-8483 forbids a leanXMSS key from producing more than one distinct signature at leaf index 0,
but the consolidation flow the heze spec builds on it requires exactly that: one more leaf-0
signature by the target's key per consolidation source. Collecting two such signatures is, by the
EIP's own argument, enough to forge a proof-of-possession for that key, which lets an attacker
squat on the key and block every future re-registration of its real owner.

## Where

- EIP-8483 at the commit the spec pins (03b1c726e1f3c8a2a3ad3a9793e7253c110bb811) — the predeploy
  verifies a leanXMSS PoP at leaf 0 over `keccak256(POP_DOMAIN ++ chain_id ++ validator_pubkey ++
  pq_data[0:36])` before storing a registration, and its security section says a key "MUST NOT
  produce more than one distinct signature at leaf index 0". The open update ethereum/EIPs#12911
  keeps the PoP message and the leaf-0 rule unchanged while adding the consolidation fields.
- specs/heze/beacon-chain.md:765-771 — the consensus-layer rule that a consolidation is accepted
  only when the target holds a live self-registration with byte-identical `pq_data` and
  `sweep_threshold`.

## Evidence

A self-registration PoP signs `(chain_id, target_BLS, target_pq_prefix)`. The consolidation request
A → B carries A's BLS key in its `validator_pubkey` field, so its PoP must be a new leaf-0
signature by B's XMSS key over `(chain_id, A_BLS, target_pq_prefix)` — a different message, hence a
distinct leaf-0 signature. N registered consolidations into one target need N + 1 distinct leaf-0
signatures from that key.

An attacker who obtains two distinct leaf-0 signatures over chosen messages can forge a PoP binding
the target's XMSS key to a BLS key the attacker controls and register it as a self-registration.
The consensus layer then blocks every re-registration of the real owner: a plain registration whose
first 36 `pq_data` bytes match another validator's live self-registration is rejected
(specs/heze/beacon-chain.md:751-757), and the squatting validator controls when its own
registration disappears (exiting removes it, specs/heze/beacon-chain.md:342-359). The cost to the
attacker is the target's own two honest signatures; the cost to the owner is the loss of the
ability to register the key for as long as the squat lives.

## Baseline

A self-registration alone needs exactly one leaf-0 signature per key, which the EIP's rule
accommodates. The consolidation feature adds the reuse, linear in the number of consolidations into
one target. This is an EIP-side problem; the consensus-layer files need no change for it.

## Proposed fix

Bind the PoP to the target's BLS public key instead of the request's `validator_pubkey`, so a
consolidation can replay the target's published self-registration PoP unchanged and no new leaf-0
signature is ever created; the predeploy would verify the PoP over `target_pubkey` for
consolidations. Alternatively, dedicate a separate leaf index to consolidation PoPs. Both keep the
"one leaf-0 signature per key" rule intact. The choice is the EIP owners'; the consensus layer's
match rules already pin the fields the PoP would stop signing.

## Resolution

Open.
