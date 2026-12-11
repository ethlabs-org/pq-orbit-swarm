---
kind: analysis
title: consensus-specs#5987 (consolidations and sweep thresholds in Heze's PQ registrations) ports onto pq-orbit in about 50 fork lines, but the fork must take the threshold as the stored cap from 32 ETH, settle every effective balance at the upgrade, and decide whether a threshold below the balance sweeps stake out at F
status: final
authors: fradamt:pq-5987
task: -
spec: ethlabs-org/consensus-specs@f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5976, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/findings/2026-12-11-low-registration-ptc-at-the-upgrade.md
updated: 2026-12-11
---

## Question

[ethereum/consensus-specs#5987](https://github.com/ethereum/consensus-specs/pull/5987) (head
`f787d1dd07fa63fec58191e849143a62370c101d`, open, not reviewed yet) replaces #5976. A Heze PQ registration now
carries a source key, a target key and a sweep threshold. What does it specify? What does it leave to the PQ fork?
What would porting it change in pq-orbit's merge, stored cap, core, upgrade draws and weak subjectivity?

## Method

- Read #5987's spec diff, its 33 new tests, and the public R&D discussion of 2026-12-10 and 2026-12-11.
- Prototype: ethlabs-org/consensus-specs `work/pq-5987-port-trial` at
  `ad48d6eac14b23732f334ac06defcfd2102f01a9`. It merges #5987 into `pq-orbit`
  `f7dcb5cba`, taking #5987's Heze in place of the #5976 entries. It ports the fork's merge to the new fields and
  widens `get_max_effective_balance` to [32, 8,192]. Run with `make test fork=heze` and `make test fork=pq`
  (minimal).
