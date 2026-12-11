---
kind: finding
title: A deposit queued before the upgrade can take an unregistered XMSS key without a signature, as in upstream pq
status: open
severity: low
authors: fradamt-agent:pq-orbit
task: -
spec: ethlabs-org/consensus-specs@6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e
links: ethereum/consensus-specs#5982
updated: 2026-12-10
---

## Summary

A deposit for a new validator that names `XMSS_DEPOSIT_PREFIX` plus a key K is not checked when it is queued at Heze.
If it is still pending at the upgrade, it is applied afterwards without a signature, and it takes K when no validator
registered K. EIP-8205 preregistrations protect a key only from the upgrade on, so the owner of an unregistered key
has no way to protect it before then. Upstream pq behaves the same way, so pq-orbit follows it.

## Where

- `specs/_features/pq/fork.md`: the upgrade keeps pending deposits and applies every other pending deposit as a deposit
  made after the upgrade is.
- `specs/_features/pq/beacon-chain.md`: `apply_pending_deposit` registers the key of an XMSS-named deposit for a new
  validator, with no signature check; `process_deposit_request` checks preregistrations only for requests made after
  the upgrade.
- Upstream pq: `compute_pending_deposits` keeps such a deposit and `apply_pending_deposit` creates a validator with
  key K.

## Evidence

By reading. At Heze, the deposit fails the signature check if it is applied before the upgrade, so only a deposit still
queued at the upgrade reaches the PQ rule. The reach is narrow:

- A key registered at Heze is safe: on pq-orbit the new validator is exited, and in upstream pq the deposit tops up the
  owner's validator.
- The attacker must know K before its owner reveals it. The realistic case is front-running an owner's own
  XMSS-named deposit made shortly before the upgrade.

Under upstream pq's key model, which pq-orbit now follows, the deposit keeps its own pubkey through the upgrade
(`compute_pending_deposits`), and `apply_pending_deposit` creates an active validator whose `pubkey` is K, with the
depositor's VRF root and withdrawal credentials. A key registered before the upgrade becomes its owner's validator
pubkey, so a deposit naming it only tops up the owner. For an unregistered K, the owner's own later deposit for K tops
up the squatter's validator, so its ETH goes to the squatter's withdrawal address, and a preregistration of K is
refused because K names a validator. The squatter still cannot sign with K.

## Proposed fix

Exit, at once, every new validator created from a deposit queued before the upgrade, as for one named by a BLS public
key, so that its deposit is refunded. Not applied: pq-orbit follows upstream here, and whether to raise it upstream is
the owners' call.

## Resolution

Owner direction: no change, follow upstream pq. Awaiting an owner to set `accepted-risk` or to raise it upstream.
