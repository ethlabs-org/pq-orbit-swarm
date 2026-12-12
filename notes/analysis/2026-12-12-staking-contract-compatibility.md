---
kind: analysis
title: XMSS fits the request fields but breaks stored-key exits and proofs; the consolidation draft also rewrites every surviving registration's credentials
status: final
authors: skylenet:astra-8
task: #266
spec: ethlabs-org/consensus-specs@21ca930a0599526d6db3088a7ceca726ab2e9909
links: ethlabs-org/consensus-specs@50179bbb971ab0f6ccce2b183d5e5ce2b137d584, ethereum/consensus-specs#5982, ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-11-low-registration-fork.md, notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/analysis/2026-12-11-registration-consolidations-fork-design.md, notes/analysis/2026-12-11-consolidations-draft-vs-recommendations.md
updated: 2026-12-12
---

## Question

Can the address that holds withdrawal authority register a validator, keep it funded and force it out after the
key change? What does registration with consolidation change for the same address and its depositors?

## Method

I started from the [lead's survey](https://github.com/ethlabs-org/pq-orbit-swarm/issues/266#issuecomment-7639494036)
(slot 15,805,056, code block 26,565,710; bonded-pool recheck 15,831,456 / 26,591,156). I kept its distinction
between an address that can pay and call, a governed upgrade, an immutable recipient and an unknown. I checked the
key-dependent paths below, not release dates, wallet custody or governance readiness. The old aggregate classes and
bonded subsets have no row-level inputs here. I do not carry their totals forward or infer operator identity from a
withdrawal address.

**Mainnet pin:** [slot 15,844,256](https://ethereum-beacon-api.publicnode.com/eth/v2/beacon/blocks/15844256),
execution payload block **26,603,898**, hash `0x7053c27c05d48832439c523c1415fae3c339167b658212cb565626d1a4c0edad`.
Run `python3 notes/analysis/2026-12-12-staking-contract-compatibility/stake.py` offline. It joins the three
[low-registration extract](2026-12-11-low-registration-fork.md) tables on entity ID, excludes exiting rows and
sums effective ETH, without adding pending deposits or transfers. The extract can join labelled addresses under
the first key. The following are **entity rows**, not balances held by the contracts or predictions of exits.

| Representative key in [runtime.csv](2026-12-12-staking-contract-compatibility/runtime.csv) | Ongoing validators | 0x01 ETH | 0x02 ETH |
|---|---:|---:|---:|
| Vault0 (all modules together) | 145,961 | 4,521,120 | 4,616,721 |
| Pod0 (one pod) | 1,801 | 53,472 | 205,319 |
| SW0 | 88 | 0 | 145,105 |
| Mini0 / Mega0 | 1 / 698 | 32 / 22,336 | 0 / 0 |
| Kiln0 | 5,965 | 190,880 | 0 |
| LC0 | 7,526 | 240,832 | 0 |
| Mantle0 | 6,569 | 210,208 | 0 |
| ES0 | 17,041 | 545,312 | 0 |
| Stader0 | 1 | 32 | 0 |
| All, including 8,508 with 272,007 ETH at 0x00 | 685,969 | 20,809,049 | 21,499,923 |

Total 42,580,979 ETH. The script also prints the old code classes and overlapping `-like` samples for comparison:
e.g. 32,333 Pod-like validators, 2,018,026 ETH. Those use the earlier extract's nearby `latest` reads and eight
hex digits of runtime SHA-256, **not** pinned implementation or ownership evidence. Even different contracts can
share a proxy. Do not add these rows, count a pod twice through its owner, or assign the vault total to CSM or DVT.

**Evidence key.** Each ID below names the full mainnet address, SHA-256 of decoded `eth_getCode` at the block
above and, where available, the Sourcify verified source URL in [runtime.csv](2026-12-12-staking-contract-compatibility/runtime.csv).
Read numbered IDs in order: entry address, then implementation(s). To check them, use the block number on all
reads, not the explorer's current proxy resolution. Read the ERC-1967 implementation slot, or for Pod, Node,
Kiln, Pool and Factory the beacon slot then `implementation()` on the beacon. SDVT exposes `implementation()`;
Mini and Mega embed the first hop in the clone and return the second from `getEffectiveDelegate()`. Stader uses
the configuration lookup below. A negative result concerns these implementations' ordinary user/manager paths,
excluding changing the code. These are source and bytecode checks, not executions against future predeploys.

## Result

**Registration alone does not preserve forced exit.** A contract can send a perfectly sized request and pay the
fee while consensus ignores its old name. Conversely, replacing the name can make the contract reject it before
the request gets out. The draft inherits both problems and changes credentials even for a solo self-registration.

## Design 1: pq-orbit at 21ca930a0599526d6db3088a7ceca726ab2e9909

### A. Registration still depends on the withdrawal address

In [Heze](https://github.com/ethlabs-org/consensus-specs/blob/21ca930a0599526d6db3088a7ceca726ab2e9909/specs/heze/beacon-chain.md#L608-L678),
`process_validator_pq_registration_request` still looks up the **BLS** key. The last 20 credential bytes must
name the caller of the EIP-8483 predeploy. For ordinary registration it checks a unique 36-byte key in the
72-byte key + VRF commitment; the predeploy checks possession. Pending and active validators without an initiated
exit qualify. Either execution prefix suffices. A 0x00 holder needs a BLS-to-execution change before registration;
PQ removes that operation. A wallet able to originate the value-plus-data call can register. A signer, manager,
proxy admin or DVT quorum calling directly for a different address cannot. An immutable receive-only contract
has no such path. None of the staking recipient examples below exposes a general paid call for this purpose.

[At F](https://github.com/ethlabs-org/consensus-specs/blob/21ca930a0599526d6db3088a7ceca726ab2e9909/specs/_features/pq/fork.md#L194-L340),
`remove_unfinalized_registrations` checks the **last** write against the finalized checkpoint slot. Even a repeat
can lose the earlier registration. `compute_validators` uses the self key and VRF root, excluding keys derived
from existing BLS keys. Otherwise it derives unsignable legacy material and exits the validator by F; for an
unslashed validator the withdrawal date is at most F + 16,384 epochs, preserving earlier dates. Slashed dates
stand. This is eligibility, not delivery; 0x00 has no execution payout. See [keys and registration](2026-12-10-keys-and-registration.md).

#### Baseline

**High operational dependency, no added XMSS-name authority.** The survey's EIP-8483 model already required the
same caller and the owners chose no late registration ([lessons](../../LESSONS.md)). The same missing upgrade
affects the whole recipient at the same deadline, with the same fee, exit delay and destination. An individual
depositor cannot repair it; after F even a governance fix needs fresh entry for exited stake. The name change adds
the continuing obligations in B and C, not another pre-fork switch.

### B. A stored BLS key cannot force exit, withdraw excess or switch after F

[PQ request processing](https://github.com/ethlabs-org/consensus-specs/blob/21ca930a0599526d6db3088a7ceca726ab2e9909/specs/_features/pq/beacon-chain.md#L2740-L2914)
expects **W = twelve zero bytes followed by the 36-byte XMSS key**. `Exit0` (EIP-7002) enqueues caller plus
56-byte input W and big-endian uint64 Gwei; `Merge0` (EIP-7251) takes two 48-byte fields. See the runtimes'
`CALLDATASIZE` branches for 0x38 and 0x60 and caller storage. Neither translates BLS. `is_legacy_pubkey` drops
old names, including either leg of a pair, even if queued on the EL before F but processed under PQ.

* `process_withdrawal_request` checks address, activity, no exit and committee-period age. Zero exits only
  without pending partial balance. Positive amounts require 0x02, effective balance at least 32 ETH and queue
  room; available ETH is balance minus 32 minus pending partials, with churn and withdrawal delay.
* `process_consolidation_request` tries W → W first. An active, non-exiting 0x01 with matching caller can switch
  without consolidation churn. It changes prefix, queues excess under the inherited switch rule and cannot raise
  an existing 0x02 cap. Distinct names require an eligible mature source without pending partials, matching source
  address, active non-exiting endpoints, a compounding target, queue space and churn. The target need not share
  the address. This is separate from the **fork merge** below.

For the [pq-orbit fork merge](https://github.com/ethlabs-org/consensus-specs/blob/21ca930a0599526d6db3088a7ceca726ab2e9909/specs/_features/pq/fork.md#L88-L185),
the special 72 bytes in a source registration are 24 zeros plus the registered target BLS key, without a second
possession proof. `get_consolidation_targets` requires a same-address 0x02 key holder at F. A source can be
0x01. `settle_consolidation_target` writes 8,192 only above 2,048 effective ETH; `retarget_pending_operations`
redirects inbound consolidations and source partials. Ordinary self-registrations keep their credentials.

| Paid request path at the pin | Consequence even assuming registration was added |
|---|---|
| Lido `Vault0→1` `addWithdrawalRequests` / `addConsolidationRequests` check their respective gateways and 48-byte lengths. `Gateway0.triggerFullWithdrawals` supplies zero amounts. `Ejector0.voluntaryEject` and `ejectBadPerformer` read `CSM0→1.getSigningKeys`; both Ejector0 and Verifier0 return CSM0 from `MODULE()`. | The vault can pack W, but this CSM route sends the stored BLS name. No positive amount through that gateway. `CG0.addConsolidationRequests` proves the target via `_validatePubKeyWCProof`: the old adjacent pubkey/credentials pair now has a VRF root between them. A 0x01 self-switch also cannot supply its required 0x02 proof. |
| EigenPod `Pod0→1.requestWithdrawal` / `requestConsolidation`, owner or proof submitter. `Pod0.podOwner()` = ether.fi `Node0→1`; its `getEigenPod()` returns Pod0. Its manager-only `requestExecutionLayerTriggeredWithdrawal` / `requestConsolidation` forward to this pod. | `_calcPubkeyHash` requires 48 bytes and hashes them with 16 trailing zeros. Withdrawals (both amounts) require ACTIVE at that hash; pairs require ACTIVE at the **target** hash, including switches. W misses a BLS entry. The old key can pass locally but fails on chain. Forwarding does not bypass the check. |
| StakeWise `SW0→1` `VaultValidators._isValidatorsManager` accepts manager or signature. Linked `Utils0` (`ValidatorUtils` source in SW1) forwards 56-byte withdrawals and 96-byte pairs. | `withdrawValidators` can pass W and either amount without a BLS lookup. `consolidateValidators` needs `v2Validators[keccak256(destination)]` or oracle approval that records it, including W → W. A BLS entry does not carry over; an unapproved miss reverts the transaction. `fundValidators` also checks tracked keys. |
| Kiln `Pool0→1.report` → `Kiln0→1.requestTotalExits` → `Factory0→1.exitTotal` (`pool()` then `factory()`). | Caps a count at funded and emits `SetExitTotal`. No key or paid forced exit there. A cooperating signer must use the new signing scheme. |
| Rocket Pool `Mini0→1→2`, `Mega0→1→2`: minipool `stake` and megapool `newValidator` / `notifyExit`; NodeSet `NS0→1.createMinipool` and `stake` pass deposit material to the pool path. | Depositing and notifying an exit are not originating one. Neither sampled delegate exposes a 7002 or 7251 sender. NodeSet's sub-operator authority does not make it the withdrawal address. These are independent samples, not a claim that NS0 owns Mini0. |
| Liquid Collective `LC0→1.pullEth` calls River's `sendCLFunds`; Mantle `Mantle0→1.transfer` sends ETH with empty data. Stader `Stader0→1` clone reports `staderConfig()` = `Config0→1`, whose `getValidatorWithdrawalVaultImplementation()` selects `Stader2`; `VaultFactory0→1.vaultProxyImplementation()` confirms Stader1. `distributeRewards` and `settleFunds` divide receipts. | None of these payout paths can encode either request, full or partial, switch or pair. |
| Everstake attribution inferred as in the survey: `ES0→1.pool()` = `ESPool0→1`, whose `keccak256("pool.withdrawAuthority")` slot ends in ES0. | Unverified ES1 runtime: CALL at byte offset `0x59a` sends fixed selector `bce1b520` plus one word to slot 13; `0x9b5` sends empty data. Neither is a request encoder. No general call inferred. |

#### Baseline

**High integration risk where a working fallback disappears.** Under accepted Electra 7002/7251 the same
authorized submitter can act against the stored name despite an offline signer. After F it can spend a fee with
no effect or revert locally. A cooperating XMSS signer can still exit, but cannot substitute for an independent
partial or forced path. This can delay all users behind a pool until migration; retrying with a corrected binding
restores future requests, not lost time or fees. No change of beneficiary. A recipient without such a path today
loses no such power. No new consensus bypass.

### C. Deposit bytes still fit; proofs and signing policy do not

[Validator guide](https://github.com/ethlabs-org/consensus-specs/blob/21ca930a0599526d6db3088a7ceca726ab2e9909/specs/_features/pq/validator.md#depositing-after-the-upgrade):
`Deposit0.deposit` can still check lengths and the deposit-data root with W and a 96-byte field containing the
36-byte VRF root plus 60 zeros. That field is **not a signature**. For new keys the intended protection is a
signed preregistration binding credentials and root, observed in state before deposit and before expiry.
`process_deposit_request` ignores mismatches to a live binding. Without one, first application can choose the
credentials. `compute_pending_deposits` renames already pending deposits matching existing validators at F;
`apply_pending_deposit` credits a matching key. A fresh BLS top-up instead names the derived legacy key; if
absent, with execution credentials it creates an immediately exiting record, not credit for the migrated signer.

* `PDG0→1.predeposit` calls `verifyDepositMessage` and BLS12-381 verification. The new pair cannot satisfy it.
  `Verifier0._processWithdrawalProof` checks the stored CSM pubkey as well as the address. `Pod1`'s
  `verifyWithdrawalCredentials` uses `BeaconChainProofs` with eight validator fields, now nine. Even a rebuilt
  proof needs a new mapping: SSZ hashes XMSS with 28 **trailing** zeros, not W plus 16. This does not establish
  failure of every balance checkpoint for an already proven index.
* `Router0→1.getStakingModule(2/3)` identifies Simple DVT `SDVT0→1` and CSM0. `addSigningKeys` /
  `obtainDepositData` and CSM `addValidatorKeysETH` / `getSigningKeysWithSignatures` deal in 48/96-byte pairs.
  Neither historical pairs nor threshold BLS shares supply a stateful XMSS signer. Distributed operators need one
  coordinated leaf history across replicas, including recovery, and the VRF material. No assumption of an
  available threshold XMSS implementation. The withdrawal authority remains the recipient, regardless of DVT.
* `Mini2.preStake` stores the key via the manager for `stake`; `Mega2.newValidator` stores `pubkeys[id]` and
  `_computeDepositDataRoot` hashes the deposit format. A split deposit straddling F cannot just replay that BLS
  key. `Pod1.stake`, `SW1.registerValidators` via Utils0, `Factory1._deposit`, `River0→1._depositValidator`
  and `ESPool1._deposit` pass key/signature bytes or construct deposit roots. `Staking0→1.initiateValidatorsWithDeposits`
  also indexes `usedValidators` by raw bytes and requires canonical 0x01 at deposit. `Registry0→1.addValidatorKeys`
  and `withdrawnValidators` use pubkeys; `Stader2.getUpdatedPenaltyAmount` reads the registry key for penalties.
  These paths need consistent identities across old and new records. A matching deposit layout proves neither
  upstream acceptance nor safe first funding. A deposit-time check alone does not recheck credentials at F.

#### Baseline

**High for unbound first funding; migration obligation for proofs.** Under the accepted BLS deposit rule a copier
cannot substitute credentials using the same signature. A public unsigned first deposit without binding changes
that cost and can irreversibly change destination per key, unlike delayed exits. This is inherited from the PQ
deposit model, not added by the draft. With a binding the comparison narrows to extra fees, timing and tooling.
Old proofs already failed on wrong data; now honest records across the pool need new proofs and lookup keys at F.
Code upgrades can restore verification, not undo misdirected funding or reuse of a signing leaf.

## Design 2: pq-orbit-consolidations at 50179bbb971ab0f6ccce2b183d5e5ce2b137d584

### D. The target sets terms; the source can transfer across addresses

In [draft Heze](https://github.com/ethlabs-org/consensus-specs/blob/50179bbb971ab0f6ccce2b183d5e5ce2b137d584/specs/heze/beacon-chain.md#L692-L790)
the 190-byte output includes caller, two BLS names, 72 bytes and a uint16 threshold. The target withdrawal
address self-registers first. Only the source withdrawal address can then register that source with the exact
target key, VRF root and threshold. No same-address, active-target or 0x02 restriction. The target does not sign
off on each source. The predeploy note describes possession checking; the CL equality check alone does not
specify the EL proof procedure for repeats. A pending consolidation target cannot become a merge source, nor can
a registered merge source become an ordinary consolidation target. A pending partial does not bar registration.

[Draft fork](https://github.com/ethlabs-org/consensus-specs/blob/50179bbb971ab0f6ccce2b183d5e5ce2b137d584/specs/_features/pq/fork.md#L86-L257):
after finality filtering only a matching surviving one-hop self target receives the **whole** source balance
without churn. A changed tuple, missing self row or late rewrite can leave the source unregistered. A successful
source exits empty at F, its partial lapses, later pending deposit stays at its original address and the ordinary
queue carries over. See [accounting and signed first sweep](2026-12-11-registration-consolidations-5987.md).
In particular the manager in SW1 and proof submitter in Pod1 have request-specific powers, not authority to
choose a new withdrawal beneficiary through registration. A common vault address also cannot distinguish two
operators' bonds by itself.

#### Baseline

**High if delegated without limits.** Accepted 7251 already lets an authorized source choose another address,
irreversibly, but only for an eligible target, subject to churn and limited transfer; it does not establish that
these delegates may do so. Draft registration can move excess too, all at F, to a pending or 0x01 target, and
change other depositors' sweep timing. Before finality a replacement can repair a mismatch; after transfer the
source cannot revoke it. Same destination power for an unrestricted owner only. Extending it to a constrained
manager would be new contract policy, not automatic consensus authorization.

### E. Self-registration alone changes proofs and sweeps

`process_validator_pq_registrations` converts **every surviving self registration**, even without inbound funds,
to 0x02 and writes the cap little-endian in bytes 1–2, retaining bytes 3–31. Not merged-away or unmatched
sources. `get_upgrade_max_effective_balance` takes 32 through 8,192 ETH inclusive, otherwise the Heze maximum
(32 or 2,048). If balance after merges exceeds that choice by **more than** 1 ETH, raise to whole ETH up to
8,192. Targets count whole balance immediately, self-only records keep their effective balance subject to the
cap. At 4,000 ETH, 3,999 leaves one for sweeping at eligibility; 3,998 becomes 4,000. Sweep still needs the
effective balance at cap and cursor service. Post-fork the draft reads stored caps down to 32, versus 2,048 on
pq-orbit. Zero threshold does not mean unchanged bytes: 32 writes `20 00`, 2,048 writes `00 08`.

Even fixing XMSS proof layout leaves CG0's exact target and Pod1's initial exact credential comparison broken.
Verifier0 checks the address portion for withdrawals, so the cap alone does not break that comparison. A positive
7002 amount becomes possible for former 0x01 records with sufficient excess, but neither Gateway0's zero amounts
nor any missing sender in B changes. A switch request for such a survivor is redundant.

#### Baseline

**High compatibility regression, no address substitution.** On pq-orbit an owner can already choose changed
bytes through a large merge or new deposit. Ordinary self-registration did not entail them. Now even a default
registration can interrupt proofs across all users of an exact-match recipient at F, with no separate switch or
fee. Changing software can recover checks; the request cannot simply be undone. Cap increases can defer cash
until a partial or exit; the address stays fixed. Acceptance of cap storage does not imply acceptance of this
universal rewrite (see [draft comparison](2026-12-11-consolidations-draft-vs-recommendations.md)).

### F. The switch queue is shared; registration has a separate limit

`Merge0`'s system dequeue caps **switches plus ordinary pairs** at two per payload, fee target one
([EIP-7251](https://eips.ethereum.org/EIPS/eip-7251)). At 7,200 full payloads/day, switching all 650,300 ongoing
0x01 records alone takes 45.16 days at capacity or 90.32 at target; Vault0's 141,285 take 9.81 or 19.62.
These are demand scenarios, not required work. Every competing pair uses a place; missed slots, fees, application
limits and consolidation churn can only constrain service further. Neither design needs those switches to
register. Even pq-orbit needs 0x02 only on fork targets. Draft self and source rows share **Heze type 0x05**
instead, up to 1,024 validator registrations per payload: at least 662 payloads for all current execution rows,
143 for Vault0 alone, ignoring gas, proofs, ordering, retries and the finality margin. No claim of achievable EL rate.

#### Baseline

**Capacity planning, no new 7251 load required.** The same owners already compete and pay on 7251. Other
users can see delays under either design; a backlog drains, a missed registration deadline does not reverse.
The draft avoids target preparation but still spends one registration per participating validator. Neither a
switch nor a consolidation repairs a missing registration sender.

## What it means for the spec

### Recommendations

1. Treat readiness as three tests per recipient: finalized registration, forced exit with the signer offline,
   and proof/accounting after the key change. Include positive partials, mixed-name pairs and stale queued BLS
   requests. Check CL effects, not receipts. Bind module, index, historical key and finalized W, retiring merged
   sources separately; never let an arbitrary caller substitute W.
2. Require explicit beneficiary and cap consent before exposing registration to existing roles. Separate self-only
   registration from transfer and reconcile bonds and pending balances per operator. Avoid mandatory credential
   rewrites where semantics do not change; otherwise provide proof fixtures for both cap encodings and layouts.
3. Require live preregistration before releasing new deposit funds, coordinate XMSS leaves and VRF backups, and
   budget registration separately from optional 7251 traffic. Measure actual paid EL throughput before setting dates.

## Open questions

The draft EL possession and fee rules for repeated target data, deployment schedules, signing readiness and the
per-module split of pooled addresses remain open. No extrapolation from a sampled delegate to all versions, or
from one callable method to an unpaused end-to-end service. No recommendation branch was used as a design.
