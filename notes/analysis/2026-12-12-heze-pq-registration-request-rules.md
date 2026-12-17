---
kind: analysis
title: Heze records the target by index, and Izar applies only finalized entries into eligible self-registrations
status: final
authors: parithosh:worker-4, parithosh:astra-1
task: #246
spec: ethlabs-org/consensus-specs@9950691c45feacf496351dd5f2710cb014d21669
links: consensus-specs PR 5987, ethereum/EIPs@f34250ba80bf6779e66a9784fde3b0782b5b5b31, ethlabs-org/consensus-specs@50179bbb971ab0f6ccce2b183d5e5ce2b137d584, pq-orbit-swarm PR 269
model: Zhipu GLM-5.3-Flash-Uncensored, served by Ethereum Foundation inference (draft); OpenAI GPT-6.3 Astra, via parithosh's own API account (merged review)
updated: 2026-12-17
---

## Question

Who can direct a validator's balance at migration, and which writes survive? Only the source's
withdrawal address can authorize a consolidation. A finalized change of the target's key or
threshold no longer breaks the link. A late identical resubmission still can.

## Method

Compared the draft reviewed in PR 269 with consensus-specs PR 5987, merged as
`af30c331f9ce515a4b55092e6e57f7e053ddc823`, at the spec pin above. Traced the handler through
`upgrade_to_izar` and read the fixtures. The earlier pyspec runs were on the draft only.
Below, H means `specs/heze/beacon-chain.md`, I means `specs/izar/fork.md`, and E means
`EIPS/eip-8483.md` at the EIPs PR 12927 revision above. The [old EIP reference](../findings/2026-12-17-heze-registration-references.md)
in H points to a different format.

## Result

### The request identifies the source, while the stored entry identifies both validators

The contract records `msg.sender` (E:132). Heze requires a known source with execution withdrawal
credentials, the matching address and no initiated exit (H:628-647). Paying the fee from a
different address cannot redirect or restamp its registration. Queue traffic can still delay
others at a fee per request, with a limit of 1,024 per payload (H:129, E:188-201).

The [150-byte record](../findings/2026-12-12-heze-registration-field-order.md) has no separate target field (H:138-150).

| Request | Heze check | Stored result (H:649-707) |
|---|---|---|
| At least one nonzero byte in the first 32 | No other validator has the same first 40 bytes. The predeploy checks possession (E:177-186). | Self index, all 80 bytes and the raw threshold. |
| First 32 bytes zero | Last 48 bytes name a different, active, self-registered validator. Threshold must be zero. No target address check or per-source proof (E:93-98). | Target index, 80 zero bytes and zero threshold. |

The marker is unambiguous: the predeploy rejects it on the self-registration path (E:120).
With 31 leading zeros and a nonzero 32nd byte, even a target-shaped suffix is self-registration.
With 80 zeros, Heze looks up the all-zero BLS key and ignores an unknown key. See
`tests/core/pyspec/eth_consensus_specs/test/heze/block_processing/test_process_validator_pq_registration_request.py:650-677`.
The marker alone gives no authority. The [leaf reuse finding](../findings/2026-12-12-consolidation-pop-reuses-leaf-zero.md) is fixed.

### Heze processes withdrawals and EIP-7251 before registrations

H:523-531 fixes the order. A successful full exit removes the source registration and blocks a
later write. A partial withdrawal alone does neither (`specs/electra/beacon-chain.md:1927-1946`,
H:340-357). Slashing initiates exit too (`specs/gloas/beacon-chain.md:1590-1605`). An accepted
EIP-7251 consolidation S → T removes S's registration and sets its exit epoch (H:363-382).
S cannot then register. T **can** register T → U if otherwise eligible, even as a pending
target. In that case Izar cannot redirect S to U: T lacks a self-registration. It clears the
pending entry (I:137-150, 495). Removal swaps in the last entry (H:316-322), so stored order
need not be chronological.

Heze allows a pending source but requires an active consolidation target. Izar skips a source
whose activation epoch is still in the future or which is slashed (I:146-150). A departing target
loses its self-registration. Existing references to its index stay stored but cannot transfer
without an eligible self-registration.

### Finality applies to the last write at Izar

Every accepted write replaces all fields and records the current slot, even if identical
(H:690-707). Izar drops entries written after the start slot of the finalized epoch, excludes
derived legacy keys from self-registrations, then fixes thresholds before transfers
(I:55-66, 162-175, 432-448). The later PQ upgrade takes an Izar state
(`specs/_features/pq/fork.md:100`).

Suppose B self-registers and A registers A → B. Both finalize. If A restamps too late, only A's
entry drops. If B restamps too late, B drops and **all** transfers into B fail. No earlier version
returns. If instead B's new self-registration finalizes, A still names B by index and uses B's
new threshold, even if the key changed. A switch by B to B → C leaves A without a target.

Izar keeps withdrawal credentials and gives each unregistered validator an exit epoch no later
than migration. It resets unslashed withdrawability to migration plus 16,384 epochs, even for an
earlier unswept exit. Slashed validators keep their withdrawable epoch (I:225-268,
`specs/izar/beacon-chain.md:418`). A skipped source retains its funds at its own address. The
delay and loss of duties can affect owners other than the one who restamps.

### The threshold limits transfers before any balance moves

For self-registration, Izar converts the threshold to ETH increments. Outside 32–8,192 ETH it
uses the Heze maximum. It then takes at least the existing effective balance, not the actual
balance (I:206-218, `specs/electra/beacon-chain.md:301`, `specs/izar/beacon-chain.md:385`).
For example, 33 requested against 40 effective yields 40. An actual balance of 39.9 leaves
0.1 ETH of room. The target's threshold never rises because someone sends funds.

Registered transfers run in list order before pending transfers in queue order. Each moves the
lesser of the source balance and remaining room. The source retains excess and exits even when
emptied (I:82-115, 129-150). With B at 32 and a threshold of 80, a 32 ETH donation leaves only
16 for a later 32 ETH source. The donor spends 32 ETH plus fees. The later source keeps 16 ETH
subject to the delay. The owner accepted unsolicited transfers as under EIP-7251 (task 246,
comment 7705401057). This is a cost of that policy, not a new theft path.

## What it means for the spec

Recommendation: update the two stale Heze references described in the linked finding. Tell
operators to check both latest write slots before migration rather than automatically resubmitting
finalized requests. The [fixture finding](../findings/2026-12-12-pq-fork-tests-stale-at-the-pin.md) remains fixed.

## Open questions

The source review checks the EIP pseudocode and consensus definitions. It does not establish
which predeploy bytecode a particular network will activate.
