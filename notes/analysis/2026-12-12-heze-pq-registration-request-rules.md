---
kind: analysis
title: Consolidation requests are authorized by the source's withdrawal address and the target's exact-match live self-registration, and rewriting either side's registration before the upgrade strands the consolidation's source
status: final
authors: parithosh:worker-4
task: #246
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, EIP-8483 (ethereum/EIPs@03b1c726e1, updated by ethereum/EIPs#12911), notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/analysis/2026-12-11-registration-consolidations-fork-design.md, notes/findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md, notes/findings/2026-12-12-heze-registration-field-order.md, notes/findings/2026-12-12-consolidation-pop-reuses-leaf-zero.md, notes/findings/2026-12-12-pq-fork-tests-stale-at-the-pin.md
model: Zhipu GLM-5.3-Flash-Uncensored, served by Ethereum Foundation inference
updated: 2026-12-12
---

# Consolidation requests are authorized by the source's withdrawal address and the target's exact-match live self-registration, and rewriting either side's registration before the upgrade strands the consolidation's source

## Question

The consolidation half of `ValidatorPQRegistrationRequest` (source, target, sweep threshold) is new
in the draft under review. Who may send such a request, what can it do once sent, where can that
interact badly with EIP-7251 consolidation requests, pending-consolidation bookkeeping, exits and
slashing, and what is the cost of each misuse?

## Method

Read the heze consensus spec, the `pq` feature spec's fork transition, and the pinned EIP-8483
(03b1c726e1) with its update in ethereum/EIPs#12911, plus the discussion on #5987 and #5989. Ran
the heze block-processing suite for the three files the drafts change (54 passed, 8 skipped) and
ten scenario checks against the built pyspec (minimal preset) covering the sequences listed below.
File and line citations are to the pin.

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
2. **The execution layer sets `source_address` to `msg.sender`** (EIP-8483
   `recordRegistration`). Combined with (1), the only party who can name a source is the holder of
   that source's withdrawal key. EIP-8483 states explicitly that the signature does not authorize
   the caller and that third-party resubmissions store the third party's address and are ignored;
   the caller pays the fee and is not refunded. The consensus layer cannot check this itself —
   the authorization holds only if the predeploy enforces `msg.sender` as the recorded address.
3. **The target consents by prior registration**: a consolidation is accepted only if the target
   holds a live self-registration with byte-identical `pq_data` **and** `sweep_threshold`
   (specs/heze/beacon-chain.md:765-771). Target consent is therefore "published a matching
   self-registration", not "signed this request"; anyone holding the source's withdrawal key can
   pick any consenting target.

So no third party can consolidate a validator it does not hold the withdrawal key for, and no
third party can make the predeploy accept a record at all (the PoP check blocks unknown `pq_data`,
though see the leaf-0 finding). What a third party can do is fill the request queue — requests are
dequeued in payload order up to `MAX_VALIDATOR_PQ_REGISTRATION_REQUESTS_PER_PAYLOAD` (1,024 per
payload, specs/heze/beacon-chain.md:131) — delaying honest requests at the cost of the fee.

**The PoP gap**: the leaf-0 signature that authorizes `pq_data` is per-key, and the consolidation
flow forces a second, distinct leaf-0 signature by the target's key per source
(notes/findings/2026-12-12-consolidation-pop-reuses-leaf-zero.md). The CL-side rules are sound; the
EIP-side PoP rule they rely on is strained by the flow the CL rules create.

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
  whose target's registration matches exactly on `pq_data` and `sweep_threshold`. Any overwrite on
  either side makes the edge stale and drops it; the source is then exited **unregistered** at the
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
  boundary is honored, so an owner can sweep at most 1 ETH of excess without churn at the fork.

### EIP-7251 interactions in the same payload

Execution requests are processed deposits first, then withdrawals, then consolidations, then
validator PQ registrations last (`apply_parent_execution_payload`,
specs/heze/beacon-chain.md:525-533). Verified cases:

1. Same payload, EL consolidation S→T then PQ S→T2: the EL request runs first, sets S's exit epoch
   and removes S's registration (`initiate_validator_consolidation`,
   specs/heze/beacon-chain.md:365-383), so the PQ request is ignored.
2. Same payload, EL consolidation S→T then PQ T→U: T is the target of a pending consolidation, so
   T→U is ignored.
3. Same payload, PQ S→T then EL consolidation S→T: both apply; the EL consolidation removes the
   registration again, which is harmless (the validator exits by the EL route).

The same removal rule covers exits and slashing: `initiate_validator_exit`
(specs/heze/beacon-chain.md:342-359) and `slash_validator` (via `initiate_validator_exit`) call
`remove_validator_pq_registration` (specs/heze/beacon-chain.md:318-324, swap-and-pop). A target
that exits, is slashed, or consolidates away through the EL queue before the fork loses its
registration, and every registered consolidation into it becomes stale — its source exits
unregistered at the fork. Pending (not yet active) validators may register as source and may be
named as target; only exit is checked (verified cases 4 and 5).

The new guard in `process_consolidation_request` (specs/heze/beacon-chain.md:618-684) rejects an EL
consolidation whose source or target holds a live PQ registration, which closes the reverse
direction: an EL consolidation can no longer move a validator that the PQ flow has claimed.

### The unfinalized-slot filter as a griefing and operations surface

This is the sharpest edge the request rules create, and the lead's comment on the task added the
restamp case. Because every write restamps `slot`, the following sequence is valid under the pin's
rules (verified end to end in pyspec, case 7):

1. Before the finalized slot: A registers consolidation A→B; B registers a self-registration
   matching A's edge. Both finalized.
2. After the finalized slot: B resubmits its **identical** self-registration from its own
   withdrawal address. The request is valid (all checks pass; overwrite of an identical
   registration is allowed) and restamps `slot` to the current slot.
3. At the fork: `remove_unfinalized_registrations` drops B's registration, hence also A→B (the
   target no longer holds a live matching registration). A exits unregistered at the fork epoch
   with its balance kept and withdrawability at fork epoch + 16,384.

Only the source of the restamped registration (or whoever holds its withdrawal key) can do this,
so it is self-griefing, or griefing between the owner's own keys — but it is also an operational
footgun for any client, staking pool, or tooling that re-submits registrations periodically
"to be safe": a resubmission shortly before the fork has the opposite effect. The note at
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
| Restamping own registration before the fork | owner (self-griefing) | consolidation dropped; source exits unregistered, withdrawable +16,384 epochs |
| Overwriting either side's registration before the fork | owner | same as above, via the exact-match rule |
| Target exits, is slashed, or EL-consolidates before the fork | its registered sources | edge dropped; sources exit unregistered at the fork |
| Two leaf-0 signatures per key (consolidation PoPs) | target key holder | PoP forgery risk per the EIP's own rule; owner lockout if forged |

### Verified scenarios

The ten pyspec checks behind the case numbers above, all on the built spec at the pin:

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
  (notes/findings/2026-12-12-heze-registration-field-order.md); without it no predeploy output
  deserializes.
- **Move the consolidation PoP off leaf 0** (notes/findings/2026-12-12-consolidation-pop-reuses-leaf-zero.md),
  EIP-side; the CL rules then need no change.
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
- The predeploy bytecode in ethereum/EIPs#12911 was reviewed as pseudocode; the `msg.sender`
  rule and the PoP message were not checked against deployed bytecode.
- Balance accounting across an upgrade consolidation (the 2,048 ETH electra cap against the PQ
  8,192 ETH cap) is covered by notes/analysis/2026-12-11-registration-consolidations-5987.md and
  the fork-design record; not re-derived here.
