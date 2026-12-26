---
kind: analysis
title: Izar checks the latest Heze registrations and processes pending consolidations first
status: final
authors: parithosh:worker-4, parithosh:astra-1
task: #246
spec: ethlabs-org/consensus-specs@0df637d5fd58a87d6a21e6c99f728fdc09dc8667
links: consensus-specs PR 5987, ethereum/EIPs@ab15ef231550cb202792fa99e16e821ba10fbc7b, pq-orbit-swarm PR 269, pq-orbit-swarm PR 267
model: Zhipu GLM-5.3-Flash-Uncensored (draft); OpenAI GPT-6.3 Astra (recheck)
updated: 2026-12-26
---

## Question

Who can direct a validator's balance at migration, and which writes survive? Only the source's
withdrawal address can authorize its registration. The target can prevent the transfer by
overwriting its own registration, even with identical bytes, too late for finality.

## Method

Traced the single Heze → Izar upgrade at `izar-pin-0df637d5f`. H means `specs/heze/beacon-chain.md`,
I means `specs/izar/fork.md`, and E means `EIPS/eip-8483.md` at the EIPs revision above.
Ran the [targeted minimal tests](../findings/2026-12-12-pq-fork-tests-stale-at-the-pin.md)
and five controlled migrations using the generated pyspec. Read the EIP contract rules only.

## Result

### Heze authorizes the source and records the target by index

The contract records `msg.sender` (E:133). Heze requires a known source with execution withdrawal
credentials, the matching address and no initiated exit (H:538–553). Another address cannot
restamp the row by paying the fee. Each request costs a fixed fee and a payload can carry
at most 1,024 validator requests (E:103, H:122).

The [150-byte record](../findings/2026-12-12-heze-registration-field-order.md) has no separate
target field (H:131–143). The predeploy rejects the consolidation marker on a self-registration
and checks possession of the key (E:121). Heze interprets the first 32 of 80 data bytes as follows:

| Prefix | Checks and stored result |
|---|---|
| At least one nonzero byte | No other validator has registered the same first 40 bytes. Store the self index, all 80 bytes and the raw threshold (H:556–565). |
| All zero | The last 48 bytes name a different active, non-exiting, self-registered target. Require zero threshold and store the target index with zero data (H:568–596). No target-address match or per-source proof (E:99). |

Every accepted write stores the processing slot. Overwriting keeps the row's position (H:598–614).
The child processes its parent's withdrawals and consolidations before registrations (H:423–436).
An exit blocks new writes but **does not remove an existing registration** or release its key
(H:520–521). Izar keeps an eligible self-registration even on exit (I:78–80). It rejects an
exiting target and skips an exiting source's registered transfer, but the latter restriction
does not apply to a pending consolidation (I:169–172, I:235–246).

### The last write decides eligibility

`upgrade_to_izar` starts from Heze (I:557–559). Validators start with derived keys and their
execution address, or a zero address for BLS credentials (I:95–108). Only a self-registration
written by the start slot of the finalized epoch installs its XMSS key, VRF root and threshold
(I:117–127). The source's registered transfer has the same inclusive cutoff (I:238–246).

For A → B, a finalized replacement of B's key or threshold preserves the link because A names
B's index. If B registers B → C instead, Izar does not forward A's funds. If B's last write
misses the cutoff, no previous version returns. See the [five-source retry](../findings/2026-12-11-late-resubmission-drops-star.md).

### Pending transfers have first claim on capacity

Izar fixes the threshold before transfers. A request outside 32–8,192 ETH uses the Heze maximum;
the result cannot fall below the existing effective balance (I:66–69, `specs/electra/beacon-chain.md:301`,
`specs/izar/beacon-chain.md:432`). A 33 ETH request against 40 effective yields 40. An actual
balance of 39.9 leaves 0.1 ETH of room.

Izar considers pending entries in queue order, then registered transfers in registration order
(I:235–250). It skips slashed sources and those activating after the fork. The target must be
non-legacy and have no initiated exit (I:165–172). Each transfer moves the lesser of remaining
room and the source balance **excluding pending partial withdrawals** (I:188–193). Legacy
sources keep the reserved amount but lose the partial-withdrawal queue entry (I:340–343).
No pending consolidation survives (I:229–230, I:604).

With B at 32 ETH and a threshold of 80, a 32 ETH donation leaves only 16 for a later 32 ETH
source. The donor spends 32 ETH plus fees. The later source retains 16. The owner accepted
unsolicited transfers on these terms (task 246, comment 7705401057). This is a cost of that policy.

### Legacy exit timing depends on the pre-state

At fork epoch F an unslashed legacy validator with no initiated exit exits at F, even if emptied,
and becomes withdrawable at F + 16,384 on mainnet (`configs/mainnet.yaml:117`). Izar leaves
slashed validators and those withdrawable strictly before F alone. For other existing exits
it brings a later exit forward to F and keeps the later of the existing withdrawal date and
F + 16,384 (I:271–289). Full withdrawal also needs a nonzero execution address and positive
balance (`specs/izar/beacon-chain.md:1526–1528`).

## What it means for the spec

Update the [two Heze references](../findings/2026-12-17-heze-registration-references.md).
Operators should check both latest write slots before retrying finalized requests. The
[per-source proof issue](../findings/2026-12-12-consolidation-pop-reuses-leaf-zero.md) remains fixed.

## Open questions

The tests cover consensus processing, not deployed predeploy bytecode, transaction inclusion
or the likelihood of reaching the cutoff on a live network.
