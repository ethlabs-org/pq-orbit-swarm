---
kind: review
title: Grandine holds one global Altair weight table and carries no total across the upgrade, but its inline eligibility at the end of the upgrade epoch rewards or penalizes Heze's set; the flag reset turns that error into penalties on the whole set, and skipping the end of the upgrade epoch removes it
status: accept
authors: casparschwa:orbit-31
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@895561cf369882efc5597d4683b96e71878a2b69 specs/_features/pq/ reward weights and the trial layers pq-fast/gloas-min-ring-v3-combined-trial@d0cc183d3846ecb6f837dec39c45974d62328039 and pq-fast/gloas-min-ring-v3-skip-end-of-f-trial@8ae51d434bd85301589a41d663e336f013628eeb, read from grandinetech/grandine@eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd (develop)
task: #221
spec: ethlabs-org/consensus-specs@60cdd0746c5dbd74445d844ad7cb7a36bfa29e7e
links: #215, #221, #229, ethlabs-org/consensus-specs@895561cf369882efc5597d4683b96e71878a2b69, grandinetech/grandine@eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-combined-trial@d0cc183d3846ecb6f837dec39c45974d62328039, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-skip-end-of-f-trial@8ae51d434bd85301589a41d663e336f013628eeb, ethlabs-org/consensus-specs@e140ec164bba29b12423763f2d800f93fe225d5b, ethlabs-org/consensus-specs@894bfb9014910644e98e04c989bf7df00324fbc3, ethlabs-org/consensus-specs@abc758c06e7b7675a366f160f42692a5a6a8773c, ethlabs-org/consensus-specs@60cdd0746c5dbd74445d844ad7cb7a36bfa29e7e, notes/findings/2026-12-11-fork-dependent-reward-weights.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/reviews/2026-12-11-grandine-client-review.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md
updated: 2026-12-11
---

## Verdict

**accept**: Grandine can express pq-orbit's fork-dependent weights, and the spec at the pin needs no change
for it. The risk is in the port. Four things matter for #215:

- **One global weight table.** Grandine defines the Altair weights once, as `pub const` in
  `types::altair::consts`, and ten production files import them by path, seven of them reachable from
  Gloas. No preset, config or fork
  value selects them. A per-fork table still needs no redesign: Grandine already passes the fork's
  inactivity quotient into the same shared reward code and picks it by `Phase` in the rewards API.
  The compile-time check that the weights sum to 64 passes for both Heze's and PQ's tables, so it
  cannot catch a port that uses the wrong one.
- **No total or participation cache crosses the upgrade.** `advance_epoch` empties the cached total
  before every upgrade, and Grandine keeps no participation totals or progressive balances. This
  confirms the client-traps record's "Grandine reaches no reader" for carried totals.
- **The end of the upgrade epoch F still splits, through eligibility.** Grandine decides who is paid
  for F−1 with inline `is_active_validator` and `is_eligible_for_penalties` checks, so Heze's whole
  active set is eligible. In the spec only slashed validators are, since F−1's attesting set is empty.
  At the pin, an unported Grandine pays F−1's Heze voters, penalizes Heze's non-voters, updates their
  inactivity scores, and can justify F−1. **The combined layer's flag reset removes the justification,
  once Grandine's committee cache is ported, but not the rest**: with every flag zero, Grandine
  penalizes every Heze-active validator instead.
  **The skip-end-of-F layer removes all four**, as long as the port adds its three guards.
- **Which table applies at the end of F.** At the pin, and with the combined layer, slashed validators
  are penalized at the end of F with PQ's source weight, 15, although the votes are F−1's. Grandine
  picks code by the processing state's fork, so a port gets this right. A port that keyed weights by
  the epoch of the votes would use 14 and split on every slashed validator's balance. The skip layer
  applies no penalty there, so this case disappears with it.

I did not run Grandine. Every Grandine claim below is read at the pin. A claim about what a port or a
node would do is marked *reasoned* when it depends on runtime behaviour I did not exercise.

## Checked

