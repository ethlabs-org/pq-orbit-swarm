---
kind: analysis
title: Registration chains can survive until the upgrade, but only exact one-hop matches transfer balances and the recipient need not be active
status: final
authors: fradamt:pq-5987
task: -
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5976, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/findings/2026-12-11-low-registration-ptc-at-the-upgrade.md
updated: 2026-12-12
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

**Draft behaviour: stored chains, applied stars.**

I compared [#5987](https://github.com/potuz/consensus-specs/blob/f787d1dd07fa63fec58191e849143a62370c101d/specs/heze/beacon-chain.md),
[#5989](https://github.com/potuz/consensus-specs/blob/b9bcbcc1829e2e674492847542f7e61049f62678/specs/_features/pq/fork.md)
and the [combined draft](https://github.com/ethlabs-org/consensus-specs/tree/05eaf56ecde3e42010e1331a101acd3481f97f50/specs).
The [fork design](2026-12-11-registration-consolidations-fork-design.md) proposes different rules.

1. Register B and C for themselves, then A→B and B→C. Both arrows persist until F. Only B→C applies. In reverse order A→B fails and A keeps any earlier record. Order matters within and across payloads.
2. Each outgoing row required a self target when written. A surviving outgoing row on that target must have been written strictly later. Write order increases along any stored chain, including within one slot. A cycle cannot close. Swap-and-pop changes list positions, not that argument.
3. A valid self request or redirect by A replaces A→B. An invalid replacement leaves it intact. If B changes only its VRF root, or changes 0 to 2,048 even with the same decoded cap, A→B goes stale. Restoring B's original tuple revives A→B without another request from A.
4. The integration drops validator rows last written after the first slot of the finalized checkpoint epoch. It does not roll back overwrites. With B self one slot before the cutoff and A→B at it, an identical A retry one slot later drops A alone. An identical B retry instead leaves neither registered at F. Raw #5989 has no such filter.
5. Match against surviving self rows excluding keys derived from any validator's legacy key. Require the exact target index, all 72 bytes and the raw threshold. Sources and recipients are disjoint. Each source contributes its entire balance exactly once and ends at zero with exit and withdrawability at F. Recipient sums are independent of list order and conserve validator balances assuming representable sums.

**Accounting checks on both drafts.** I ran the Markdown functions on plain records with stub keys and integer arithmetic. Starting empty, close three indices under every source/target request with a distinct fixed tuple per target and under row removal. This abstracts away exit eligibility. Across 50 graph shapes and 154 row permutations, balances agreed with grouping original balances by direct surviving self target, retaining unmatched balances in place. These are bounded checks, not full transitions.

- Two active sources with 33 and 50 ETH entering an inactive 1 ETH target leave 84 ETH there and no active candidate in that group. If these are the only validators, `get_attesting_candidates` returns an empty list and the proposer sampler rejects it. A registered key alone is insufficient.
- A with 33 joining B with 40 and 7 pending for A leaves 73 at B. The pending credit later goes to A under its derived key. A's pending partial lapses when reached. An ordinary pending consolidation is different: two due rows X→Y, Y→Z with balances and effective balances 33/40/50 leave 0/33/90. Y can forward only 40 before the effective balance update. Do not flatten the queue.
- At threshold 73, 74 ETH keeps cap 73, while 74 ETH plus one Gwei raises it to 74. At 100,000 the ceiling is 8,192. The draft recomputes target weight, clamps self-only weight and leaves unregistered weight unchanged. A stale cap of 64 on an unregistered validator with balance and effective balance 2,048 does not immediately release 1,984: automatic partial withdrawal requires equality. A later balance change that triggers hysteresis can restore equality.

**Recommendations.** Check active survivors after filtering and merging. Distinguish stale from cancelled requests in operator tools. Following a changed target as proposed in the fork design relaxes the source's exact authorization, particularly across withdrawal addresses.

### First sweep: signed transition checks

For 4,000 ETH merged with an explicit 2,048 request, the draft retains 4,000. Honouring the request exactly releases
1,952 at the first sweep. Preserving default credential bytes is a separate choice. Neither change is approved.

Run [sweep.py](2026-12-11-registration-consolidations-5987/sweep.py) with the combined draft at
`05eaf56ecde3e42010e1331a101acd3481f97f50`: `uv sync --frozen --extra test`, then
`.venv/bin/python -m pysetup.generate_specs --all-forks` and `.venv/bin/python PATH_TO/sweep.py` from that checkout.
The 21 minimal-preset scenarios ran 102 signed block transitions with state-root and signed envelope verification
using the test engine. The harness calls Heze admission directly, seeds queues including synthetic due partials,
processes slots, upgrades the SSZ state and replays blocks. Two cases include the signed last Heze block. These
checks do not execute pool contracts, establish queue admission histories or estimate mainnet sweep times.

**Draft.** A 2,048 target takes 1,945 plus 7 credited on the source by the last Heze epoch. The 16-deposit limit
leaves another 7 for the source and 11 for the target pending. An empty parent defers the sweep. After the first
full-parent sweep, the cursor comes back after the next epoch credits the two pending deposits. A split-address
control confirms that the later 7 goes to the source address even though the earlier 7 moved with its balance.

| Request, ETH | Stored cap | First target payout | Next target / source payouts | Retained |
|---|---:|---:|---:|---:|
| 2,048 | 4,000 | 0 | 11 / 7 | 4,000 |
| 3,998 | 4,000 | 0 | 11 / 7 | 4,000 |
| 3,999 | 3,999 | 1 | 11 / 7 | 3,999 |
| 4,001 | 4,001 | 0 | 10 / 7 | 4,001 |

The strict one-increment comparison makes payouts non-monotone in the request. With a signed last Heze block,
sync penalties left 3,999.999579822 instead of 4,000. Requesting 2,048 then stored 3,999 and paid 0.999579822.
Separately, starting at 4,000 with cap 4,001, a late 1.25 top-up left 0.25 above cap unswept. One more Gwei
triggered the effective-balance update and a 250,000,001 Gwei withdrawal. The sweep requires effective balance equal
to the cap, not just actual balance above it.

**Alternatives and cost over the draft.** The exact experiment uses 32–8,192 as requested, retaining draft fallback
and raising for zero or invalid requests. It keeps matching and queue order unchanged.

- At 4,000, exact 32 releases 3,968 without exit churn. Exact 8,192 releases nothing from the target and retains the
  later 11. For 49 sources plus a target of 2,000 each and an early 7, the draft already releases 91,815. Exact
  2,048 releases 97,959. The incremental payout is 6,144. The bigger policy change is access to rapid liquidity
  even below 8,192, at the cost of the same amount of effective stake in these active groups.
- With both 10 ETH partials due, only the target's pays. Draft: 10 now, 1 and 7 later. Exact 2,048: 10 and 1,942
  to the same target now, 11 and 7 later. Delay the first visit until deposits settle without partials and exact pays
  1,963 and 7 together. Count each withdrawal index once. For common ownership the 4,018 total is retained balance
  plus pending credits plus withdrawals in transit or received. The merge is internal, the payout is not yield, and a
  pending partial is not an additional asset. For split ownership reconcile the transfer and late credit separately.
- The four combinations of raising or exact caps and rewriting or preserving canonical defaults isolate credential
  compatibility. Only exact plus preservation leaves this merged 2,048 target byte-identical. Preservation alone
  helps unchanged self registrations but cannot encode 4,000 in canonical 0x02 credentials. A full-byte filter
  can omit the retained balance even when payout routing is correct. Preserving 0x01 at 32 also keeps a later
  compounding switch valid, whereas converting to 0x02 at 32 rejects that switch. Decide this separately from
  encoding the unchanged 0x02 default as zero. Neither experiment restores arbitrary nonzero padding.

### A self-only 0x01 switch adds 352 ETH of weight in one frozen snapshot

**Observed balances.** Mainnet Fulu [finalized slot 15,851,776](https://ethereum-beacon-api.publicnode.com/eth/v1/beacon/headers/15851776),
2026-12-12 03:15:35 UTC, reported state root `0xcc6d10d193c44ff748eba1cade2b5952811591d0a37d1c6c4d75b09d1febace3`.
The checkpoint SSZ SHA-256 was `2c78b9ba2edba6e331817c5fa1516ffef69d25b714d286ab0e11304e900954ff`.
Join balances by index and keep active, unslashed 0x01 validators with no exit initiated. None of the 3,690
pending deposits matched their keys. Positive differences only, summed in Gwei:

| Measure | Count | ETH |
|---|---:|---:|
| Gross balance above effective balance | 640,457 examined | 4,983.868227282 |
| Above 32, the Electra switch queue basis | 638,287 | 4,663.157809611 |
| Of that, immediately skim-eligible at draft default | 638,207 | 4,285.487800300 |
| Of that queue basis, effective balance below 32 | 28 | 2.291612232 |
| Of that queue basis, above the upward hysteresis boundary | 52 | 375.378397079 |

**Hypothetical registration choices.** Freeze balances, assume all self-register, no merges, and measure only
effective balance above 32. The [draft](https://github.com/ethlabs-org/consensus-specs/blob/50179bbb971ab0f6ccce2b183d5e5ce2b137d584/specs/_features/pq/fork.md)
adds zero at F. Raising the cap takes more than 1 ETH of excess; raising weight requires more than 1.25 ETH
above effective balance, then rounds down to whole ETH and clamps to the cap. The 52 cases all had 32 effective
and nonintegral balances above 35. They give 352 ETH at the next update, across nine withdrawal addresses. No
registrations from those 52 give zero. This is neither a turnout estimate nor an upper bound for other fork dates.

| Request | Draft increase, ETH | [Unapproved alternative](https://github.com/ethlabs-org/consensus-specs/blob/7095b239b8f6e4e241370bf7ea9c24aeb72bfa53/specs/_features/pq/fork.md) | Exact valid threshold with draft fallback |
|---|---:|---:|---:|
| 0 | 352 | 0 | 352 |
| 32 | 352 | 0 | 0 |
| 33 | 352 | 52 | 52 |
| 34 | 352 | 104 | 104 |
| 40 | 352 | 322 | 322 |
| 64 | 352 | 346 | 346 |
| 2,048 or 8,192 | 352 | 352 | 352 |

The alternative keeps default 0x01 and raises against effective balance. Merely preserving bytes where the draft
leaves the cap unchanged does not prevent the bump. Before the update the 52 are ineligible for automatic skimming
because effective balance is below the draft cap, even if visited. After it, 23.378397079 ETH can skim at default.
The cursor at 2,193,281 encounters 512 eligible small skims within 1,612 positions, before any of the 52. This
alone fills 32 payloads at 16 each. A sweep before the fork can change the input. Later deposits are separate.

**Baseline and tradeoff.** The same owners can switch earlier under Electra, but the excess waits in pending
deposits and consumes activation churn. They can reach the same weight if processed in time. The draft saves that
wait without creating value or requiring a merge. A churn-free merge can also count excess but gives up an index
and depends on a suitable target. The measured difference is a churn-accounting exception. Queuing all positive
balances at F instead would take at least 39,893 epochs (177 days) at 16 deposits per epoch, even without competing
entries. This is the cost of a simultaneous queue, not a forecast of normal switch traffic. Keeping 0x01 by
default avoids both the default gain and that queue; explicit higher caps still need a separate policy.

**Replay.** [The 52 pairs](2026-12-11-registration-consolidations-5987/upward.csv) are sorted effective and actual
balances in Gwei. Run [replay_excess.py](2026-12-11-registration-consolidations-5987/replay_excess.py) with the draft
environment above. For the alternative, generate its PQ module with `--fork pq --out-dir ../recommended`, put its
parent on `PYTHONPATH` and pass `recommended`. Both use the same Heze self-registration handler, minimal SSZ
states, 12 controls and a blockless upgrade epoch. The exact column is calculated separately. The pairs reproduce
the upward cases, not the population scan.

### Stake above the cap in the original prototype, not #5989

- A target's effective balance stops at its threshold, at most 8,192, and the sweep withdraws the rest in one withdrawal. 100k merged into one validator sends 91.8k ETH out within a sweep cycle, with no exit churn, no withdrawability delay and no `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`.
- pq-orbit already does this above 8,192. With thresholds it reaches everything above 32.
- Weak subjectivity holds, provided the fork settles effective balances before it computes F's attesting sets and proposers: the swept stake never carries PQ weight, and `compute_weak_subjectivity_period` reads no churn the merge consumes.

**Stranding.**

- Sources still stale at F exit as unregistered. A target that exits, is slashed or consolidates away loses its own row.
- A last Heze block can still remove a registration through an exit. A Heze payload first processed by a PQ child cannot change registrations.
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
