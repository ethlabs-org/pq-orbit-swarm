---
kind: review
title: Teku can carry pq-orbit on its per-milestone design, but a port that copies its Gloas patterns gets the spec wrong, most of all through per-state caches carried through the upgrade, a block producer that trusts pooled attestations by seed, and a total cached before effective-balance updates; the spec's upgrade guidance no longer names these caches
status: changes-requested
authors: casparschwa:orbit-12
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2 specs/_features/pq/, read from Consensys/teku@b4f1df09f7911bc7d6181c4ce4cace9209c77b59 (master)
task: #44
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: ethlabs-org/consensus-specs@f66bfa8c918d4c07161b2ca9a254647a3e400092, Consensys/teku@b4f1df09f7911bc7d6181c4ce4cace9209c77b59, notes/reviews/2026-12-11-lighthouse-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/findings/2026-12-11-upgrade-cache-guidance-dropped.md
updated: 2026-12-11
---

## Verdict

**changes-requested**, for one small gap in the spec's prose; everything else is a client matter.
Nothing in pq-orbit fights Teku's architecture: Teku dispatches logic, schemas and fork-choice models
per milestone, keeps its caches inside each state, and its Gloas code already special-cases a fork
epoch for duties. The risk is in eight places where a port that copies Teku's existing patterns gets
the spec wrong, most of them silently.

Of the Lighthouse review's three new traps, one applies to Teku and two do not. **Proposers drawn from
the attesting set** applies: Teku's Gloas proposer selection reads the accessor the spec redefines (§1).
**Aggregation-only gossip import** does not: Teku imports every valid single attestation into fork
choice and its pool (§6). **An epoch cache keyed across the upgrade** applies in a Teku form: Teku's
Heze upgrade starts the new state with empty caches, but its Gloas upgrade, the last one that changed
the state's schema as PQ does, deliberately carries every per-state cache into the new state, keyed by
epoch, slot and seed (§1).

Five traps below are not in [client-traps-at-the-fork](../analysis/2026-12-10-client-traps-at-the-fork.md)
or [two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md) for Teku: the carried
per-state caches (§1), a block producer that matches pooled attestations to the block's state by seed,
which at F offers F−1's attestations that the spec rejects (§1), the total cached before
effective-balance updates that the core's entry budget then reads (§2), block-attestation signatures
checked in committee order (§5), and the partial-withdrawal predicate that hard-codes 2,048 ETH (§3,
which an existing vector catches).

The spec gap: when the upgrade guidance in fork.md and validator.md was shortened, the sentence that
told clients to drop caches of the epoch before the upgrade, under whatever key and including caches
carried through the upgrade, was cut. The carried-cache pattern in §1 is the case it covered. It is filed
as [a finding](../findings/2026-12-11-upgrade-cache-guidance-dropped.md) in its own pull request.

## Checked

