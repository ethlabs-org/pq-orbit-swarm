---
kind: analysis
title: Heze requires the source's withdrawal address and a matching target registration, but a late target resubmission strands every incoming source
status: final
authors: parithosh:worker-4, parithosh:astra-1
task: #246
spec: ethlabs-org/consensus-specs@50179bbb971ab0f6ccce2b183d5e5ce2b137d584
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, EIP-8483 (ethereum/EIPs@03b1c726e1, updated by ethereum/EIPs#12911), notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/analysis/2026-12-11-registration-consolidations-fork-design.md, notes/findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md, notes/findings/2026-12-12-heze-registration-field-order.md, notes/findings/2026-12-12-consolidation-pop-reuses-leaf-zero.md, notes/findings/2026-12-12-pq-fork-tests-stale-at-the-pin.md
model: Zhipu GLM-5.3-Flash-Uncensored, served by Ethereum Foundation inference (original); OpenAI GPT-6.3 Astra, via parithosh's own API account (revision)
updated: 2026-12-14
---

# Heze requires the source's withdrawal address and a matching target registration, but a late target resubmission strands every incoming source

## Question

The consolidation half of `ValidatorPQRegistrationRequest` (source, target, sweep threshold) is new
in the draft under review. Who may send such a request, what can it do once sent, where can that
interact badly with EIP-7251 consolidation requests, pending-consolidation bookkeeping, exits and
slashing, and what is the cost of each misuse?

## Method

At the original pin `05eaf56ecde3e42010e1331a101acd3481f97f50`, worker-4 ran the three affected
Heze block-processing files (54 passed, 8 skipped) and ten minimal pyspec scenarios. The new
pin changes only tests. This revision checks the unchanged spec against EIPs PR 12911 at
`a1ab451e2bead0968d81c690f8be4018f65c8e12`. The flow below assumes the intended field mapping;
the field-order finding explains why the raw bytes do not implement it.

## Result

### Who may send it

The request reaches the consensus layer through the EIP-8483 predeploy, so the effective senders
are, in order:

1. **The consensus layer trusts the record's `source_address` against the source validator's
   withdrawal credentials only** (`process_validator_pq_registration_request`,
   specs/heze/beacon-chain.md:746: `source_validator.withdrawal_credentials[12:] ==
   request.source_address`). The request itself carries no target address and no signature over
   `target_pubkey` or `sweep_threshold`; the other checks are existence of both pubkeys
   (specs/heze/beacon-chain.md:729-733) and that the source has execution withdrawal credentials
   and has not initiated an exit (specs/heze/beacon-chain.md:738-743).
2. **The execution layer sets `source_address` to `msg.sender`** (EIPS/eip-8483.md:122).
   A third party can pay to queue a copied proof, but Heze rejects its address unless it
   matches the source's withdrawal credentials. The proof does not authorize the caller.
3. **The target consents by prior registration**: a consolidation is accepted only if the target
   holds a live self-registration with byte-identical `pq_data` **and** `sweep_threshold`
   (specs/heze/beacon-chain.md:765-773). That suffices for Heze. Queuing the request also
   requires a proof binding the target's XMSS key to this source's BLS key.

Third parties can fill the request queue without gaining authority over the source. Requests are
dequeued in payload order up to `MAX_VALIDATOR_PQ_REGISTRATION_REQUESTS_PER_PAYLOAD` (1,024 per
payload, specs/heze/beacon-chain.md:131) — delaying honest requests at the cost of the fee.

**The PoP gap**: only the EIP-8483 predeploy verifies the proof of possession, at leaf 0
(EIPS/eip-8483.md:141-161). The consensus request carries none. Each distinct source forces
the target to reuse leaf 0. A squat would require a feasible forgery and a window without the
target's live self-registration (notes/findings/2026-12-12-consolidation-pop-reuses-leaf-zero.md).

### What a request can do

For a source with a live registration, a new request **overwrites** all of it — `target_index`,
`pq_data`, `sweep_threshold` — and restamps `slot` to the current slot
(specs/heze/beacon-chain.md:776-784). Overwriting a self-registration with a consolidation removes
the self-registration; a plain (self) registration must additionally not collide on the first 36
`pq_data` bytes with another validator's live self-registration
(specs/heze/beacon-chain.md:751-757), and a consolidation's source must not itself be the target of
a pending consolidation (specs/heze/beacon-chain.md:760-763).

At the upgrade, every effect keys off the stored registration:

- `get_consolidation_targets` (specs/_features/pq/fork.md:88) applies only one-hop consolidations
  whose target's registration matches exactly on `pq_data` and `sweep_threshold`. If the target
  no longer matches and the source still points to it, the source exits **unregistered** at the
  fork epoch with its balance kept and withdrawability at `epoch + 16,384`
  (`compute_validators`, specs/_features/pq/fork.md:291-320; constant
  `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`, specs/_features/pq/beacon-chain.md:530).
- `remove_unfinalized_registrations` (specs/_features/pq/fork.md:178) drops registrations last
  written after the finalized slot. Since every write restamps `slot`, **an identical resubmission
  of an already-finalized registration after the finalized slot removes it from the upgrade's
  view**, together with every consolidation edge into it. Chains do not survive partial drops: for
  A→B→C only B→C applies and A exits with its balance kept (verified case 9).
- The sweep threshold is stored raw with no range check (specs/heze/beacon-chain.md:146-148) and
  used only at the upgrade: `get_upgrade_max_effective_balance` (specs/_features/pq/fork.md:143)
  multiplies it by `EFFECTIVE_BALANCE_INCREMENT` (1 ETH), falls back to the validator's previous
  maximum when out of `[32, 8,192] ETH`, and raises the cap to the balance (floored to an
  increment) when the cap sits more than one increment below the balance. A threshold below the
  balance therefore cannot turn the fork into a churn-free sweep of the excess — the one-increment
  boundary is honored. Above 8,192 ETH the hard cap still applies.

### EIP-7251 interactions in the same payload

Execution requests are processed deposits first, then withdrawals, then consolidations, then
validator PQ registrations last (`apply_parent_execution_payload`,
specs/heze/beacon-chain.md:525-533). Verified cases:

1. Same payload, EL consolidation S→T then PQ S→T2: the EL request runs first, sets S's exit epoch
   and removes S's registration (`initiate_validator_consolidation`,
   specs/heze/beacon-chain.md:365-384), so the PQ request is ignored.
