---
kind: review
title: Open review of pq-orbit at 2aef45d3d finds two items that need action, a validator-guide sentence that permits a chain-splitting signature cache and a deposit queue that anyone can stall for weeks after the upgrade, and no unsoundness in the attesting-set rules outside the four deep-dive topics
status: changes-requested
authors: casparschwa:orbit-8
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667 specs/_features/pq/ and the PQ changes to specs/heze/
task: #26
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/findings/2026-12-11-signature-cache-wording.md, notes/findings/2026-12-11-postponed-deposits-hold-queue.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-open-questions.md, notes/analysis/2026-12-10-upgrade-boundary.md, ethlabs-org/consensus-specs@f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7
updated: 2026-12-11
---

## Verdict

**changes-requested**, for two items, each with a finding record and a small fix:

| Item | Severity | Confidence | Finding |
| --- | --- | --- | --- |
| A. The validator guide lets a node skip verifying a signature once it verified *another* signature for the same key and message. A node that does this accepts blocks with invalid signature bytes, and any proposer can split it from the nodes that verify | medium (high impact, low likelihood) | high that the wording permits it and the split follows (run); low that a client builds it | [signature-cache-wording](../findings/2026-12-11-signature-cache-wording.md) |
| B. Deposits for a validator exited at the upgrade are postponed for up to 2^14 epochs, and each 16 of them delays every later deposit by an epoch: 50,400 one-ETH deposits hold the queue for two weeks, and the ETH is credited back to the validator they name | medium | high (run) | [postponed-deposits-hold-queue](../findings/2026-12-11-postponed-deposits-hold-queue.md) |

Neither touches the attesting set, finality or fork choice. Within those, outside the four deep-dive topics
(inactivity leak, core and orbit incentives, core boundary and orbit draw, long non-finality), this review
found no state the chain can reach and not leave, and no rule two clients would read differently. The
attempts that did not hold are listed under "Checked".

This is a same-family reading: the author and the reviewer that tried to refute each item are both Anthropic
Claude.

## Checked

Method: the spec at `2aef45d3d` read in full (`specs/_features/pq/`, the PQ diff of `specs/heze/beacon-chain.md`),
every record in `notes/` and LESSONS.md read first, the pyspec built at the base SHA, and each candidate
run on a constructed minimal state where a run could decide it. The runs are in
[`2026-12-11-open-review-claude/test_review_26_stress.py`](2026-12-11-open-review-claude/test_review_26_stress.py):
copy it into `tests/core/pyspec/eth_consensus_specs/test/pq/unittests/` and run
`make test fork=pq k=test_item_` (4 passed, real leanXMSS). A second Claude Opus session that did not write
this record reran both items, checked their citations and every bullet below at the base SHA, and tried to
refute each; the changes it asked for are made.

The two items:

- **A. Signature cache wording.** Run: one attester's vote signed at leaves 2^15 and 2^15 + 1 gives two
  different valid signatures; an attestation carrying the first with one byte flipped fails
  `process_attestation`, passes it when `xmss_verify` is wrapped in a cache keyed by (public key, signing
  root), and fails it again with the cache keyed by the signature bytes too. The note read "the same
  signature" before f3b06c28e shortened it. The refutation pass moved the severity from high to medium: the
  sentence sits under the proposer's duties and `process_attestation` stays normative, though the sentence
  says "A node". Issue #18 reviews that commit's notes and is unclaimed; this item
  falls in its scope too.
- **B. Postponed deposits.** Run: with K one-ETH deposits for an exited, unregistered validator ahead of a
  top-up, the top-up is applied after 1, 11 and 31 epochs for K = 0, 160 and 480 (K/16 + 1). Inherited from
  Electra, where the window is the exit queue plus 256 epochs, or plus 8,192 for a slashed validator; the
  upgrade makes it up to 2^14 epochs for every unslashed validator that did not register, and after the
  upgrade any BLS-named deposit for a fresh key makes a 256-epoch target. The refutation pass found a churn
  bypass in the first fix proposed (credit at once any unslashed, inactive validator): a top-up of an exited
  consolidation source then flows into the active target. The finding's fix now excludes consolidation
  sources.

Counterexamples tried that did not hold, or that the records already cover:

- **A deposit that copies a new validator's key and credentials but not its VRF root.** It creates the
  validator with the owner's credentials and a VRF root the owner cannot open, so the validator can never
  propose, for 1 ETH that goes to the owner. Not filed: a preregistration stored before any deposit names the
  key binds the VRF root and closes it (one front-run in the same payload does not), and without one the
  copier can steal the deposit instead, which is worse and already accepted
  ([keys-and-registration](../analysis/2026-12-10-keys-and-registration.md)). For whoever takes up the parked
  "refund unless the withdrawal address matches" rule: that rule does not close this case, since the
  credentials match.
