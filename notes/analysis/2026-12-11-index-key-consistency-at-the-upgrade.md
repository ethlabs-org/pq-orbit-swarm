---
kind: analysis
title: One validator index can hold two keys across branches only until the upgrade is finalized; a finality filter with a fixed cutoff stops two usable keys and the fork-choice cliff, but clients still need keys read from the state until then
status: draft
authors: fradamt-agent:index-keys
task: -
spec: ethlabs-org/consensus-specs@a5e2fd1458939e784acf221a68774e9f31e30f55
links: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3, ethlabs-org/consensus-specs@895561cf369882efc5597d4683b96e71878a2b69, ethlabs-org/consensus-specs@cf754297dd9184bcb7eacfc8e3f7f86096aab3b7, ethlabs-org/consensus-specs@585ec6e07896fe0b1b9401cf8679db860221685a, notes/findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, ethlabs-org/consensus-specs:work/pq-finalized-registrations-trial@11d7866c2367965324887f91ea6cae4bb7eda3b5
updated: 2026-12-11
---

## Question

Clients rely on every branch giving a validator index the same public key, because validators are created only from
finalized deposits. Does the upgrade to PQ break that? If so, for how long, which client code depends on it, which
proofs assume it, and is it worth fixing by counting only finalized registrations at the upgrade?

## Method

- Read every rule in Heze and PQ at the SHA above that writes `Validator.pubkey`, a PQ registration, or a new
  validator index, and traced which of their inputs can be unfinalized.
- Ran a pyspec test on minimal Heze (F = 6, every block full of attestations). It compared the finalized epoch of
  the chain's state at the start of F with the state `get_checkpoint_state` builds for a pre-upgrade justified
  checkpoint J: J's block state advanced through empty slots to F.
- Prototyped two designs on `work/pq-finalized-registrations-trial`, in two commits on the SHA above, with fork tests
  and a mutant check for each rule. Then ran `make test fork=heze`, `make test fork=pq` (minimal) and `make lint`.
- Read Lighthouse, Prysm, Teku, Lodestar, Nimbus and Grandine at public commits (listed under Result) for: the
  pubkey cache, gossip blocks, attestations and slashings, block import, range sync and backfill, builder keys, the
  slasher, and the validator client. No client implements this upgrade, so client effects are inferred from code
  paths, not run.
- Read EthLib `work/fradamt/pq-ring` at `9a3ae25d4`, `PQ-FORK.md`.

## Result

**It breaks across the upgrade only.** The upgrade takes keys from the registrations in its starting state. Before
F, an unfinalized block on one branch can add a registration, overwrite its key, turn it into a consolidation entry,
or delete it. Heze deletes it on any exit, slashing or EL consolidation request. Only an overwrite gives one index
two usable keys. Every other event gives a usable key on one branch and the legacy key, which no one can sign with,
on the other. All branches agree again once a checkpoint at or after F is finalized, normally about two epochs after
F, and later if finality stalls before F.

**Nothing after the upgrade breaks it again.** `apply_pending_deposit` is the only rule that creates a validator. It
appends with no index reuse, and `process_pending_deposits` stops at the first deposit after the finalized slot, so
the k-th new index is the same on every branch that agrees on finality. Preregistrations only decide which requests
enter the queue, during block processing, and no rule rewrites an existing key. Any post-upgrade difference comes
from the upgrade's own. Builders differ already: since Gloas a builder is created when its deposit request is
processed and builder indices are reused, so builder keys have always depended on the branch.

**Clients.** Every client assumes an index's key never changes over time. Four of the six also assume it is the
same on every branch, through shared caches.