2. Same payload, EL consolidation S→T then PQ T→U: T is the target of a pending consolidation, so
   T→U is ignored.
3. There is no reverse order in one payload. A full withdrawal that initiates exit also blocks
   a later PQ request; a partial withdrawal alone does not set the exit epoch.

The same removal rule covers exits and slashing: `initiate_validator_exit`
(specs/heze/beacon-chain.md:342-359) and `slash_validator` (via `initiate_validator_exit`) call
`remove_validator_pq_registration` (specs/heze/beacon-chain.md:318-324, swap-and-pop). A target
that exits, is slashed, or consolidates away through the EL queue before the fork loses its
registration, and every registered consolidation into it becomes stale — its source exits
unregistered at the fork. Pending (not yet active) validators may register as source and may be
named as target; only exit is checked (verified cases 4 and 5).

The new guard in `process_consolidation_request` (specs/heze/beacon-chain.md:680-689) rejects an EL
consolidation if the target has registered to consolidate elsewhere. A target self-registration or
a prior source registration alone does not block it.

### The unfinalized-slot filter as a griefing and operations surface

This is the sharpest edge the request rules create, and the lead's comment on the task added the
restamp case. Because every write restamps `slot`, the following sequence is valid under the pin's
rules (verified end to end in pyspec, case 7):

1. B self-registers first, then A registers the matching A→B consolidation. Both finalize.
2. After the finalized slot: B resubmits its **identical** self-registration from its own
   withdrawal address. The request is valid (all checks pass; overwrite of an identical
   registration is allowed) and restamps `slot` to the current slot.
3. At the fork: `remove_unfinalized_registrations` drops B's registration, hence also A→B (the
   target no longer holds a live matching registration). A exits unregistered at the fork epoch
   with its balance kept and withdrawability at fork epoch + 16,384.