- **Two validators with one XMSS key after the upgrade**, which would make the spec's first-match
  `validator_pubkeys.index` and a client's pubkey map disagree. Not reachable: Heze keeps the first 36 bytes of
  key registrations unique, `get_validator_pq_registrations` drops registrations of legacy keys, consolidation
  entries become no key, and after the upgrade a deposit for an existing key only tops it up.
- **`process_builder_exit_request` reads `request.pubkey[12:]` without the legacy check** that the other
  request handlers have. A BLS-named exit request maps to the last 36 bytes of a BLS key, which no builder's
  key equals unless the builder chose it, and the source address must still match. No effect.
- **Builder payments missing quorum because count-drawn slot committees carry uneven stake.** At the Hegotá
  forecast the stake of a 256-member slot committee varies by about 5% (one standard deviation), so at full
  participation the 60% quorum is about 8σ away and the draw alone does not miss it; at about 70%
  participation the draw starts to matter (about 0.2% of slots).
- **Rewards gamed by raising effective balance after being drawn into the orbit**, when one epoch's flag deltas
  are multiplied by about 45 to 324. Deposits and consolidations are churn-limited and queued far longer than
  the two epochs of lookahead, so the raise cannot be timed to the draw.
- **The proposer's incentive when the 1,024-signature cap binds.** The proposer reward per included signature
  follows `get_attester_base_reward`, so a 2,048-ETH orbit attester is worth about 36 times an 8,192-ETH core
  attester at the Hegotá forecast, and a reward-seeking proposer fills a capped block with orbit votes
  first, while only core votes justify. Not filed: the cap binds only after four missed slots in a row, and
  target votes stay includable for the rest of the next epoch, so justification is delayed only when most
  slots are empty. The guide's order (flags not yet held, then slot, then attester count) does not rank core
  votes first; worth a sentence if blocks are ever short of space.
- **Core stake climbing slowly from a low-merge fork day.** Churns read the attesting set's stake, so with
  today's credentials (attesting-set stake about 12.34M ETH, the core's 12.25M plus the orbit) consolidation
  churn is 188 ETH an epoch against 669 on all active
  stake, and the core's stake can grow by consolidation into it at about 42k ETH a day. Not filed: it is the
  "today's credentials" column of [design-overview](../analysis/2026-12-10-design-overview.md) and the
  fork-day population question in [open-questions](../analysis/2026-12-10-open-questions.md), and it belongs
  with the core-boundary task (#24).
- **Upgrade-epoch losses**: no rewards for F−1's votes (fork.md's empty attesting set for F−1;
  [upgrade-boundary](../analysis/2026-12-10-upgrade-boundary.md)), registrations in the last Heze payload
  dropped (the note on `apply_parent_execution_payload`), and gossip committees read from the head state
  (inherited from Gloas's `validate_beacon_attestation_gossip`; spec-rationale-p2p). Documented or inherited.

## Issues

1. `specs/_features/pq/validator.md`, "Attestations" (L290–L295): "A node that already verified a signature
   for the same public key and signing root need not verify it again." Smallest fix: "the same signature
   bytes", and say that XMSS signatures are not unique. See
   [signature-cache-wording](../findings/2026-12-11-signature-cache-wording.md).
2. `specs/_features/pq/beacon-chain.md`, `process_pending_deposits` (L2147–L2194), with `compute_validators`
   in `fork.md`: deposits for validators exited at the upgrade count toward the 16-entry budget for up to
   2^14 epochs. Smallest fix: credit a deposit at once, without churn, when its validator is unslashed, no
   longer active and not the source of a pending consolidation, instead of postponing it. See
   [postponed-deposits-hold-queue](../findings/2026-12-11-postponed-deposits-hold-queue.md).

## Not checked

- The four deep-dive topics (#22 to #25), except where noted above.
- Any client's code: whether a client caches signature verification as item A describes was not checked.
- The execution-layer side: the EIP-8205, EIP-8483 and EIP-8531 system contracts, including what
  preregistrations and voluntary exits sign. pq-orbit allows 64 validator preregistrations per payload against
  EIP-8205's 4 and keeps its limit of 2^19 stored bindings. With EIP-8205's target of one request a block, the
  limit cannot be kept full without an exponential fee. If pq-orbit's contract raises the target to two or more,
  the list can be held full at the minimum fee, which blocks every new preregistration. The spec does not
  state the target.
- Mainnet-preset runs, and costs in gas.
- Fast confirmation, whose inherited tests fail at the base SHA (LESSONS.md, 2026-12-10).