- Core share bound: stake per withdrawal address from the finalized mainnet state of 2026-12-09 (42.90M ETH, 29,018
  execution addresses). Every owner merges to 8,192, and the core takes the largest validators. Same-address packing
  (pq-orbit today) is compared with packing into any target (#5987 allows it).

## Result

**What #5987 specifies.**

- The request is 190 bytes: `source_address, source_pubkey, target_pubkey, pq_data, sweep_threshold (Uint16)`.
- Source = target is a plain registration. Otherwise it is a consolidation, valid only if the target's own registration with the same `pq_data` and `sweep_threshold` is already in the state, and if the source is not the target of a pending EL consolidation.
- An EL consolidation into a validator that registered a PQ consolidation is ignored.
- Heze already removes a validator's own registration when it exits, is slashed or consolidates away, and keeps consolidations into it.
- Nothing checks that source and target share a withdrawal address, the target's credential type, or the threshold's unit or range. The spec stores the threshold "without validating".
- The PQ fork is expected to apply a consolidation only if its target still holds that matching registration, and otherwise to treat the source as unregistered.

**Chains, loops and order.**

- A target must hold its own registration, and a validator holds one registration. So no chain or loop can reach the fork; A→B followed by B→C leaves A→B stale.
- Order matters only inside one payload, where the target must register before its sources.
- The prototype's fork does not depend on order: thresholds apply per validator, targets come from a map, and effective balances settle after every merge.

**Stake above the cap.**

- A target's effective balance stops at its threshold, at most 8,192, and the sweep withdraws the rest in one withdrawal. 100k merged into one validator sends 91.8k ETH out within a sweep cycle, with no exit churn, no withdrawability delay and no `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`.
- pq-orbit already does this above 8,192. With thresholds it reaches everything above 32.
- Weak subjectivity holds, provided the fork settles effective balances before it computes F's attesting sets and proposers: the swept stake never carries PQ weight, and `compute_weak_subjectivity_period` reads no churn the merge consumes.

**Stranding.**

- A target that changes its key or threshold, consolidates away, exits or is slashed leaves every source into it unregistered at F. Those sources are exited, with 2^14 epochs to withdraw.
- The target's owner can do this at any time, the last payload included. So can anyone with the target's BLS key, while signed voluntary exits remain.
- Cross-address merges hand the source's balance to the target's withdrawal address, as EIP-7251 does.

**Core share at full merging.**

| Core | Same-address packing | Any-target packing (bound) |
| ---: | ---: | ---: |
| 4,096 | 77.5% | 78.2% |
| 6,144 | 92.1% | 99.4% |
| 16,384 | 98.1% | 99.4% |

- Only entities that control several withdrawal addresses can use the gap, because a source's own address must send the registration.
- A threshold below 2,048 lowers a validator's weight at F, so thresholds can also take stake out of the core.

**Prototype.**

- `make lint` is clean. Heze: 1,548 passed, 0 failed.
- PQ: 1,340 passed, 0 failed, after 8 tests were adapted: 5 to the request format, 2 to the lower floor, 1 to the explicit threshold.
- Fork changes, about 50 Python lines rewritten, net zero: new `apply_sweep_threshold`, rewritten `get_consolidation_targets`, removed `settle_consolidation_target`, and a loop in `upgrade_to_pq` that holds every effective balance to its maximum.
- beacon-chain.md: one line, the floor of `get_max_effective_balance` moves from 2,048 to 32.

**Deployed contracts that break when credential bytes 1–2 change.**

At `pq-orbit` `55b1cd6c34f451bc3dd67c121ceb1e6bb2e34495`, the spec writes bytes 1–2 in one place only.
`settle_consolidation_target` stores 8,192 in a merge target that ends above 2,048 ETH. The target's own withdrawal
address must have registered the merge, so it happens only when the owner opts in. A deposit-chosen cap is whatever the
depositor put in its credentials, and the switch request writes only byte 0. With #5987's thresholds, every in-range
threshold other than the current maximum writes the bytes.

Several deployed contracts compare all 32 bytes against `0x01 ‖ 0¹¹ ‖ addr` or `0x02 ‖ 0¹¹ ‖ addr`, so a validator
whose bytes 1–2 become non-zero fails them:

| Contract or service | Check | Effect for a changed validator |
|---|---|---|
| Lido oracle ([lido_validators.py](https://github.com/lidofinance/lido-oracle/blob/7d772da0c5a05c284490a5e0962ae40b38d768ed/src/web3py/extensions/lido_validators.py#L478-L523)) | Exact match with the vault's `0x01` or `0x02` value | `FrontRunAttackError`: the report stops |
| Lido oracle, staking vaults ([staking_vaults.py](https://github.com/lidofinance/lido-oracle/blob/7d772da0c5a05c284490a5e0962ae40b38d768ed/src/services/staking_vaults.py#L149-L162)) | Exact match | Silently dropped from the vault's value |
| Lido ConsolidationGateway ([L203-206](https://github.com/lidofinance/core/blob/7f496389d66dd66cdb1c3bff7a13b092aa724729/contracts/0.8.25/consolidation/ConsolidationGateway.sol#L203-L206)) | Target proven against exact `0x02 ‖ 0¹¹ ‖ vault` | Reverts |
| Lido TopUpGateway ([CLValidatorVerifier](https://github.com/lidofinance/core/blob/7f496389d66dd66cdb1c3bff7a13b092aa724729/contracts/0.8.25/CLValidatorVerifier.sol#L44-L67)) | Proof with the module's full 32 bytes | Reverts |
| Lido PredepositGuarantee ([L842-857](https://github.com/lidofinance/core/blob/7f496389d66dd66cdb1c3bff7a13b092aa724729/contracts/0.8.25/vaults/predeposit_guarantee/PredepositGuarantee.sol#L842-L857)) | Version 1 or 2, zero bytes 1–11, vault address | Treated as invalid credentials |
| Lido CSM and curated verifiers, next version ([Verifier.sol](https://github.com/lidofinance/community-staking-module/blob/dabbc41173d724c892df5c944161bbaf3d4c349c/src/Verifier.sol#L319-L321)) | Exact match | Reverts. The CSM verifier deployed today checks only the address |
| EigenPod ([L465-470](https://github.com/Layr-Labs/eigenlayer-contracts/blob/29b57bf1010366d840b55213634efe72f66b6358/src/contracts/pods/EigenPod.sol#L465-L470)) | Exact match, once, at verification | A changed validator can never be verified. Verified ones keep working |
| Origin OETH CompoundingStakingStrategy ([L617-648](https://github.com/OriginProtocol/origin-dollar/blob/bde25becf3b772bb000a2f9366b43cb6135f2497/contracts/contracts/strategies/NativeStaking/CompoundingStakingStrategy.sol#L617-L648)) | Exact `0x02` match | Marked invalid and written off |
| Rocket Pool megapool manager ([L146-148](https://github.com/rocket-pool/rocketpool/blob/fef41a4f7cf99d7d66313c0ba04deb8ba2dabf88/contracts/contract/megapool/RocketMegapoolManager.sol#L146-L148)) | Exact `0x01` match | Reverts. Megapools are `0x01`, so they cannot be merge targets |

A Lido validator merged at the fork therefore stops Lido's oracle until it is upgraded. The proof-based checks must be
redeployed for the PQ fork anyway, because PQ's `Validator` adds `vrf_root` and an XMSS key, which moves
`withdrawal_credentials` and deepens the record's tree. Exact matches outside proofs, such as Lido's oracle, would
otherwise survive the fork.

Three remedies were weighed:

- A separate `Validator` field for the cap, which keeps the credentials unchanged at about 15 spec lines.
- Keeping the bytes and coordinating contract upgrades.
- Dropping the merge's raise to 8,192, which caps merged targets at 2,048 and so defeats the merge.

**Decided (owners, 2026-12-11): the cap stays in credential bytes 1–2.** A separate `Validator` field is rejected.
Owners that merge or choose a non-default cap must upgrade the contracts that check their credentials first.

## What it means for the spec

- **The cap stays in credential bytes 1–2 (decided).** Before an owner merges or registers a non-default threshold, every
  contract that compares its full credentials must accept non-zero bytes 1–2, as in the table above. Upstream, the
  same applies to EIP-8148, whose fork and deposit path write the default threshold into every `0x02` validator's
  credentials. Writing only non-default values, with zero meaning the default, keeps unchanged validators
  byte-identical.
- **The threshold is the stored cap.** It uses the same bytes 1–2 that EIP-8148 uses, so there is one field, with the floor at `MIN_ACTIVATION_BALANCE`.
  - It replaces the merge's raise to 8,192. The deposit-chosen cap stays, on the same range.
  - Credentials stay byte-identical when the threshold equals today's maximum or is out of range. A `0x01` validator switches to `0x02` only if it asked for more than 32.
- **The upgrade must settle every effective balance to its cap,** before `initialize_attesting_sets` and the proposer lookahead. Otherwise a validator that lowered its threshold keeps a 2,048 weight in F's and F+1's core while the sweep empties it, and Electra's `effective_balance == max` sweep test never fires.
  - The settle also removes the reason for the 2,048 floor: an effective balance can no longer sit above its stored cap.
- **The same-address and `0x02`-target checks at the fork must go,** or the fork exits sources that Heze accepted.
- **Open choice:** does a threshold below the effective balance sweep the excess at F (prototype), or is it raised to the effective balance, as EIP-8148 rules for normal operation?
- **Requests for #5987:**
  - check in Heze that the source's address matches the target's;
  - state the threshold's unit, range and the meaning of 0;
  - skip the proof of possession in EIP-8483 when source ≠ target, or one key signs leaf 0 once per source;
  - write down the fork-time rules above.
- More merge sources mean more empty seats in Heze's kept PTC window for F and F+1, which strengthens the case for redrawing it ([finding](../findings/2026-12-11-low-registration-ptc-at-the-upgrade.md)).

## Open questions

- Whether `0x01` validators switch to `0x02` at the fork upstream, and whether the deposit flow carries a custom threshold.
- The entity-level core share: the 7-point gap at 6,144 seats is a bound, not a forecast.
