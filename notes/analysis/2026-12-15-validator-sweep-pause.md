---
kind: analysis
title: A 14-day validator sweep pause can outlast Rocket Pool's withdrawal search on restart, while Lido counts unswept ETH
status: final
authors: fradamt:sweep-pause
task: -
spec: ethlabs-org/consensus-specs@eda0e51e7ff0411b57e2947a285225c4f5ad059a
links: notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-12-staking-contract-compatibility.md
updated: 2026-12-15
---

## Question

What would liquid staking protocols and their users notice if automatic validator withdrawals stopped globally for 14 days after Izar, then resumed at normal capacity? This is a hypothetical, not a feature of the pinned spec.

## Method

Omit only the [last withdrawal source](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/specs/gloas/beacon-chain.md#L1989-L2017). Keep exits, rewards, builder payments and builder sweeps, queued partial withdrawals, finality and reports working. Hold keys, credentials, proofs, caps and exit volumes fixed. Trace public implementations at the revisions below from exit to eligibility, payment, accounting and claim. These are source checks and slot arithmetic, not a deployment inventory or live liquidity forecast.

## Result

**The concrete restart risk is a stale rETH rate.** A long exit queue delays eligibility while older withdrawals keep arriving. A sweep pause cuts that stream, including for validators already eligible, and runs down a clock that starts *at* eligibility. [Lido's A41 case](https://blog.lido.fi/exiting-7k-validators-a-case-study-in-optimizing-ethereum-validator-exits/) illustrates the distinction: its planning inputs included a 19-day exit queue and a separate 8.5-day sweep cycle.

### Rocket Pool has two different stops

1. A notified exit blocks [reward distribution for that megapool](https://github.com/rocket-pool/rocketpool/blob/8077be7ade12e0d6fe01207790bb0a344cae5ffc/contracts/contract/megapool/RocketMegapoolDelegate.sol#L434-L451) until all pending exits [settle by proof](https://github.com/rocket-pool/rocketpool/blob/8077be7ade12e0d6fe01207790bb0a344cae5ffc/contracts/contract/megapool/RocketMegapoolDelegate.sol#L649-L716). Keep [notifying on time](https://github.com/rocket-pool/rocketpool/blob/8077be7ade12e0d6fe01207790bb0a344cae5ffc/contracts/contract/megapool/RocketMegapoolDelegate.sol#L589-L643): the late fine is relative to `withdrawableEpoch`. Other callers must wait to submit `notifyFinalBalance`. Their wait starts in the [actual withdrawal epoch](https://github.com/rocket-pool/rocketpool/blob/8077be7ade12e0d6fe01207790bb0a344cae5ffc/contracts/contract/util/BeaconStateVerifier.sol#L143-L153), unlike the earlier [RPIP-72 wording](https://rpips.rocketpool.net/RPIPs/RPIP-72#permissionless-capital-distribution). The owner's claim does not expire.
2. Smartnode v1.25.4 [counts a nonzero exiting balance](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/rocketpool/watchtower/submit-network-balances.go#L599-L635). **Once paid**, if still marked exiting with zero beacon balance at the report snapshot, the watchtower must find the withdrawal. It scans from the first slot of the withdrawable epoch through [offset 144,000](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/shared/services/megapools.go#L46) [inclusive](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/shared/services/megapools.go#L1562-L1617). One miss [fails the calculation](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/rocketpool/watchtower/submit-network-balances.go#L496-L535) and [skips submission](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/rocketpool/watchtower/submit-network-balances.go#L275-L280). If enough reporters share it, the [exchange rate](https://github.com/rocket-pool/rocketpool/blob/fef41a4f7cf99d7d66313c0ba04deb8ba2dabf88/contracts/contract/token/RocketTokenRETH.sol#L39-L75) stays at the previous report. This path is specific to megapools.

Subtract 14 × 86,400 / seconds per slot from 144,000 for a validator eligible exactly at the pause. Assume correct slot-to-time conversion and an unchanged search cap. The [10-second proposal](https://github.com/ethereum/EIPs/blob/92808c5065daa5690cd46c1e6973bd30e8ae6be2/EIPS/eip-8198.md) is a sensitivity, not a prediction.

| Slot duration | Pause in slots | Remaining through last searchable offset | First missed offset from restart |
|---|---:|---:|---:|
| 12 seconds | 100,800 | 43,200 (6 days) | 43,201 |
| 10 seconds | 120,960 | 23,040 (2 days 16 hours) | 23,041 |

Include any time already eligible before the pause; subtract overlap lost to later eligibility. At ten seconds, 14 days plus three days is 146,880 slots. The pause alone fits, but that example does not. Even within range the finder reads blocks sequentially per validator. The [automatic proof](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/rocketpool/node/notify-final-balance.go#L185-L199) uses the [same search](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/shared/services/megapools.go#L1267-L1276). Waiting longer cannot bring an out-of-range payment into range. Index actual withdrawal slots or widen both searches. Operators can [supply the slot](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/rocketpool-cli/megapool/notify-final-balance.go#L288-L332) and submit the proof. [Later snapshots](https://github.com/rocket-pool/smartnode/blob/def7c0b753640572dbcb0d08d65e89f2c172d7ea/rocketpool/watchtower/utils/utils.go#L102-L124) skip settled validators.

### Lido can report without new cash

The oracle [matches used keys](https://github.com/lidofinance/lido-oracle/blob/7d772da0c5a05c284490a5e0962ae40b38d768ed/src/web3py/extensions/lido_validators.py#L573-L594) and [sums actual balances](https://github.com/lidofinance/lido-oracle/blob/7d772da0c5a05c284490a5e0962ae40b38d768ed/src/modules/oracles/accounting/accounting.py#L245-L252), including unswept ETH. On restart [vault inflows offset the consensus balance drop](https://github.com/lidofinance/core/blob/7f496389d66dd66cdb1c3bff7a13b092aa724729/contracts/0.8.9/sanity_checks/OracleReportSanityChecker.sol#L684-L715). [Exit counts](https://github.com/lidofinance/lido-oracle/blob/7d772da0c5a05c284490a5e0962ae40b38d768ed/src/utils/validator_state.py#L32-L38) already moved at exit. A matched transfer is neither two weeks of new income nor a batch of new exits. No pause-only reason emerged to stop stETH rebases or enter [bunker mode](https://docs.lido.fi/guides/oracle-spec/accounting-oracle/#bunker-mode).

The [exit forecast](https://github.com/lidofinance/lido-oracle/blob/7d772da0c5a05c284490a5e0962ae40b38d768ed/src/modules/oracles/ejector/ejector.py#L244-L300) can count principal too early. [Finalization](https://github.com/lidofinance/lido-oracle/blob/7d772da0c5a05c284490a5e0962ae40b38d768ed/src/services/withdrawal.py#L35-L76) spends vault ETH and reserves. Unfunded FIFO requests wait; [funded claims](https://github.com/lidofinance/core/blob/7f496389d66dd66cdb1c3bff7a13b092aa724729/contracts/0.8.9/WithdrawalQueueBase.sol#L460-L482) remain callable. The [core gateway](https://github.com/lidofinance/core/blob/7f496389d66dd66cdb1c3bff7a13b092aa724729/contracts/0.8.9/TriggerableWithdrawalsGateway.sol#L165-L190) only requests full exits. [CSM withdrawal proofs](https://github.com/lidofinance/community-staking-module/blob/dabbc41173d724c892df5c944161bbaf3d4c349c/src/Verifier.sol#L311-L345) wait; the [curated verifier](https://github.com/lidofinance/community-staking-module/blob/dabbc41173d724c892df5c944161bbaf3d4c349c/src/CuratedVerifier.sol#L140-L186) can mark regular exits withdrawn at eligibility. That signal does not mean cash arrived.

### Other queues can run short of ETH

- [Ether.fi](https://github.com/etherfi-protocol/smart-contracts/blob/15ff96d4d5e8e6a19a472cd40a7bcb858c9e7a88/src/oracle/EtherFiAdmin.sol#L571-L586) limits finalization by liquidity and report caps. Its [100,800-block wait](https://github.com/etherfi-protocol/smart-contracts/blob/15ff96d4d5e8e6a19a472cd40a7bcb858c9e7a88/src/staking/EtherFiNode.sol#L215-L235) is a minimum on a separate restaking queue. ETH completion can revert until the [pod](https://github.com/Layr-Labs/eigenlayer-contracts/blob/29b57bf1010366d840b55213634efe72f66b6358/src/contracts/pods/EigenPod.sol#L390-L401) has enough checkpointed ETH. [StakeWise](https://github.com/stakewise/v3-core/blob/513fa34fe17e001c0c20e33d3e99feffb01d5d09/contracts/vaults/modules/VaultState.sol#L218-L264), [Stader](https://github.com/stader-labs/ethx/blob/9d4a9211431d6c0cdf014bd64d3718cba4ce96ab/contracts/UserWithdrawalManager.sol#L137-L176) and [Origin](https://github.com/OriginProtocol/origin-dollar/blob/4eac948b1f3f2de65097c2b8f7b5bdbfc1fe8c2f/contracts/contracts/vault/VaultCore.sol#L312-L331) also need available ETH. No 14-day forfeiture surfaced in these paths.
- [Origin's Lido adapter](https://github.com/OriginProtocol/arm-oeth/blob/5932a553136388e4e21061ea18fb2bfb75aee11a/src/contracts/adapters/AbstractLidoAssetAdapter.sol#L98-L143) needs finalized requests. So does [Lido's Rage Quit extension](https://github.com/lidofinance/dual-governance/blob/ba9dfc9213ec888993937a699e2a587a0082720f/contracts/Escrow.sol#L493-L520) if in use. Aave's [wstETH](https://github.com/bgd-labs/aave-capo/blob/d1d6a2fb30377c1aaafa77ee91bbb548d98633b5/src/contracts/lst-adapters/WstETHPriceCapAdapter.sol#L34-L38) and [rETH](https://github.com/bgd-labs/aave-capo/blob/d1d6a2fb30377c1aaafa77ee91bbb548d98633b5/src/contracts/lst-adapters/RETHPriceCapAdapter.sol#L34-L38) adapters read token ratios. A stale input or market discount can matter; the adapters do not time the sweep.

## What it means for the spec

Budget the pause **plus** the return of the [index scan](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/specs/electra/beacon-chain.md#L1426-L1472). The [16 entries per payload](https://github.com/ethlabs-org/consensus-specs/blob/eda0e51e7ff0411b57e2947a285225c4f5ad059a/presets/mainnet/capella.yaml) are shared. Accumulated excess pays as one balance difference per eligible validator. No new exit is needed. Publish timing, test the search boundary, pre-fund redemptions, adjust forecasts and keep proof and claim services running. Restart restores the scan, not instant settlement.

## Open questions

Check the slot schedule, eligible set, cursor, earlier withdrawals per payload, operator software and buffer runway near activation. Private oracle policies and exchange inventories are unknown. No claim here that the search limit will be crossed, a token will trade at a discount, or an upgrade is scheduled.