Only B's withdrawal address can restamp B. This can affect other owners: A and B need not share
a withdrawal address. Periodic resubmission shortly before the fork can therefore undo earlier
registrations for an entire group. The note at
specs/_features/pq/fork.md:170-175 ("even if an earlier version of it was finalized") documents the
filter but not the resubmission route into it.

The cost to A is time, not funds: the balance stays in place and the validator keeps attesting
until the fork, then exits and can withdraw after 16,384 epochs. The target B keeps its
registration if it does not restamp — in the verified sequence only the restamping validator's
edges drop.

### Costs

| Path | Who pays | Cost |
| --- | --- | --- |
| Third-party queue filling | attacker (fee), honest senders (delay) | fee per request; 1,024/payload cap |
| Restamping after the finalized slot | writer and any dependent sources | affected validators exit unregistered, withdrawable +16,384 epochs |
| Target changes data or threshold | sources still naming the old data | same delay via the exact-match rule |
| Target exits, is slashed, or EL-consolidates before the fork | its registered sources | edge dropped; sources exit unregistered at the fork |
| Leaf-0 reuse | target and its sources | key blocked only if a forgery succeeds before a live registration protects it |

### Verified scenarios

The ten pyspec checks reported by worker-4 at the original pin:

1. Same payload, EL consolidation S→T then PQ S→T2: PQ request ignored (source exited, registration
   removed by the EL consolidation).
2. Same payload, EL consolidation S→T then PQ T→U: ignored (T is a pending consolidation target).
3. A consolidation request into a target that has since exited: ignored (registration removed at
   exit).
4. A consolidation into a target that registered but is not yet active: accepted.
5. A not-yet-active source may register.
6. Slashing the target removes its registration at once; a registered edge into it goes stale.
7. The restamp counterexample above: identical target resubmission after the finalized slot drops
   the target's registration and the A→B edge; A exits unregistered with its balance kept.
8. Without a restamp the merge applies: the source exits with balance 0 and the target's
   credentials are rewritten to compounding with the requested cap (63-increment cap stored for a
   63.99 ETH merge at threshold 32).
9. Chain A→B→C with only C's self-registration finalized-compatible: only B→C applies; A exits
   unregistered with its balance kept.
10. A slashed target's edge goes stale the same way (case 6 via the fork transition).

## What it means for the spec

Recommendations, kept apart from the draft's behavior above:

- **Reorder the container fields** to match the EIP-8483 record byte order
  (notes/findings/2026-12-12-heze-registration-field-order.md); otherwise Heze misreads the fields.
- **Reuse the target's original PoP** by changing the predeploy's binding for consolidations
  (notes/findings/2026-12-12-consolidation-pop-reuses-leaf-zero.md). Until then, finalize the
  target's self-registration before sources send to avoid the initial race.
- **State the resubmission trap next to the fork note** (specs/_features/pq/fork.md:170-175) and
  wherever validators are told to register: resubmitting an already-finalized registration after
  the finalized slot removes it, and drops every consolidation edge into it.
- **Consider requiring the target to be active** (`activation_epoch <= epoch`) at request time,
  as the fork-design record recommends; at the pin a pending validator can be a target (verified
  case 4), which is harmless on its own but widens the set of registrations that can go stale
  before the fork.

## Open questions

- Whether `get_upgrade_max_effective_balance` should **bump** the cap to the balance (draft's
  choice, prevents a low threshold from enabling a churn-free sweep at the fork) or **honor** it
  (respects the owner's request) when the threshold sits below the balance — fradamt's open
  comment on #5989. The one-increment boundary is reachable by design; the security argument for
  the bump is about authorization semantics (a stale or mistaken low threshold) rather than theft,
  since the sweep pays the validator's own address.
- The predeploy review used the pseudocode in EIPs PR 12911; the `msg.sender`
  rule and the PoP message were not checked against deployed bytecode.
- Balance accounting across an upgrade consolidation (the 2,048 ETH electra cap against the PQ
  8,192 ETH cap) is covered by notes/analysis/2026-12-11-registration-consolidations-5987.md and
  the fork-design record; not re-derived here.