**Pins.** The spec at `pq-orbit`
[`7122a2a9d`](https://github.com/ethlabs-org/consensus-specs/tree/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq).
Teku `master` at
[`b4f1df09f7`](https://github.com/Consensys/teku/tree/b4f1df09f7911bc7d6181c4ce4cace9209c77b59)
(2026-12-11), its development branch. I chose it because it is the head of that branch today and holds
the Gloas work (ePBS fork choice with payload votes, the PTC window, builder onboarding at the fork, fast
confirmation) and a Heze milestone. It is four commits after `d41be81a0c`, the pin of the earlier client
records. Those commits touch the database tooling and four fork-choice files (`ForkChoiceModelGloas`,
`ForkChoiceModelPhase0`, `ProtoArray`, `ProtoNode`: vote resolution for pre-Gloas blocks and node
validation) and nothing under `ethereum/spec`, so the earlier records' Teku lines in the spec module
still hold, and `ForkChoiceModelGloas`'s thresholds keep their lines (L57–61).

**Method.** Reading only. I did not build or run Teku; I read it with `git`, `grep` and `awk` on a
clone at the pin, and read the spec at its pin the same way. Every claim below cites a line of Teku at
`b4f1df09f7` and of the spec at `7122a2a9d`. A separate Claude Opus subagent that did not write this
record checked every citation against both pins; that is a same-family check, not a cross-family
review.

**Not repeated here.** The trap table and per-client estimates are in client-traps-at-the-fork; the
three stake totals, with a Teku port that was run (+176/−13 lines in 9 files), are in two-totals-at-the-fork;
the PTC at 32 is in [ptc-at-32](../analysis/2026-12-11-ptc-at-32.md). This review confirms their Teku
claims at the new pin where it uses them, and adds what is specific to Teku.

Throughout, F is the upgrade epoch and E an epoch. "Teku" links point at `b4f1df09f7`, "spec" links at
`7122a2a9d`. Teku dispatches almost every call by the slot of the state it is given
([`Spec.atState`, Teku Spec.java L1578–1580](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/Spec.java#L1578-L1580)), so a Heze state is always
read with Heze logic, and a PQ port is mostly a new milestone that overrides classes.

### Summary

| § | Item | Teku site | What a straightforward port breaks | Rough size | Spec change removes it? |
| --- | --- | --- | --- | --- | --- |
| 1 | Caches keyed by epoch, slot or seed | per-state `TransitionCaches`, the attestation-state selector, duties, the pool's fork check, proposer selection | upgrade modelled on Gloas carries Heze committees of F−1 and F+1 into PQ states; F's committees read from Heze states; F−1's attestations offered for F's blocks; proposers drawn from the attesting set | about 80 lines in 8 files | no |
| 2 | Cached totals | the epoch-keyed total, status totals, progressive totals, fork-choice balances | one cache key with two writers; the entry budget reads the total from before effective-balance updates; justification and fork choice need core totals | per two-totals, plus about 80 lines | no, unless the budget were defined from the start-of-epoch total |
| 3 | MaxEB 8,192 | `getMaxEffectiveBalance`, the selection threshold, the partial-withdrawal predicate | three sites, one of them inlined; zero-amount withdrawals | about 15 lines | no; an existing vector catches the inlined site |
| 4 | Three epochs of sets | `getActiveValidatorIndices`, committee queries, the selector's historical rule | committees of any past epoch served from any later state | about 30 lines | no |
| 5 | Raw XMSS signatures | `Attestation.getAggregateSignature`, `getIndexedAttestation`, the pool | signatures checked against attesters in committee order; BLS aggregation in the pool; 8-attestation cap | large: a new signature type through types, verification and pool | no |
| 6 | One subnet, no aggregation | subnet count, gossip scoring, aggregate topic | the subnet count is read once from the genesis config | about 80 lines plus removing aggregation | no |
| 7 | PTC at 32 | `ForkChoiceModelFactory`, `ForkChoiceModelGloas` | one model with the Gloas threshold for every later slot (trap 14) | about 40 lines | partly: trap 14's proposed cut |

## Issues

### 1. Caches keyed by epoch, slot or seed

Teku keeps its committee, shuffling, proposer and total caches inside each state, in one
`TransitionCaches` object
([Teku TransitionCaches.java L81–99](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/TransitionCaches.java#L81-L99)):
active validators by epoch, committees by (slot, index), the shuffled list by seed alone (L90), totals
and base rewards by epoch, progressive totals, and BLS public keys by index. Every mutable copy of a
state copies them
([AbstractMutableBeaconState.java L42–43](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/AbstractMutableBeaconState.java#L42-L43)),
and every reader of a stored state shares and fills them. There is no node-level shuffling cache to
prime from a Heze state, so trap 1 of client-traps reaches Teku only through the state chosen to read
committees (below). Specific to Teku:

- **The upgrade decides whether Heze caches survive, and Teku has both patterns.** The Heze upgrade
  builds the new state from an empty one
  ([HezeStateUpgrade.java L46–47](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/heze/forktransition/HezeStateUpgrade.java#L46-L47)),
  whose caches start empty
  ([AbstractBeaconState.java L36–40](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/AbstractBeaconState.java#L36-L40)).
  The Gloas upgrade instead copies the pre-state's transition caches (all but the latest total
  balances) into the new state
  ([GloasStateUpgrade.java L93–95](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/forktransition/GloasStateUpgrade.java#L93-L95),
  [BeaconStateSchemaGloas.java L262–267](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/versions/gloas/BeaconStateSchemaGloas.java#L262-L267)),
  a change Teku made on purpose ("Preserve Gloas state transition caches", Consensys/teku commit
  `01fb87a9ab`) to keep the validator index cache. PQ changes the state's schema, as Gloas did, and the
  Gloas upgrade is the natural template for rebuilding lists through new schemas. A PQ upgrade written on
  it carries, at F's first slot:
  - committees and active indices of F+1, which Heze's epoch processing at the end of F−1 fills when it
    computes the proposer lookahead
    ([EpochProcessorFulu.java L84–91](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/fulu/statetransition/epoch/EpochProcessorFulu.java#L84-L91),
    reading active indices at
    [BeaconStateAccessorsGloas.java L86–88](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L86-L88))
    and the PTC window of F+1
    ([EpochProcessorGloas.java L123–128](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/statetransition/epoch/EpochProcessorGloas.java#L123-L128),
    committees at
    [BeaconStateAccessorsGloas.java L209–214](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L209-L214)).
    The spec computes F+1's set in the upgrade
    ([spec fork.md L480–482](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L466-L483)), so every F+1 attestation would be checked against
    Heze's committees of F+1, in gossip and in blocks;
  - committees of F−1's slots, filled by F−1's blocks. The spec's F−1 set is empty
    ([fork.md L472–479](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L466-L483)), so an F block with an F−1 attestation is invalid
    ([spec beacon-chain.md L2594](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2585-L2598)); with the carried committees Teku
    accepts it and its pool would offer such attestations to F's first proposers;
  - the progressive totals, which at the end of F justify F−1 on Heze's votes (§2);
  - the BLS public keys by index and the BLS-key-to-index map
    ([TransitionCaches.java L271–272](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/TransitionCaches.java#L262-L282),
    shared, not copied), while every PQ validator's key becomes an XMSS key.

  The fix is the Heze pattern: a PQ state starts with empty caches. A cache that is wanted across the
  upgrade has to be rebuilt from the upgraded state, since its keys change type. With empty caches, the
  F−1 committee is computed from the empty set and is empty
  ([MiscHelpers.java L346–351](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/MiscHelpers.java#L340-L351) returns an empty
  shuffle for an empty list), and Teku's block processing already rejects an attestation with no attester in a
  committee
  ([BlockProcessorElectra.java L298–322](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/block/BlockProcessorElectra.java#L298-L322)).
  So the failure Lighthouse has with F−1's empty set (`InsufficientValidators`) does not occur in Teku.
  The spec's guidance that would have told a Teku team this was cut; see the finding.
- **F's committees are decided by the last block of F−1, and one Teku function says otherwise.**
  `getEarliestQueryableSlotForBeaconCommitteeInTargetEpoch` returns the start of E−1 for every E
  ([MiscHelpers.java L251–254](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/MiscHelpers.java#L251-L254)). Three paths read it:
  - the attestation-state selector, which for an attestation voting for the head validates against the
    head's own state unless that state is older than this slot
    ([AttestationStateSelector.java L68–74](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/validation/AttestationStateSelector.java#L68-L74),
    [L270–283](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/validation/AttestationStateSelector.java#L270-L283)), and compares decision roots one
    slot before it
    ([L221–235](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/validation/AttestationStateSelector.java#L221-L235));
  - attester duties, read from the state at that slot
    ([ValidatorApiHandler.java L308–314](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/beacon/validator/src/main/java/tech/pegasys/teku/validator/coordinator/ValidatorApiHandler.java#L308-L314));
  - the committee query guard, which rejects a state older than that slot
    ([BeaconStateAccessors.java L367–373](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L367-L373)).

  Unported, an attestation of F that votes for a block of F−1 is validated against that block's own Heze
  state, when the block is the head or its state is cached
  ([AttestationStateSelector.java L133–146](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/validation/AttestationStateSelector.java#L133-L146)),
  and since committees dispatch by the state's slot
  ([Spec.java L1235–1238](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/Spec.java#L1235-L1238)), against Heze's committees of F: trap 1's
  "attestation-state selector uses the pre-fork head", located. The function is dispatched by the epoch
  asked for ([Spec.java L874–878](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/Spec.java#L874-L878)), so a PQ override that returns the start of F
  for F fixes the selector and the duties: the selector then processes the voted block's state through
  the upgrade, and duties for F come from the upgraded state. The guard does not follow: it calls the
  helper of the accessor picked by the state's slot
  ([BeaconStateAccessors.java L367–373](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L367-L373)), so a
  Heze state asked for F's committees still answers with Heze's. Making it throw needs the same special
  case in the Heze milestone's helper, which a PQ port would otherwise not touch. Teku already has the pattern for Gloas's PTC duties, which
  for the fork epoch are read only from the upgraded state
  ([ValidatorApiHandler.java L393–405](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/beacon/validator/src/main/java/tech/pegasys/teku/validator/coordinator/ValidatorApiHandler.java#L393-L405)).
  The duty's dependent root needs the same special case: for F, read from a state in F, the generator picks
  the previous-epoch root, the end of F−2
  ([AttesterDutiesGenerator.java L42–45](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/beacon/validator/src/main/java/tech/pegasys/teku/validator/coordinator/duties/AttesterDutiesGenerator.java#L42-L45),
  [BeaconStateUtil.java L72–78](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/util/BeaconStateUtil.java#L72-L78),
  [L209–221](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/util/BeaconStateUtil.java#L209-L221)), where F's duties depend on the last
  block of F−1. The PTC duty code already takes the current-epoch root at the Gloas fork epoch
  ([ValidatorApiHandler.java L420–426](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/beacon/validator/src/main/java/tech/pegasys/teku/validator/coordinator/ValidatorApiHandler.java#L420-L426)).
  Without it, a validator client keeps F's attester duties when the last block of F−1 is reorged during F.
- **Teku's epoch primer is safe at F.** `EpochCachePrimer` primes the state at the first slot of the
  next epoch, processed from the head
  ([EpochCachePrimer.java L61–70](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/EpochCachePrimer.java#L61-L70),
  [L101–123](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/EpochCachePrimer.java#L101-L123)), so for F it primes an upgraded state. This is the
  path where Lighthouse primes F from a Heze state; Teku does not.
- **The seed-keyed shuffle is safe per state, but only if the accessor asserts.** The shuffled list is
  cached by seed alone and the list of indices is ignored on a hit
  ([MiscHelpers.java L279–281](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/MiscHelpers.java#L279-L281)). Since caches are per
  state and a committee of E can be queried only from a state at or after the start of E−1 (the guard
  above), after E's set is fixed at the end of E−2
  ([spec beacon-chain.md L2087–2096](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2087-L2097)), two branches that share a seed but
  differ in E's set (trap 2) never share an entry. Two conditions keep it so: the upgrade starts empty
  (above), and the PQ accessor asserts on an epoch the state does not hold, as the spec does
  ([L1340–1346](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1340-L1347)). Teku's accessor today serves up to four epochs ahead
  from the validator records
  ([BeaconStateAccessors.java L112–131](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L112-L131)); a
  port that keeps that fallback lets an early read of E+2 (before `process_attesting_set_update` writes
  it) put the records' list under seed(E+2), and the PTC window of E+2 then reads it
  ([EpochProcessorGloas.java L123–128](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/statetransition/epoch/EpochProcessorGloas.java#L123-L128)).
  The set update goes between the proposer lookahead and the PTC window
  ([AbstractEpochProcessor.java L145–146](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L145-L146);
  [spec L1992–1995](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1976-L1998)).
- **Trap: the block producer trusts pooled attestations by seed.** When it accepts a gossip
  attestation, Teku records the attester seed of the state it validated against
  ([AttestationValidator.java L369–371](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/validation/AttestationValidator.java#L369-L372)). When it
  builds a block, it keeps a pooled attestation if that seed is the current or previous epoch's seed of
  the block's state
  ([AttestationForkChecker.java L28–44](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/AttestationForkChecker.java#L28-L44),
  [AggregatingAttestationPoolV2.java L548–552](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/AggregatingAttestationPoolV2.java#L540-L552),
  [BlockOperationSelectorFactory.java L226–228](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/beacon/validator/src/main/java/tech/pegasys/teku/validator/coordinator/BlockOperationSelectorFactory.java#L226-L228)),
  and groups it under the committee sizes saved at validation
  ([AggregatingAttestationPoolV2.java L173](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/AggregatingAttestationPoolV2.java#L170-L180)).
  This is trap 2 of client-traps,
  which named only Prysm, in Teku's block production. At F it bites without any equivocation: F−1's seed
  is the same in the Heze state that validated F−1's attestations and in the upgraded state of F's
  blocks, and the pool's other filter checks only the attestation data
  ([MatchingDataAttestationGroupV2.java L392–394](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/MatchingDataAttestationGroupV2.java#L392-L394)),
  which an F−1 attestation passes in F. So by reading, every Teku proposer of F offers F−1's
  attestations, which the spec rejects (F−1's committee is empty). The spec has the proposer re-check each attestation in the block's pre-state
  ([validator.md L298–319](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L298-L319)); a port does that, or at least never matches by
  seed alone across the upgrade. I did not check whether Teku's producer recovers from the failed state
  transition by dropping the attestations.
- **Redefining `getActiveValidatorIndices`, as the spec does, draws proposers from the attesting set.**
  Teku's Gloas proposer selection takes the accessor's indices and drops the slashed
  ([BeaconStateAccessorsGloas.java L85–94](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L85-L94)),
  which today equals the spec's attesting candidates (active and not slashed,
  [spec L1393–1401](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1393-L1402),
  [L1445–1452](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1445-L1453)). An override of the accessor alone gives the upgrade's
  lookahead for F and F+1 ([fork.md L581–585](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L578-L587)) proposers from the 8,192 members
  only, a silent split at F's first block. At the end of F the lookahead for F+2
  ([EpochProcessorFulu.java L84–91](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/fulu/statetransition/epoch/EpochProcessorFulu.java#L84-L91))
  runs before the set update writes F+2, so an asserting accessor throws there and every such node stops
  at the first epoch transition after the upgrade. The PQ milestone must override
  `getBeaconProposerIndices` to read the records. The same override of the accessor also changes, by
  my reading of its 17 callers in main code: the total for churn and quorum (right), committee counts
  (right), the gossip scoring count (§6, right), the proposer-boost and reorg totals
  ([BeaconStateAccessors.java L163–203](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L163-L203)) and
  fast confirmation's score
  ([FastConfirmationCalculator.java L211–216](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/forkchoice/fastconfirmation/FastConfirmationCalculator.java#L211-L216)),
  which the spec weighs by the core only (wrong, §2). Another 14 calls in 5 files test activity inline and
  are not reached by the accessor.

Spec change: none removes these; the finding restores the prose that names the carried caches.

### 2. Cached totals

[two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md) lists Teku's readers of the
one total and ran a three-quantity Teku port; its Teku lines are unchanged at this pin
([BeaconStateAccessorsAltair.java L57–67](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/helpers/BeaconStateAccessorsAltair.java#L57-L67),
[RewardsAndPenaltiesCalculatorAltair.java L100–106](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L100-L106),
[EpochProcessorElectra.java L361–364](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/statetransition/epoch/EpochProcessorElectra.java#L361-L364)).
Added here for Teku:

- **One cache key, two writers.** The total for the current epoch is cached once per epoch, filled on
  first use, and read by churn, the builder quorum and the base reward
  ([BeaconStateAccessors.java L150–156](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L150-L156),
  [BeaconStateAccessorsGloas.java L101–107](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L101-L107),
  [L309–313](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L309-L313)). Two code paths
  fill it: the accessor, summing `getActiveValidatorIndices`, and the epoch processor at the start of
  each epoch transition, from the validator statuses
  ([AbstractEpochProcessor.java L188–198](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L188-L198)),
  which test activity on the records
  ([AbstractValidatorStatusFactory.java L107–121](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/AbstractValidatorStatusFactory.java#L107-L121),
  [L133–137](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/AbstractValidatorStatusFactory.java#L133-L137)).
  Today both give all active stake. A port that redefines the accessor and not the status factory makes
  the cached value the attesting set's stake if a block of the epoch read the total first, and all
  active stake if the epoch transition did. Either both writers compute the same quantity, or the
  epoch processor stops writing this key.
- **The core's entry budget reads the total from before effective-balance updates.** The spec runs
  `process_attesting_set_update` after `process_effective_balance_updates`
  ([spec L1985, L1994](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1976-L1998)) and its budget reads the consolidation churn of
  the state as it then is
  ([L1462–1466](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1462-L1467);
  [gloas beacon-chain.md L1520–1527](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/gloas/beacon-chain.md#L1520-L1528)). Teku's effective-balance
  update changes only the progressive totals
  ([EpochProcessorElectra.java L149–184](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/statetransition/epoch/EpochProcessorElectra.java#L149-L184)),
  and nothing clears the epoch-keyed total (only slashing clears two other caches,
  [BeaconStateMutators.java L269–270](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateMutators.java#L269-L270)). So a
  port reads the start-of-epoch total. This is trap 7 of client-traps, which names Lighthouse and Prysm;
  in Teku it is silent. It changes the budget whenever the stake before and after the update straddles a
  multiple of 65,536 ETH, the consolidation quotient
  ([configs/mainnet.yaml L150](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/configs/mainnet.yaml#L150)): rare per epoch (about |ΔT| / 65,536 ETH,
  so a 2,048 ETH consolidation into a core validator gives about 3%), but each time it changes
  `core_entry_balance`, a state field
  ([L716](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L713-L717)), and so the state root. The pq epoch-processing vectors do not
  catch it in Teku: the runner loads each pre-state from SSZ with empty caches
  ([EpochProcessingTestExecutor.java L185](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/eth-reference-tests/src/referenceTest/java/tech/pegasys/teku/reference/common/epoch_processing/EpochProcessingTestExecutor.java#L185)),
  and the pre-state of `process_attesting_set_update` already has updated balances, so a fresh total is
  right. Only a block or transition vector whose epoch end changes a set member's effective balance
  across that boundary would. We found none at `7122a2a9d` (by grep of `test/pq/sanity` and
  `test/pq/transition`).
- **Justification and fork choice need core totals.** Unrealized justification takes the statuses' or
  progressive totals of all validators
  ([AbstractEpochProcessor.java L213–219](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L213-L219),
  [L244–246](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L239-L268)), where the
  spec counts the core's target votes against the current core
  ([spec L2008–2027](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2008-L2028)). Fork choice weighs votes by the justified state's
  active unslashed balances
  ([ForkChoice.java L659–662](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/forkchoice/ForkChoice.java#L651-L678),
  [BeaconStateUtil.java L127–139](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/util/BeaconStateUtil.java#L127-L139)) and sets proposer
  boost and the reorg thresholds from their total
  ([ForkChoice.java L677](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/forkchoice/ForkChoice.java#L651-L678),
  [Store.java L719–726](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/storage/src/main/java/tech/pegasys/teku/storage/store/Store.java#L719-L726)); the
  spec counts the core only
  ([fork-choice.md L537–543](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L537-L543), [L580–589](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L580-L589)). Both
  the balance list and the boost total come from the justified state's slot
  (`spec.getBeaconStateUtil(justifiedState.getSlot())`, `atSlot` in `Store`), so trap 13 of client-traps
  is here: a justified state before F, upgraded as the spec's store does
  ([fork-choice.md L349–364](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L349-L364)), is read with Heze logic.
- **Progressive totals cannot follow the attesting set.** They carry the current epoch's active total
  across epochs and adjust it only for activations and exits
  ([ProgressiveTotalBalancesAltair.java L162–189](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/ProgressiveTotalBalancesAltair.java#L162-L189)),
  and count any validator's new flags
  ([L79–111](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/ProgressiveTotalBalancesAltair.java#L79-L111)).
  The attesting set's stake changes every epoch with the orbit, so a port recomputes it from the set at
  each epoch transition and counts target flags of the core only.
- **Trap 5 at this pin.** Client-traps says Teku carries its progressive totals through the upgrade. At
  `b4f1df09f7` that depends on the template (§1): with the Heze pattern the totals start empty in F and
  the end of F rebuilds them from the statuses
  ([EpochProcessorAltair.java L171–180](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/EpochProcessorAltair.java#L171-L180),
  [AbstractValidatorStatusFactory.java L84–93](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/AbstractValidatorStatusFactory.java#L84-L93)),
  which count F−1's participation flags carried by the upgrade
  ([fork.md L524–525](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L524-L525),
  [AbstractValidatorStatusFactory.java L155–160](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/AbstractValidatorStatusFactory.java#L155-L160));
  with the Gloas pattern the carried totals hold the same votes. Either way the end of F justifies F−1 on
  Heze's votes unless the previous-epoch totals come from F−1's empty set.

Size: the three-quantity port of two-totals plus core target totals, a core-only balance list for fork
choice and fast confirmation, and a single writer for the total: about 80 lines on top. Spec change: none
needed. Defining the entry budget from the total before effective-balance updates would remove the
second trap for Teku, but it is a protocol change and I do not propose it; a vector is the cheaper fix.

### 3. Tables sized by maximum effective balance

Teku has no table sized by the maximum effective balance; base rewards are computed per validator, so
nothing fails out of bounds as in Lighthouse. The cap enters at three sites:

- `getMaxEffectiveBalance` returns 2,048 ETH for compounding credentials
  ([MiscHelpersElectra.java L109–114](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/helpers/MiscHelpersElectra.java#L109-L114)),
  and effective-balance updates read it
  ([EpochProcessorElectra.java L142–145](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/statetransition/epoch/EpochProcessorElectra.java#L142-L145));
  the spec reads bytes 1–2 of 0x02 credentials ([spec L1228–1241](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1228-L1241)).
  Confirmed from trap 6.
- The balance-weighted selection uses `MAX_EFFECTIVE_BALANCE_ELECTRA` as its threshold
  ([MiscHelpersGloas.java L183–184](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/MiscHelpersGloas.java#L157-L190)),
  for proposers and the PTC; the spec uses 8,192 ETH ([L1086](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1083-L1088)). Confirmed
  from trap 6.
- **New: the partial-withdrawal predicate inlines the cap.** Electra's spec calls
  `get_max_effective_balance` there
  ([electra beacon-chain.md L699–713](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/electra/beacon-chain.md#L699-L713)); Teku writes the
  compounding cap out
  ([PredicatesElectra.java L62–72](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/helpers/PredicatesElectra.java#L62-L72)),
  while the sweep takes the amount from `getMaxEffectiveBalance`
  ([WithdrawalsHelpersCapella.java L134–142](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/capella/withdrawals/WithdrawalsHelpersCapella.java#L134-L142)).
  A port that overrides only `getMaxEffectiveBalance` gets two wrong answers: a validator at its stored
  cap above 2,048 ETH is never skimmed, and one with a stored cap of 8,192 ETH sitting at an effective
  balance of exactly 2,048 ETH with any excess gets a withdrawal of `balance − cap`, floored at zero:
  a zero-amount withdrawal the spec does not make, which moves the withdrawal index. The existing vector
  `test_merged_target_swept_to_stored_cap` catches the first case, so this one should not survive a port
  that runs the vectors.

Size: three overrides, about 15 lines. The selection's product, 8,192 ETH × 65,535 ≈ 5.4·10^17 gwei, fits
Teku's `UInt64`. Spec change: none.

### 4. Three epochs of attesting sets

A PQ state holds the sets of E−1, E and E+1, and the spec asserts on any other epoch
([spec L1340–1346](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1340-L1347)). Teku assumes any later state can serve an earlier
epoch's committees, and a state up to four epochs ahead:

- the accessor serves up to `MAX_SEED_LOOKAHEAD` epochs ahead and any epoch behind, from the records
  ([BeaconStateAccessors.java L112–131](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L112-L131)), and
  the committee guard rejects only states that are too old
  ([L367–373](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L367-L373));
- the selector validates an attestation against the head state whenever its voted block is an ancestor
  within the whole RANDAO history and the head's chain has the same decision root
  ([AttestationStateSelector.java L76–88](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/validation/AttestationStateSelector.java#L76-L88)). The spec
  IGNOREs a target two epochs before the head state's
  ([p2p-interface.md L830–833](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L827-L837)), which clock disparity admits. Teku turns
  a `StateTooOldException` from a committee read into IGNORE
  ([AttestationValidator.java L289–303](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/validation/AttestationValidator.java#L289-L303)); the port has
  to do the same for the accessor's assertion on every committee read in gossip;
- the committees API bounds the epoch above, not below
  ([ChainDataProvider.java L684–688](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/data/provider/src/main/java/tech/pegasys/teku/api/ChainDataProvider.java#L684-L688)).

Size: three sets of up to 8,192 indices are about 197 KB of state, one rewritten per epoch; Teku's
per-state active-index cache shrinks from the whole registry to 8,192 entries. About 30 lines. Spec
change: none.

### 5. Raw leanXMSS signatures in attestations and blocks

- **Types.** Every attestation exposes one BLS signature
  ([Attestation.java L61](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/operations/Attestation.java#L61)), `SingleAttestation`
  holds one ([SingleAttestation.java L25](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/operations/SingleAttestation.java#L25)), the
  pool stores one aggregate per entry
  ([PooledAttestation.java L23–28](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/PooledAttestation.java#L23-L28)), and signing roots
  are 32 bytes ([MiscHelpers.java L393–395](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/MiscHelpers.java#L393-L395)). PQ needs
  a byte list of 1,894-byte signatures, one per attester (Since [`f66bfa8c9`](https://github.com/ethlabs-org/consensus-specs/commit/f66bfa8c918d4c07161b2ca9a254647a3e400092), `XMSSSignatures` is a `ProgressiveList[XMSSSignature]`, one signature per attester in validator-index order, not a byte list; the wire bytes are the same and the hash tree root changes.)
  ([spec L557–565](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L557-L565), [L400](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L400)), and a 36-byte signing
  root ([L1022–1034](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1022-L1035)). This is the largest change.
- **Trap: block attestations are checked in committee order.** `getIndexedAttestation` builds the
  attesting indices in committee and bit order and does not sort them, by design
  ([AttestationUtil.java L109–125](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/util/AttestationUtil.java#L109-L125),
  [AttestationUtilElectra.java L70–85](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/util/AttestationUtilElectra.java#L70-L85)),
  and the verifier skips the sort check because "downstream consumers are order-agnostic"
  ([AttestationUtil.java L264–266](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/util/AttestationUtil.java#L252-L287)). For BLS that is
  true. The spec pairs the i-th signature with the i-th index in ascending order
  ([L1305–1327](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1305-L1328)). A port that slices the signature list over Teku's
  index list checks signatures against the wrong keys whenever committee order differs from index order,
  which committees, being shuffled, make the usual case for two or more attesters: it rejects honest
  blocks and accepts the committee-order encoding that `test_invalid_signatures_in_committee_order`
  rejects. The port sorts the indices first.
- **Building.** The pool aggregates with `BLS.aggregate`
  ([AggregateAttestationBuilder.java L68–76](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/AggregateAttestationBuilder.java#L68-L76)),
  and the validator indices it keeps for rewards are in inclusion order (L52, L61). The spec concatenates
  in index order ([validator.md L370–372](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L354-L382)). Block packing caps at
  `MAX_ATTESTATIONS_ELECTRA`, 8
  ([AggregatingAttestationPoolV2.java L389–394](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/AggregatingAttestationPoolV2.java#L384-L394)),
  where PQ allows 16 and a 1,024-signature budget shared with attester slashings
  ([spec L501–502](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L501-L502), [L2519](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2513-L2530)); the spec's
  own packing helper has the slashing gap filed in
  [the earlier finding](../findings/2026-12-11-block-attestations-ignore-slashing-signatures.md).
- **Rough sizes.** A full block carries 1,024 × 1,894 B ≈ 1.94 MB of signatures. Gossip carries about
  256 single attestations of 2,038 B a slot. At the 26.5 µs per verification client-traps measured for
  Teku's library (at an older signature size), that is about 7 ms a slot for gossip and 27 ms for a full
  block, on one core.

Spec change: none.

### 6. One attestation subnet, no aggregation

- **The Lighthouse import trap does not apply.** Teku validates and imports every gossip attestation it
  accepts into fork choice
  ([AttestationManager.java L149–155](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/AttestationManager.java#L149-L155),
  [L166–182](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/AttestationManager.java#L166-L182)) and into the pool
  ([L301–310](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/AttestationManager.java#L301-L310)), with no aggregation-duty gate
  ([BeaconChainController.java L2238–2239](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/services/beaconchain/src/main/java/tech/pegasys/teku/services/beaconchain/BeaconChainController.java#L2238-L2239)).
  What changes is the pool's job: it keeps single attestations and must stop aggregating them (§5).
- **The subnet count is fixed at genesis.** `Spec.getNetworkingConfig` returns the genesis config,
  "constant along forks" ([Spec.java L320–323](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/Spec.java#L320-L323)), and the attestation topics,
  the per-subnet topic weight and the scoring loop read it
  ([GossipTopics.java L104–106](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/networking/eth2/src/main/java/tech/pegasys/teku/networking/eth2/gossip/topics/GossipTopics.java#L96-L106),
  [ScoringConfig.java L222–228](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/networking/eth2/src/main/java/tech/pegasys/teku/networking/eth2/gossip/config/ScoringConfig.java#L222-L228),
  [GossipScoringConfigurator.java L288–329](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/networking/eth2/src/main/java/tech/pegasys/teku/networking/eth2/gossip/config/GossipScoringConfigurator.java#L288-L329)).
  PQ needs 1 from F and 64 before ([p2p-interface.md L59–65](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L55-L65)), so this
  becomes per milestone. The subnet of an attestation already reads the milestone's config
  ([BeaconStateUtil.java L182–190](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/util/BeaconStateUtil.java#L182-L190)).
- **Peer scoring.** The expected rate is the active count ÷ subnets ÷ slots
  ([GossipScoringConfigurator.java L292–293](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/networking/eth2/src/main/java/tech/pegasys/teku/networking/eth2/gossip/config/GossipScoringConfigurator.java#L288-L329)),
  the count taken through the accessor
  ([ActiveEth2P2PNetwork.java L250–272](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/networking/eth2/src/main/java/tech/pegasys/teku/networking/eth2/ActiveEth2P2PNetwork.java#L250-L272)).
  With the redefined accessor and one subnet it is 8,192 ÷ 1 ÷ 32 = 256 a slot, right. If a port keeps
  the accessor at all active validators (to protect proposers, §1) and moves the count to 1, the one
  topic expects about 31,250 a slot at 1,000,000 validators against at most 256 delivered, and the
  mesh-delivery penalty hits every peer, the case the networking record names for Teku. The count must
  come from the attesting set whatever the accessor does.
- **Aggregation goes at F.** The aggregate topic is added for every milestone from phase 0
  ([GossipForkSubscriptionsPhase0.java L157–160, L220](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/networking/eth2/src/main/java/tech/pegasys/teku/networking/eth2/gossip/forks/versions/GossipForkSubscriptionsPhase0.java#L157-L220))
  and the validator client schedules aggregation duties
  ([AbstractAttestationDutySchedulingStrategy.java L160–169](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/validator/client/src/main/java/tech/pegasys/teku/validator/client/AbstractAttestationDutySchedulingStrategy.java#L160-L169));
  Teku's per-milestone gossip subscriptions let a PQ class drop it with the sync committee, BLS change
  and exit topics ([p2p-interface.md L47–53](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L47-L53),
  [validator.md L652–657](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L652-L657)).
- **Committees from the voted block's branch, not the head.** The selector reads the voted block's chain
  (§1, §4), the spec the head state processed to the target epoch
  ([p2p-interface.md L827–837](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L827-L837)). They agree except when two branches differ
  in the set; that is trap 8 of client-traps, unchanged for Teku.

About 80 lines plus removing aggregation. Spec change: none.

### 7. Payload timeliness committee at 32

Trap 14 of client-traps covers Teku: one threshold, `PTC_SIZE / 2`, taken from the Gloas config
([SpecConfigGloas.java L71–77](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/config/SpecConfigGloas.java#L71-L77),
[ForkChoiceModelGloas.java L57–63](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/storage/src/main/java/tech/pegasys/teku/storage/protoarray/ForkChoiceModelGloas.java#L57-L63),
compared at
[L547–569](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/storage/src/main/java/tech/pegasys/teku/storage/protoarray/ForkChoiceModelGloas.java#L547-L569)),
over an unsized vote map
([PayloadTimelinessCommitteeVoteTracker.java L38–63](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/storage/src/main/java/tech/pegasys/teku/storage/protoarray/PayloadTimelinessCommitteeVoteTracker.java#L38-L63)).
Confirmed at this pin. Added here:

- **Teku's model dispatch gives the spec's rule nearly for free.** The factory builds one Gloas model and
  serves it for every slot from Gloas on
  ([ForkChoiceModelFactory.java L31–47](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/storage/src/main/java/tech/pegasys/teku/storage/protoarray/ForkChoiceModelFactory.java#L31-L47)),
  and fork choice picks the model by the slot of the block it judges
  ([ForkChoiceStrategy.java L86–92](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/storage/src/main/java/tech/pegasys/teku/storage/protoarray/ForkChoiceStrategy.java#L86-L92)).
  A second model built from the PQ config for slots from F judges F−1's votes at 256 of 512 and F's at
  16 of 32, which is what the spec does by list length
  ([fork-choice.md L482–496](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L482-L496), [L507–528](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L507-L528)). The
  margin, more yes than no votes by more than 12 of 32 (204 of 512), is the difference of the tracker's
  two counts by value. The PTC schemas are per milestone
  ([BeaconStateAccessorsGloas.java L223–226](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L202-L227)),
  so no type has to hold both sizes, unlike Lighthouse's `EthSpec` parameter.
- **No stale 512-member view at F.** Payload votes are checked against the voted block's own state
  ([PayloadAttestationMessageGossipValidator.java L156–160](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/payloadattestation/PayloadAttestationMessageGossipValidator.java#L156-L170)),
  which for an F block is upgraded, and `getPtc` falls back to computing only for non-Gloas states
  ([BeaconStateAccessorsGloas.java L262–266](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L234-L267)).
  Trap 3's stale view does not arise in this path.
- **Payload attestations leave blocks.** Block import feeds them to fork choice
  ([ForkChoice.java L976, L1378–1389](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/forkchoice/ForkChoice.java#L1378-L1389)); from F votes come
  only from the wire, for the current slot ([fork-choice.md L202–247](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L202-L247)).

About 40 lines. Spec change: the cut of stored vote lists proposed in trap 14 would let Teku keep one
model; with Teku's per-slot dispatch it is not needed.

### What a port does first

In order of blast radius: start the PQ state with empty caches (§1), override the committee decision
slot and the duty dependent root for F (§1), keep proposers on the records and stop matching pooled
attestations by seed (§1), sort indices before
slicing signatures (§5), then one writer for the total and the budget's read (§2), the totals and core
fork-choice balances (two-totals, §2), the subnet count and scoring (§6), the PTC model (§7) and the
MaxEB sites (§3). Client-traps' estimate for Teku, 6–10 weeks, still fits; this review moves no item
outside it.

## Not checked

- No Teku build or run; every result here is by reading. The two-totals record ran a Teku port; nothing
  here does.
- Teku's `pq-devnet-2` and `hegota-devnet-0` branches, the validator client beyond duties and
  aggregation (XMSS leaf records, keystores, slashing protection), and the REST API beyond committees.
- Database and storage migrations for the new state and block types, and Teku's storage dispatch by slot
  beyond trap 13 as located in §2.
- Fast confirmation beyond its score (§1); the spec's rule not to confirm across the upgrade was added at
  `7122a2a9d` and I did not trace it in Teku.
- Whether Teku's shared BLS public-key cache across state copies is right today for deposits that differ
  between branches; it is replaced at PQ in any case (§1).
