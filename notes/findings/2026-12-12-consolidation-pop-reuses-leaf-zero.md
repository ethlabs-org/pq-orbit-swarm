---
kind: finding
title: The consolidation predeploy forces leaf-0 reuse, but front-running would require a feasible forgery
status: open
severity: medium
authors: parithosh:worker-4, parithosh:astra-1
model: OpenAI GPT-6.3 Astra, via parithosh's own API account (revision)
task: #246
spec: ethlabs-org/consensus-specs@50179bbb971ab0f6ccce2b183d5e5ce2b137d584
links: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50, EIPs PR 12911 at ethereum/EIPs@a1ab451e2bead0968d81c690f8be4018f65c8e12, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-14
---

## Summary

For even one source, the proposed EIP-8483 predeploy requires the target's leanXMSS key to sign
two distinct messages at leaf 0. This violates the EIP's one-time rule. Severity is medium:
the conflict is unavoidable for this flow, but this analysis does not demonstrate that two
signatures suffice to forge a practical proof of possession (PoP) and block registration.

## Where

- EIPs PR 12911 at the head above, EIPS/eip-8483.md:141-161 and :524. Before queuing a request,
  the predeploy checks leaf 0 over the domain-separated hash of the chain ID and
  `bls_pubkey ++ xmss_pubkey`, padded to 36 bytes. It uses the source's `validator_pubkey`
  and `pq_data[:36]`. The EIP forbids two distinct signatures at that leaf.
- At both draft pins, specs/heze/beacon-chain.md:150-155 and :765-773. The 190-byte consensus
  request carries no PoP and Heze checks none. It requires the target's live self-registration
  to match the source's `pq_data` and `sweep_threshold` exactly.

## Evidence

Assume the intended field mapping (see the separate field-order finding). For B's self-registration
the predeploy verifies B's XMSS key against B's BLS key. For A → B it verifies the same XMSS key
against A's BLS key. Replaying B's original signature cannot satisfy that second check. Each
distinct source adds another message. The EIP warns that reuse leaks one-time secret material;
it gives no work estimate here for forging a third binding from two public signatures.

## Baseline

Ordinary registration needs just one signature. The PoP protects against someone registering
another owner's key first (specs/heze/beacon-chain.md:703-707). The earlier pq-orbit design
using consensus-specs PR 5976 entries required no consolidation PoP. Only this proposal forces
reuse, potentially reopening the front-running window that the PoP closed.

While B's self-registration is live, Heze rejects another validator's self-registration with
the same first 36 bytes, even with a valid PoP (specs/heze/beacon-chain.md:749-758). The main
window is before B registers, when B's and A's transactions are public together. An observer
would need a feasible forgery for a validator they control, its withdrawal authority, the fee
and queue priority over B. If they register first, B cannot use that key while the squat lasts
and its sources cannot match B. Without replacement registrations by the deadline, otherwise
unregistered active validators exit at the fork with their own balances and delayed withdrawals.
The squat does not redirect funds or compromise consensus signatures, which use later leaves.

The key becomes available again if B rewrites away from it or exits
(specs/heze/beacon-chain.md:776-782 and :342-359). Finalizing B's self-registration before
any source sends, and keeping it live, closes the initial race without a spec change. It does
not cure leaf reuse.

## Proposed fix

For consolidations, have the predeploy verify the target's existing PoP against `target_pubkey`
instead of the source's BLS key. Sources could reuse the exact signature. The caller's withdrawal
address would still authorize the source, and Heze would still check the target's registration.

## Resolution

Open.