| Client | Validator key source | Depends on it |
| --- | --- | --- |
| Lighthouse [`2f46963ef2`](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/beacon_node/beacon_chain/src/validator_pubkey_cache.rs#L286-L311) | Global persisted cache that only appends, read before the state | Gossip, import and backfill; its comment says a finalized validator "has the same index and key on every chain" |
| Prysm [`500a96304f`](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/state/state-native/getters_validator.go#L167-L177) | Per state | Shared pubkey→index map, aggregate committee keys cached by seed, unknown-parent blocks rejected against the head |
| Teku [`d41be81a0c`](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/TransitionCaches.java#L262-L282) | Index→key cache shared across state copies, never invalidated | Import, unknown-parent blocks checked against the finalized state |
| Lodestar [`570157d30f`](https://github.com/ChainSafe/lodestar/blob/570157d30f4ec4e02a36bf2c8607c934fd8a3074/src/state_transition/cache/pubkey_cache.zig#L344-L445) | One process-wide cache that only appends; a different key fails | Every gossip and import path |
| Nimbus [`23307f3ef9`](https://github.com/status-im/nimbus-eth2/blob/23307f3ef9a35d096ea3e223c3036a2deb352e79/beacon_chain/beacon_chain_db.nim#L1312-L1349) | Global persisted table; states are stored without keys and refilled from it | Every path, and state reload from the database |
| Grandine [`d48d06f290`](https://github.com/grandinetech/grandine/blob/d48d06f290680e4c3b28b22876c7c7b5f3c7d104/helper_functions/src/accessors.rs#L201-L214) | Per state | Head-state fallback for gossip blocks; slashings checked on the head or justified state; backfill checks every block against the head |

The upgrade changes every index from a BLS key to an XMSS key, even on a single chain, and that alone needs the
deepest client changes: a cache that keeps returning BLS keys, and backfill with one key per index. Validator clients
key slashing protection by pubkey, so an operator who changed its key before F can sign one duty under two keys on
two branches without the protection stopping it. Nobody can slash it, because evidence is checked against one
state's key. Once F is finalized, a shared table of XMSS keys is safe again, provided it is rebuilt once at F and
pre-F history keeps its BLS keys in a separate store.

**EthLib.** Six direct accountable-safety theorems carry `PqInSharedPrefix`, "the upgrade lies in the shared prefix"
(the owners accepted this, see the linked finding). `HezeKeyControl.heze_keys_split` shows the premise is needed
today.

**Designs.**

| | Today | Finality filter | Filter with cutoff | Heze cutoff only |
| --- | --- | --- | --- | --- |
| Rule | Every registration in the starting state | Registration slot ≤ start of the finalized epoch | Slot ≤ start of `min(finalized epoch, PQ_REGISTRATION_CUTOFF_EPOCH)` | Heze ignores requests from epoch C on |
| Heze change | None | `slot: Slot` in `ValidatorPQRegistration`, set on append and overwrite | Same | A config value and one line |
| Spec Python | 0 | +3 Heze, +3 fork | +3 Heze, +4 fork, one config value | +2 Heze |
| One index, two usable keys | Any split before F | Only in conflicts that straddle the upgrade (below) | Same | A stall that spans C |
| Fork choice's late-registration cliff while J < F | Registrations after J's block | Same size, two epochs earlier | None while J − 2 ≥ C | None while J ≥ C |
| A late overwrite | Takes effect | Exits the validator | Exits the validator | Ignored, the old key stays |

- **What the filter guarantees.** A usable key on a branch is the last write that the branch's starting state has
  finalized. Take two branches whose pre-upgrade finalized checkpoints both lie in their shared prefix. Wherever both
  hold a usable key at an index, it is the same key, because a write after the split is unfinalized on its own branch.
  So EthLib could weaken `PqInSharedPrefix` to "each branch's pre-upgrade finalized checkpoint is in the shared
  prefix". A conflict outside that has a branch without the other's pre-upgrade finalized checkpoint, so it also
  conflicts with a checkpoint finalized under BLS. Such a straddling pair has no accountable stake under any
  registration rule, as accountable-safety-under-rotation notes for conflicts rooted before the upgrade. With the
  cutoff, two branches that have both finalized C apply identical lists, up to deletions by exits.
- **The cliff, by run.** At the start of F the chain had finalized F−2. For J = F−1, J's state advanced to F had
  finalized only F−3. For J = F−2 it had finalized F−4. Today fork choice misses registrations made after J's block.
  With the plain filter it misses those the chain has finalized but J's advanced state has not, which is just as
  many. The cutoff removes the cliff once C ≤ J − 2.
- **Exits still differ under every design**, because Heze deletes the registration. So clients must read keys from
  the state, or from caches keyed by the state, until F is finalized, whatever the rule. A shared cache would accept
  slashing evidence for an index that holds the legacy key on that branch, which the spec rejects: a split.
- **Gossip.** `validate_beacon_block_gossip` checks the proposer signature against the head state, as upstream does.
  With the filter, a proposer that registered or changed its key on its own branch is exited there, so that case
  closes. An exit or key change on the head's branch is still rejected. Checking the signature against the
  `parent_state` that the proposer check already advances to `block.slot` closes every case, with no extra state
  work at the upgrade: the proposer check already needs that state, because the upgrade recomputes the proposer
  lookahead. Not prototyped; PQ has no `beacon_block` gossip test.
- **`get_head_state` stays** under every design. The head state at the first slot of F is a Heze state with BLS keys
  and the Heze fork version.
- **Reading the registration from the Heze head instead.** While the head is a Heze block, gossip could look up the
  proposer's or slashed validator's registration in the head state rather than advancing it to F. Finality gating
  makes this possible only with the cutoff. The head state sits before the last pre-upgrade epoch processing, which
  can still advance finality (F−3 in the head, F−2 at the upgrade, by run), so under the plain filter the head cannot
  tell which registrations count. With the cutoff, once the head has finalized C the rule is fixed and every counting
  registration is in the head. It is still not simpler. The domain is easy (`compute_domain` with `PQ_FORK_VERSION`),
  and reading Heze types is not new, since `fork.md` already does. But the read must copy part of the upgrade:
  the filter, consolidation entries, the legacy-key filter, and the last pre-upgrade epoch's ejections. Heze's
  `initiate_validator_exit` deletes an ejected validator's registration, so the upgrade gives it the legacy key while
  the head still holds the registration (by run on minimal). For slashing gossip it must also copy slashability after
  the merge. Any mismatch with `compute_validators` becomes a gossip rejection or slashing evidence that block
  processing refuses. It saves no state work for blocks either: the first PQ block's parent is the head, and the
  proposer check already advances that parent across the upgrade. Keep `get_head_state`.
- **consensus-specs #5987.** Filter first, then match targets. A target that changes its key or threshold after the
  cutoff is exited, and every source that consolidates into it is stranded and exited. Today the sources are
  stranded but the target keeps its new key.
- **Prototype.** Each rule has a fork test that fails without it: the boundary slot, the cutoff, consolidations, and
  two branches that agree on finality and end with identical keys except one legacy key. At `11d7866c2`, Heze
  1,531 and PQ 1,344 passed, 0 failed (minimal). The slot stamp matches the deposit gate exactly and keeps test
  states at slot 0 valid.

## What it means for the spec

- **The plain finality filter landed** on `pq-orbit` at [`895561cf3`](https://github.com/ethlabs-org/consensus-specs/commit/895561cf369882efc5597d4683b96e71878a2b69) ([`585ec6e07`](https://github.com/ethlabs-org/consensus-specs/commit/585ec6e07896fe0b1b9401cf8679db860221685a), [`cf754297d`](https://github.com/ethlabs-org/consensus-specs/commit/cf754297dd9184bcb7eacfc8e3f7f86096aab3b7), tests in [`895561cf3`](https://github.com/ethlabs-org/consensus-specs/commit/895561cf369882efc5597d4683b96e71878a2b69)), approved by
  fradamt, without the cutoff. This is the table's "Finality filter" column, with a slot as prototyped: Heze's
  `ValidatorPQRegistration` records `slot`, written on append and on overwrite, and `remove_unfinalized_registrations`
  keeps a registration only if its slot is at or before the finalized slot of the state being upgraded, as pending
  deposits do. [`585ec6e07`](https://github.com/ethlabs-org/consensus-specs/commit/585ec6e07896fe0b1b9401cf8679db860221685a) first stamped an epoch; an epoch cannot count a genesis state's registrations, which are
  finalized, so 54 pq fork, transition and upgrade tests failed with it, and [`cf754297d`](https://github.com/ethlabs-org/consensus-specs/commit/cf754297dd9184bcb7eacfc8e3f7f86096aab3b7) switched to the slot. On mainnet
  the two differ only for a registration in the finalized checkpoint's own slot. A validator whose latest registration is not finalized counts as unregistered and
  is exited at the upgrade, even if an earlier version of it was finalized. Consolidation entries are filtered the same
  way, before `merge_consolidation_registrations`. The linked finding is now `fixed`.
- **The cutoff was not chosen** and stays a possible follow-up. It would remove fork choice's late-registration cliff
  while J < F and make keys identical whenever both branches finalized C, at the cost of one config value
  (`PQ_REGISTRATION_CUTOFF_EPOCH`) and a fixed staker deadline. Without it, the cliff stays as the table's "Finality
  filter" column describes.
- Unchanged by the landing: clients must read keys from the state until F is finalized; the gossip edge case closes
  fully only by checking the block signature against the parent state; and `get_head_state` stays.
- Independently: check gossip block signatures against the parent state, and state in `validator.md` that keys come
  from the state until a checkpoint at or after F is finalized.
- Upstream `pq` has the same registrations and the same head-state gossip check, so both points apply there too.

## Open questions

- Open with the owners: an identical resubmission at a later slot currently restamps the registration, which exits a
  validator whose key was already finalized if the resubmission is not finalized by the upgrade. Whether a resubmission
  of the same bytes should keep the earlier slot is undecided.
- Whether to add the cutoff later. The cliff needs C ≤ F−4 to cover J = F−2; something like F−8 also absorbs a short
  stall.
- Whether upstream Heze would add the `slot` field alongside #5987's fields.
- Whether EthLib's PQ fast-confirmation registry-transport bound ("two branches can admit different keys at the same
  index") still describes pq-orbit, where new indices are gated by finality.