**Pins.** Spec `pq-orbit` at
[`60cdd0746`](https://github.com/ethlabs-org/consensus-specs/tree/60cdd0746c5dbd74445d844ad7cb7a36bfa29e7e),
the head when this record was finished. The task's base is
[`895561cf3`](https://github.com/ethlabs-org/consensus-specs/tree/895561cf369882efc5597d4683b96e71878a2b69).
Between the two, the specs change only `p2p-interface.md` (gossip guards before the upgrade); the tests
change `sanity/test_blocks.py` and add two unit tests. No reward rule changes, so the spec links
below, made at `895561cf3`, give the same lines at `60cdd0746`. Both trial heads branch from
[`f66bfa8c9`](https://github.com/ethlabs-org/consensus-specs/commit/f66bfa8c918d4c07161b2ca9a254647a3e400092),
which differs from the base only in registration finality: `fork.md`, and `specs/heze/beacon-chain.md`,
where a registration's `epoch` becomes `slot`. Both keep PQ's weight table
([combined beacon-chain.md L409–414](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/specs/_features/pq/beacon-chain.md#L409-L414),
[skip L414–419](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L414-L419)).

Grandine `develop` at
[`eb27a3dbc`](https://github.com/grandinetech/grandine/tree/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd).
No public Grandine branch has Heze: `develop`, `pq-devnet-2` and
`feature/consensus-specs-v1.7.0-beta.6` contain no Heze code. The beta.6 branch is further along on
Gloas but changes none of the files cited here. `pq-devnet-2` (upstream's leanVM design) keeps
`TIMELY_SOURCE_WEIGHT = 14`. Below, **G** links Grandine at `eb27a3dbc`, **S** the spec at the pin,
**C** the combined head and **K** the skip head.

**The spec side I read.**

- PQ weights are 15/26/15, sync 0, proposer 8, over 64
  ([S beacon-chain.md L403–417](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L403-L417)).
  `PARTICIPATION_FLAG_WEIGHTS` is inherited, built from the fork's constants
  ([S altair L160](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L160)).
  Its readers at the pin are `get_flag_index_deltas`
  ([S L1903–1951](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1903-L1951))
  and the proposer's share in `process_attestation`
  ([S L2496–2528](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2496-L2528)).
  The sync aggregate and payload attestations are gone from blocks
  ([S L2120–2121](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2120-L2121),
  [L2406](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2406)).
  Gloas's `process_payload_attestation` pays nothing, so no payload-attestation reward is lost.
- The base reward reads all active stake through `get_total_active_stake`
  ([S L1407–1425](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1407-L1425),
  [L1549–1564](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1549-L1564)).
  The proposer's share counts each attester through `get_attester_base_reward`, which multiplies an
  orbit member's base reward
  ([S L1566–1584](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1566-L1584)).
- The end of F processes F−1. `initialize_attesting_sets` writes an empty set for F−1
  ([S fork.md L476–492](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/fork.md#L476-L492)).
  The upgrade carries both participation lists and the inactivity scores
  ([S fork.md L555–561](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/fork.md#L555-L561)).
  It exits each unregistered validator at F, which leaves it active in F−1 and holding a balance
  until F plus a delay
  ([S fork.md L318–330](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/fork.md#L318-L330)).
  Eligibility is F−1's attesting set plus slashed validators not yet withdrawable
  ([S L1373–1389](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1373-L1389)).
  Participation is read through `get_active_validator_indices`, which is the attesting set
  ([S L1357–1371](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1357-L1371),
  [S altair L397–417](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L397-L417)).
  So at the end of F the spec pays no one. It penalizes each eligible slashed validator for source and
  target at PQ's 15 and 26, plus its inactivity penalty, which reads no weight
  ([S bellatrix L292–310](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/bellatrix/beacon-chain.md#L292-L310)).
  It updates inactivity scores for those slashed validators only
  ([S altair L754–771](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L754-L771)),
  and counts no F−1 vote toward justification
  ([S L1881–1901](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1881-L1901)).
  The pin asserts this in Python in `test_fork_epoch_before_not_rewarded_for_attesting`
  ([test_pq_fork_attesting_set.py L198](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/tests/core/pyspec/eth_consensus_specs/test/pq/fork/test_pq_fork_attesting_set.py#L198)),
  which emits only the upgrade.
- The combined layer zeroes both participation lists in `upgrade_to_pq`
  ([C fork.md L566–572](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/specs/_features/pq/fork.md#L566-L572))
  and adds `test_fork_participation_reset_changes_nothing_through_upgrade_epoch`
  ([C L384](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/tests/core/pyspec/eth_consensus_specs/test/pq/fork/test_pq_fork_attesting_set.py#L384)).
  It also adds the transition vector `test_transition_epoch_before_upgrade_not_justified_from_carried_flags`
  ([C L370](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/tests/core/pyspec/eth_consensus_specs/test/pq/transition/test_transition.py#L370)).
- The skip layer contains the reset. At the end of F it weighs justification with both target
  balances at zero
  ([K L1919–1943](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1919-L1943)).
  It returns early from `process_inactivity_updates`
  ([K L1952–1972](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1952-L1972))
  and from `process_rewards_and_penalties`
  ([K L1982–2000](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1982-L2000)).
  Its implementer note is at
  [K fork.md L57–62](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/fork.md#L57-L62),
  and it adds two transition vectors
  ([K test_transition.py L505, L638](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/tests/core/pyspec/eth_consensus_specs/test/pq/transition/test_transition.py#L505)).

**Counterexamples I tried that failed.**

- A total carried into F. `Cache.total_active_balance` has three slots
  ([G cache.rs L18–31](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/types/src/cache.rs#L18-L31)),
  but only `Current` is ever filled
  ([G accessors.rs L696–718](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/accessors.rs#L696-L718)).
  `Previous` is read only by metrics
  ([G metrics service.rs L291](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/metrics/src/service.rs#L291)).
  `advance_epoch` moves the never-filled `Next` into `Current`
  ([G cache.rs L38–50](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/types/src/cache.rs#L38-L50)),
  and it is the last step of epoch processing
  ([G gloas/epoch_processing.rs L98](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/gloas/epoch_processing.rs#L98)).
  The upgrade runs only after the old fork's `process_slots` has reached the fork slot
  ([G combined.rs L710–729](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/combined.rs#L710-L729),
  [gloas/slot_processing.rs L58–66](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/gloas/slot_processing.rs#L58-L66)).
  So the cache the upgrade moves into the new state
  ([G fork.rs L858, L942](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/fork.rs#L858))
  holds no total, and F's first read rebuilds it from the upgraded registry. That last step is
  *reasoned* from the code order; I did not run it.
- A participation total or progressive balance. None exists. Epoch processing and fork choice's
  pull-up recompute participation from the flag lists every time
  ([G epoch_intermediates.rs L199–329](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_intermediates.rs#L199-L329)).
- A base-reward-per-increment cache. None exists. It is derived on each call from the cached total
  ([G accessors.rs L924–934](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/accessors.rs#L924-L934)).
- The combined reset changing F's blocks. It does not. Grandine's end-of-F−1 processing already
  rotated the lists and zeroed `current_epoch_participation`
  ([G gloas/epoch_processing.rs L90](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/gloas/epoch_processing.rs#L90),
  [altair/epoch_processing.rs L299](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_processing.rs#L299)).
  No F−1 attestation can enter an F block either, because F−1's committees are empty, once the port
  starts the PQ state with an empty committee cache. Unported, the cache is carried and F−1
  attestations still pass (§5). With that port, the reset changes only the carried
  `previous_epoch_participation`.

## Issues

### 1. Definitions: one global table, expressible per fork with a contained refactor

- *Read.* `TIMELY_SOURCE_WEIGHT` 14, `TIMELY_TARGET_WEIGHT` 26, `TIMELY_HEAD_WEIGHT` 14,
  `PARTICIPATION_FLAG_WEIGHTS` as `(flag index, weight)` pairs, `SYNC_REWARD_WEIGHT` 2,
  `PROPOSER_WEIGHT` 8 and `WEIGHT_DENOMINATOR` 64 are `pub const` in one module
  ([G types/src/altair/consts.rs L21–33](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/types/src/altair/consts.rs#L21-L33)).
  They are not `Preset` or `Config` fields, and no later fork's `consts.rs` redefines them.
- *Read.* The only guard is `const_assert_eq!` that the five sum to 64
  ([L35–42](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/types/src/altair/consts.rs#L35-L42)).
  PQ's 15 + 26 + 15 + 0 + 8 also makes 64, so an in-place edit compiles. The inherited Altair to Gloas
  rewards vectors would then fail
  ([G epoch_intermediates.rs L483–499](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_intermediates.rs#L483-L499)).
- *Read.* Two precedents make a per-fork value expressible.
  - `epoch_deltas` already takes the fork's `inactivity_penalty_quotient` as an argument
    ([G epoch_intermediates.rs L375–382](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_intermediates.rs#L375-L382)),
    and each fork's epoch processing passes it in
    ([G gloas/epoch_processing.rs L64–73](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/gloas/epoch_processing.rs#L64-L73)).
  - The rewards API picks that quotient by `Phase`
    ([G attestation_rewards.rs L353–357](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/attestation_rewards.rs#L353-L357)).
  - Fork-suffixed constants already exist, such as `INTERVALS_PER_SLOT_GLOAS`
    ([G gloas/consts.rs L81](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/types/src/gloas/consts.rs#L81)).

  So the port adds a PQ table, such as a `types/src/pq/consts.rs`, and threads a weights argument next
  to the quotient through `epoch_deltas`, the rewards API and the block processing PQ copies. That
  changes shared signatures, not the architecture. Size: tens of lines (estimate).

### 2. Readers

Ten production files read the weights; seven are reachable from Gloas. The table lists every reader,
with what a PQ port must do. "Consensus" means the value enters
the state root.

| Reader | Where | Reads | Consensus | PQ port |
|---|---|---|---|---|
| Flag rewards and penalties | `epoch_deltas`, [G epoch_intermediates.rs L413–465](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_intermediates.rs#L413-L465) | source, target and head weights, `WEIGHT_DENOMINATOR` | yes | pass PQ's table. Also the orbit multiplier and the flag denominator from the previous attesting set ([S L1930–1951](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1930-L1951)), where Grandine uses the one total ([G L391–397](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_intermediates.rs#L391-L397)) |
| Proposer's attestation share | Gloas `apply_attestation`, [G gloas/block_processing.rs L1022–1071](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/gloas/block_processing.rs#L1022-L1071) | `PARTICIPATION_FLAG_WEIGHTS`, `PROPOSER_WEIGHT`, `WEIGHT_DENOMINATOR` | yes | PQ's table. Unchanged 8/64 keeps the 448 denominator. Base reward through `get_attester_base_reward`, where Grandine uses effective balance alone ([L1027–1029](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/gloas/block_processing.rs#L1027-L1029)) |
| Proposer's payload-attestation share | none | — | — | Gloas pays none; PQ removes the operation |
| Sync rewards | `sync_committee_rewards`, [G altair/block_processing.rs L532–547](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/block_processing.rs#L532-L547), called from Gloas `process_block` ([G gloas/block_processing.rs L197–204](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/gloas/block_processing.rs#L197-L204)) | `SYNC_REWARD_WEIGHT`, `PROPOSER_WEIGHT` | yes, until F | drop the call. PQ blocks carry no aggregate |
| Whistleblower's proposer share | `slash_validator`, [G electra.rs L196](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/electra.rs#L196), which Gloas calls ([G gloas.rs L71](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/gloas.rs#L71)) | `PROPOSER_WEIGHT`, `WEIGHT_DENOMINATOR` | yes | none: 8/64 is unchanged |
| Inactivity | `process_inactivity_updates`, [G altair/epoch_processing.rs L176–228](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_processing.rs#L176-L228); penalty in `epoch_deltas` L452–457 | no weight; flags and eligibility | yes | eligibility from the attesting set (§4) |
| Base reward | [G accessors.rs L904–934](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/accessors.rs#L904-L934) | no weight; the cached total | yes | none: the total already sums all active stake, as `get_total_active_stake` does |
| Rewards API, attestations | live: [G attestation_rewards.rs L311–406](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/attestation_rewards.rs#L311-L406); ideal rewards L194–213; stored: [G http_api standard.rs L2903–2967](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/http_api/src/standard.rs#L2903-L2967) | the flag weights, through `epoch_deltas` and directly | no | pick the table by the phase both paths already compute: the state's phase, and `phase_at_epoch(epoch + 1)` (L2960) |
| Rewards API, blocks | slot report, [G block_processor.rs L307–330](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/fork_choice_control/src/block_processor.rs#L307-L330) | whatever block processing paid | no | follows the transition |
| Rewards API, sync committee | [G standard.rs L3077–3115](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/http_api/src/standard.rs#L3077-L3115) | `SYNC_REWARD_WEIGHT` | no | return empty from F. Gated only by `phase < Altair` (L3091), it reaches `.expect("post-Altair blocks have a sync aggregate")` (L3102), which a PQ block would fail (*reasoned*) |
| Config endpoint | [G full_config.rs L259–265](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/http_api/src/full_config.rs#L259-L265) | all six as single values | no | decide what to report. The format has one value per name |
| Block packing | `added_weight`, [G attestation_packer.rs L324–360](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/operation_pools/src/attestation_agg_pool/attestation_packer.rs#L324-L360) | `PARTICIPATION_FLAG_WEIGHTS` | no | Heze's weights price PQ votes slightly off, so packing is a little worse (*reasoned*); other uses at L1083 and L1231 are in tests |
| Light-client endpoints | none | — | — | Grandine serves none at this pin |
| Copies PQ does not reach | Altair and Bellatrix `slash_validator`, [G altair.rs L51](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/altair.rs#L51), [G bellatrix.rs L50](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/bellatrix.rs#L50); Altair and Electra proposer shares, [G altair/block_processing.rs L365–386](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/block_processing.rs#L365-L386), [G electra/block_processing.rs L729–750](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/electra/block_processing.rs#L729-L750) | the same constants | for their own forks | none: keep Heze's table. A port that copies one of them for PQ must pass PQ's |
| Validator performance | [G validator_statistics attestations.rs](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/validator_statistics/src/attestations.rs) | no weight | no | none |

### 3. Caches

- *Read.* The total active balance is cached per state under `RelativeEpoch::Current`, filled lazily
  from `is_active_validator` over the registry
  ([G accessors.rs L692–731](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/accessors.rs#L692-L731)).
  It is rotated by `advance_epoch` and moved through upgrades, but empty at each upgrade, as shown under
  Checked. A state loaded from storage gets a fresh cache, as the
  [earlier Grandine review](2026-12-11-grandine-client-review.md) found.
- *Read.* Nothing else in consensus code caches a weight- or participation-derived value. The base
  reward per increment is recomputed per block from the total
  ([G gloas/block_processing.rs L995](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/gloas/block_processing.rs#L995)).
  `Statistics` is rebuilt each epoch end and on each pulled-up block
  ([G combined.rs L779–782](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/combined.rs#L779-L782),
  [G store.rs L2700](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/fork_choice_store/src/store.rs#L2700)).
- *Read, new since the earlier review.* Grandine persists **derived fields** for finalized epochs to
  serve historical queries. Each record holds the epoch start state's total
  ([G derived_fields.rs L985–1041](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/fork_choice_control/src/derived_fields.rs#L985-L1041)),
  keyed by the stored slot and served only for that epoch
  ([G queries.rs L1320–1341](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/fork_choice_control/src/queries.rs#L1320-L1341)).
  It also holds `EpochRewardInputs`, the previous epoch's source, target and head balances from the
  inline `statistics`, plus eligibility edits from `is_eligible_for_penalties`
  ([L1163–1204](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/fork_choice_control/src/derived_fields.rs#L1163-L1204)),
  and the eligible inactivity scores
  ([L1207–1230](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/fork_choice_control/src/derived_fields.rs#L1207-L1230)).
  The stored attestation-rewards path reads them for epoch E from the record at E+1's start
  ([G queries.rs L1503–1528](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/fork_choice_control/src/queries.rs#L1503-L1528)).
  For F−1 that is the record at F's start, built from a PQ state with F−1's flags. The record is
  written once, so a node that archived F with an unported build keeps the wrong F−1 rewards after it
  upgrades (*reasoned*). This is not consensus, but these inputs need the same eligibility port as
  epoch processing.

### 4. Crossing the upgrade

**F's first blocks: weights, if the port passes them; totals already match.** Under the pin and both
layers, every attestation in an F block targets F, so PQ's weights apply without ambiguity. Grandine's
base reward per increment comes from all stake active at F. The upgrade has exited unregistered
validators at F, so that equals `get_total_active_stake`. The two-totals split for churn, quorum and
slashings is the
[two-totals record](../analysis/2026-12-10-two-totals-at-the-fork.md)'s, not a weight question. A port
that reuses Gloas `apply_attestation` with the global table pays the proposer 54 instead of 56 base
rewards per 448 for each attester that sets all three flags, and lacks the orbit multiplier. The state
root splits at F's first block with an attestation (*reasoned*). The pin's PQ block-processing vectors
price this with `spec.PARTICIPATION_FLAG_WEIGHTS`
([test_process_attestation.py L236](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/tests/core/pyspec/eth_consensus_specs/test/pq/block_processing/test_process_attestation.py#L236)),
so a port that runs them catches it.

**End of F, processing F−1: four traps in an unported Grandine.** They all come from one mechanism.
`statistics_and_summaries` marks a validator active in F−1 and eligible with inline predicates
([G epoch_intermediates.rs L218–220](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_intermediates.rs#L218-L220),
[G predicates.rs L70–76](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/predicates.rs#L70-L76)),
not from F−1's attesting set. So Heze's whole active set at F−1 is eligible, including unregistered
validators exited at F, which still hold balances. A port that also moves eligibility to the attesting
set, as it must for every later epoch, avoids all four with no special case. I list them for a port
that has not.

- **T1, rewards for F−1 votes.** `epoch_deltas` pays each eligible unslashed validator with a carried
  flag and penalizes the rest for source and target
  ([G L429–458](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_intermediates.rs#L429-L458)).
  The spec pays no one. The state root splits at the end of F (*reasoned*).
- **T2, inactivity scores.** Each eligible unslashed validator gets −1 if it voted target in F−1 and +4
  if not, then −16 outside a leak
  ([G altair/epoch_processing.rs L191–217](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_processing.rs#L191-L217)).
  The spec leaves every unslashed score alone. With all scores at 0 and no leak both give 0, so the
  split shows only through validators with nonzero scores. Mainnet always has some, from recent
  downtime (*reasoned*). Slashed validators get the same update in both.
- **T3, justification of F−1.** Grandine weighs F−1's Heze target flags against its one total
  ([G altair/epoch_processing.rs L160–174](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_processing.rs#L160-L174)),
  both at the end of F and on every F block's pull-up (Checked). Since the denominator is stake active
  at F, a registered majority that voted in F−1 can justify F−1, and finalize F−2, where the spec
  counts F−1's empty core. This is the case the combined layer's transition vector builds. The
  current-epoch half, F's own votes counted against all active stake instead of the core, is the
  steady-state core-only trap from the earlier review.
- **T4, the weight table at the end of F.** Slashed validators are eligible in both, and Grandine
  penalizes them as the spec does
  ([G L436–450](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_intermediates.rs#L436-L450)),
  as long as it uses PQ's 15 for source. Grandine's natural port uses PQ's table there, since it picks
  code by the state's fork: Gloas's `process_epoch` is Gloas's file, and the rewards API keys on the
  rewarding epoch's phase. A port that chose weights by the epoch of the votes would charge 14 and
  split on every slashed validator not yet withdrawable. The spec states this nowhere: it follows
  only from `process_epoch` being PQ's.

**How this relates to the earlier records.** T1 and T3 restate the
[earlier Grandine review](2026-12-11-grandine-client-review.md)'s §2 ("the end of F counts and pays F−1's
Heze votes", and the same in unrealized justification). T2 and T4 are new. The
[client-traps record](../analysis/2026-12-10-client-traps-at-the-fork.md)'s trap 5 says "Grandine reaches
no reader as it stands"; that holds for carried totals only. Like Prysm, Grandine reads the carried flags
through inline predicates.

**The rewards API mirrors all four.** It runs justification and inactivity itself
([G attestation_rewards.rs L311–345](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/attestation_rewards.rs#L311-L345)),
and so do the stored inputs of §3. Unported, they report F−1's Heze voters as rewarded.

### 5. The two trial layers against these traps

| Trap | Pin | Combined (`d0cc183d3`, flag reset) | Skip end of F (`8ae51d434`, reset + three guards) |
|---|---|---|---|
| Carried totals or participation caches | absent in Grandine | absent | absent |
| T1 rewards for F−1 | Heze voters paid, non-voters penalized | **not removed**: all flags are zero, so every Heze-active validator is penalized for source and target (and F−1 votes are paid again if the committee cache is not ported, see T3) | removed: no rewards or penalties at the end of F |
| T2 inactivity | voters −1, non-voters +4, then −16 | **not removed**: every unslashed eligible validator +4, then −16 outside a leak, so scores fall by min(score, 12) outside a leak and rise by 4 during one, where the spec keeps them | removed: no updates at the end of F |
| T3 justification of F−1 (end of F and pull-ups) | can justify F−1 | removed only once the committee cache is ported: no F−1 flags are left to count. With the cache carried, an F−1 attestation in an F block sets the flags again | removed |
| T4 which table at the end of F | PQ's, for slashed validators | same as the pin | removed: no penalty applied |
| Weights in F's blocks and from F+1 | port must pass PQ's table | unchanged | unchanged |

The reasons:

- **The reset removes only what reads flags without eligibility.** It removes justification, which
  sums flags. T1 and T2 come from Grandine's eligibility, which the reset leaves alone. Zero flags turn
  "paid" into "penalized" for the same set.
- **The reset holds for T3 only with a fresh committee cache.** At this pin Grandine still moves its
  committee cache through every upgrade
  ([G cache.rs L43–44](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/types/src/cache.rs#L43-L44),
  [G fork.rs L858, L942](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/fork.rs#L858)), so F's previous-epoch committees
  are Heze's F−1 committees, and an F block can include an F−1 attestation, as the earlier review's §1
  ("F−1 attestations pass in F blocks") found. That attestation sets F−1 flags after the reset, so T3
  returns and T1 pays those votes. The reset closes T3 only once the port starts the PQ state with an
  empty cache.
- **The reset needs no port in Grandine, but adds no protection beyond T3.** Grandine's upgrade copies
  the lists from the pre-state
  ([G fork.rs L835–836, L903–904](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/helper_functions/src/fork.rs#L903-L904)),
  so the port writes zeros there, one line per list.
- **The skip layer removes T1 to T4 only through its guards.** Grandine's guard functions take no
  config today
  ([G unphased/epoch_processing.rs L302–315](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/unphased/epoch_processing.rs#L302-L315),
  [G altair/epoch_processing.rs L330–333](https://github.com/grandinetech/grandine/blob/eb27a3dbcdac5ed2d48ad3c5540ad8717795b5bd/transition_functions/src/altair/epoch_processing.rs#L330-L333)),
  so the PQ guards need the fork epoch passed in, or a check in PQ's own `process_epoch`.
  - The rewards API needs the same guards. The live path calls the shared functions, and the stored
    path, `post_altair_rewards_from_inputs`, has no such hook.
  - The skip layer's two vectors run through the end of F and compare the whole post-state, so a port
    that misses a guard fails them (*reasoned*).
  - The guards keep end-of-F correct even for a port whose eligibility is still wrong. They are three
    special cases where the pin needs none.

**Recommendation for #215, Grandine only.**

- The reset alone is not enough for Grandine. It closes T3, once the committee cache is ported, and
  turns T1 and T2 into a different split.
- The skip layer closes everything at the end of F.
- The pin is also correct for Grandine, and its eligibility port is needed for every later epoch
  anyway.
- Whichever is taken, the end of F needs an emitted vector that checks balances and inactivity scores
  while some validator is slashed and some unslashed score is nonzero. Only that combination
  separates T2 and T4 from the spec. The combined and skip vectors I read do not say they build it;
  I did not check their states.
- Implementer note for the pin and the combined layer: weights follow the fork of the state being
  processed, so the end of F uses PQ's weights for F−1.

## Not checked

- No Grandine build or run. Every "split" above is reasoned from code read at the pin.
- Whether the combined and skip vectors' states hold a slashed validator or a nonzero unslashed
  inactivity score at F, which T2 and T4 need in order to show.
- Whether the inherited Altair `rewards` vectors are emitted for PQ.
- EthLib's reward proofs (#215 case 9), and the other five clients (#216 to #220).
- Fork choice and fast-confirmation weights, which are stake, not reward weights.
