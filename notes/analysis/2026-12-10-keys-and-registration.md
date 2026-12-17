---
kind: analysis
title: Signers use leanXMSS keys registered under EIP-8483 before the fork; unregistered validators exit at the fork, and new validators enter by XMSS-named deposit
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3, ethlabs-org/consensus-specs@61d4f90e900b4efb9ff7a974cc2b4562dc2caa19, ethlabs-org/consensus-specs@f7f5bf9973d8ff7c9474573d3bf4d8e84238cd39, ethereum/consensus-specs#5982, ethereum/consensus-specs#5975, ethereum/consensus-specs#5976, ethereum/consensus-specs#5956, ethlabs-org/consensus-specs@f90eeb4c2df145e83f3a1eba5ed2a069cece2c55, ethlabs-org/consensus-specs@2f7a0fe3575a70c84f05786593cbd05a8f6520b9, ethlabs-org/consensus-specs@d7bf14425f2fdc3c8660312a5f0c42647027f1e9, ethlabs-org/consensus-specs@0696477df0fa66ca49790755971a3f01f0a2165d, ethlabs-org/consensus-specs@cebea6d816fd37c1bed706bfeb32040a8982b38d, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md
updated: 2026-12-17
---

## Question

Where do pq-orbit's post-quantum keys come from, what are the rules for using them, and what happens at the
fork to stake whose holder did not register a key? How do new validators enter after the fork, and which
alternatives were dropped on the way?

## Method

- Read the spec at `30c8fc45e`: [beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md)
  (introduction, `xmss_verify`, `is_valid_vrf_proof`, `process_randao`, `apply_pending_deposit`,
  `process_deposit_request`, `process_validator_preregistration_request`, `process_voluntary_exit_request`),
  [fork.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/fork.md)
  (`compute_validators`, `compute_builders`, `merge_consolidation_registrations`) and
  [validator.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/validator.md)
  ("Protection best practices", "Depositing after the upgrade"), plus Heze's `process_validator_pq_registration_request`.
- Stake by holder class: our earlier analysis classified every withdrawal address of an active validator at
  mainnet finalized slot 15,836,224 (2026-12-09, 42.90M ETH active) by the hash of its contract code, as an EOA or
  wallet, a known staking contract family, an immutable recipient, or unclassified. Which classes can send an
  EIP-8483 registration in time comes from reading each family's verified code and governance cadence, under the
  dates in play in December 2026: Glamsterdam 2027-01-26 or 02-02, Hegotá (Heze) 2027-03-31 or April, and the PQ
  fork a few weeks after Hegotá.
- Leaf handling: a code reading of the eight PQ validator clients on their `pq-devnet-2` branches (2026-12-09), and
  a simulation of what an attacker can forge from two or more signatures at one leaf, at the 144-bit leanXMSS
  parameters (v = 72, T = 147), with forgery cost measured on one CPU core.
- Deposit paths: pyspec scenario tests of copied, front-run and mismatched deposits, run by an independent reviewer
  on an earlier branch with the same deposit and preregistration rules, then re-read against `30c8fc45e`.

## Result

### Decision

**Keys come from Heze, and the upgrade puts them in place.** Validators and builders register their XMSS public keys before the fork
through EIP-8483: a request sent from the validator's withdrawal address, with a proof of possession that the key
signs at leaf 0. Since ethereum/consensus-specs#5975, `0x01` validators can register as well as `0x02`; `0x00`
validators cannot, since they have no withdrawal address. A validator's `pq_data` (72 bytes) holds its XMSS public
key and its VRF root, and Heze lets the holder overwrite it until the fork, including the VRF root alone (#5956).
Since `pq-orbit` follows upstream PQ's key model
([`61d4f90e9`](https://github.com/ethlabs-org/consensus-specs/commit/61d4f90e900b4efb9ff7a974cc2b4562dc2caa19), as in EIP-8530), the upgrade puts each
registered XMSS key in place of its validator's or builder's BLS public key (`Validator.pubkey` becomes an
`XMSSPubkey`, and validators gain a `vrf_root`), renames pending deposits to the new keys, and removes both registration
lists from the state. A validator or builder that did not register gets a legacy key derived from its BLS public key
(`compute_legacy_xmss_pubkey`, a SHAKE256 hash), which no one can sign with, and is exited. Deposits and
execution-layer requests name validators and builders by `XMSS_DEPOSIT_PREFIX` followed by the XMSS key, and every
signature after the fork is verified against the key in the record. (The earlier design analysed here kept BLS keys as
names and looked registered keys up in the registration lists, with an unregistered index getting the zero key.)

**Sizes.** leanXMSS at the 144-bit parameter set (adopted in
[`f90eeb4c2`](https://github.com/ethlabs-org/consensus-specs/commit/f90eeb4c2df145e83f3a1eba5ed2a069cece2c55)):

| Item | Size |
| --- | --- |
| XMSS public key | 36 B |
| XMSS signature (carries its leaf index) | 1,894 B |
| Signed message | 36 B (the 32-byte signing root padded with 4 zero bytes) |
| VRF root | 36 B |
| VRF proof (secret plus a depth-32 branch, one leaf per slot) | 33 × 36 = 1,188 B |
| Attestation signatures in a full block (cap 1,024) | about 1.85 MiB |

**Leaves.** A key signs once at each leaf. The spec's rule is the narrow one: a key MUST NOT sign two different
messages at the same leaf, and a client SHOULD use a fresh leaf for every message and record it before releasing
the signature. Since [`f7f5bf997`](https://github.com/ethlabs-org/consensus-specs/commit/f7f5bf9973d8ff7c9474573d3bf4d8e84238cd39), as in upstream PQ,
there are no reserved leaves: `xmss_verify` accepts a signature at any leaf, and validator.md gives a leaf counter
(`XMSSLeafCounter`, `get_next_xmss_leaf_index`) that starts at leaf 1 for a registered key, since leaf 0 signed the
EIP-8483 proof of possession. Voluntary exits and preregistrations are signed at a new leaf like any other message.
(The earlier design reserved the leaves below 2^15 for messages that system contracts verify, at fixed leaves 0, 1
and 2, and refused beacon-chain signatures there.)

Why the rule matters, from the forgery simulation at 144-bit parameters: one signature per leaf reveals nothing.
Two different messages at one leaf let an attacker forge any message at that leaf for a median 2^67 hash trials,
three for about 2^47, and six for about 2^28, minutes on one core. The forgery stays at that leaf, but the verifier
accepts the leaf that the signature carries, so a forged attestation at a reused leaf verifies, and with the
honest one it forms slashing evidence. Re-signing the same message at the same leaf is harmless only because the
signer is deterministic in key, leaf and message; the verifier cannot check that, so the spec does not rely on it
beyond resubmission of identical bytes. On the devnet code read on 2026-12-09, no client signed at leaf 0, but every
client could reuse a leaf: all eight kept the leaf record only in a local data directory, no keymanager API or
interchange format carried it, and after a wiped data directory only one client refused to sign. See
[client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md).

**RANDAO from a committed VRF tree.** XMSS signatures are not unique, so a RANDAO reveal made by signing could be
ground. Each registration therefore also commits to a VRF root: the root of a Merkle tree, hashed with SHAKE256, whose
leaf for each slot commits to a secret for that slot and to the slot index. The proposer's RANDAO reveal is that
secret plus its branch (`is_valid_vrf_proof`), and `process_randao` mixes the secret in. The proposer can only
withhold its block, as with BLS. A VRF root can be changed in Heze until the fork (#5956), which makes pre-fork
grinding of future reveals cheaper; after the fork it is fixed. The VRF seed is separate from the XMSS key and must
be kept for the validator's life.

**Who is exited at the fork.** `compute_validators` exits every validator without a registration at the fork
epoch, with no churn, withdrawable `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY` = 2^14 epochs (about 72.8 days)
later, unless it was due sooner; a slashed one keeps its withdrawable epoch so its penalty still applies.
Registration ends at the fork: an exited validator can come back only as a new deposit. Since [`81116d48b`](https://github.com/ethlabs-org/consensus-specs/commit/81116d48b8ff0fa50ff4d19b22045c64d5df71d3), the Heze validator guide states the deadline: a registration counts at the upgrade only if the block that last wrote it is finalized in the state being upgraded, so it has to be written by the first slot of epoch `PQ_FORK_EPOCH - 2` at the latest, and earlier if finality lags. Writing it again resets that deadline. Unregistered builders exit
too (`compute_builders`, as upstream EIP-8530 does,
[`cebea6d81`](https://github.com/ethlabs-org/consensus-specs/commit/cebea6d816fd37c1bed706bfeb32040a8982b38d)).
Validators already exiting at the fork are among the exited, because Heze removes the registration of a validator
that initiates an exit or a consolidation: on the snapshot that is 34,630 validators with 1.50M ETH, whose exits
are brought forward to the fork.

Stake exited at the fork depends on which holder classes have a working registration path by then, not on how far
consolidation has gone (snapshot slot 15,836,224, `active_ongoing` validators). The counts are validator records as
they are today: the classes that can register hold 686,148. The populations of
[rewards-and-issuance](2026-12-10-rewards-and-issuance.md) start from the same records and merge each owner's `0x02`
stake at the fork, which leaves 668,965 candidates with no further conversion; the "today" figures of
[attesting-set-alternatives](2026-12-10-attesting-set-alternatives.md) and
[core-only-finality](2026-12-10-core-only-finality.md) count all 720,543 validators of the 2026-12-05 snapshot.

| Class | Validators | ETH | Path to register by the fork (December 2026 reading) |
| --- | ---: | ---: | --- |
| EOAs and wallets (EOAs, EIP-7702, Safes, custody wallets) | 438,357 | 28.87M | from the contract's deployment, in every date scenario |
| Lido withdrawal vault | 152,382 | 9.34M | only if its governance vote is enacted within about 4 to 5 months of a mid-December start |
| EigenPods | 32,557 | 2.09M | if EigenLayer bundles registration with its Gloas upgrade |
| Everstake, Kiln vPool, Liquid Collective, Mantle | 40,917 | 1.31M | unknown |
| Rocket Pool | 14,209 | 0.45M | not on its observed release cadence |
| StakeWise | 2,827 | 0.30M | DAO side yes; per-vault tail unknown |
| Other upgradeable and unclassified contracts | 4,899 | 0.22M | unknown |
| Immutable recipients | 1,579 | 0.05M | never; always exited |
| `0x00` credentials | 8,510 | 0.27M | never; always exited, balance locked |

| Who has registered by the fork | Exited at the fork (incl. `0x00`) | Share of active stake |
| --- | ---: | ---: |
| Every class that can | 0.32M | 0.8% |
| EOAs and wallets, EigenPods and Lido | 2.61M | 6.1% |
| EOAs and wallets, and EigenPods | 11.95M | 27.8% |
| EOAs and wallets only | 14.04M | 32.7% |

Two consequences, both inferred from the spec's rules rather than measured. Re-entry of an exited class is bounded by
the activation churn, 256 ETH an epoch or 57,600 ETH a day: Lido's vault alone would take about 162 days to come
back. And the base reward counts all active stake, so every validator that stays is paid more when a class leaves:
about 1.21 times its full-registration rate if only EOAs and wallets register, 1.17 times if EigenPods also do, 1.03
times if Lido does too.

**`0x00` credentials.** A `0x00` validator cannot register (Heze requires execution credentials) and
`BLSToExecutionChange` is removed at the fork, because its BLS signature could be forged. So these validators are
exited and their balances stay locked until a later fork adds a quantum-safe way to set a withdrawal address. Such a
way exists for most of them: ERC-2333 derives every child key from its parent's Lamport public key, so an owner who
still has the mnemonic can prove ownership with one Lamport signature (a 16,372-byte message checked with 527 SHA-256
compressions and one G1 multiplication), with about 45 spec lines and no EL change. Keys that are not ERC-2333
children would need a zero-knowledge proof instead. The PQ fork needs nothing for this beyond leaving the records,
credentials and balances untouched, which it does. Owners must never sign a Lamport recovery message before a fork
defines it.

**An exit does not spend the balance.** The [PQ orbit upgrade in PR 6013](https://github.com/ethereum/consensus-specs/blob/f892a3ec6cc036732042a1ad32001bcd19e70ab7/specs/_features/pq/fork.md#L320-L345)
keeps the credential. [Both automatic sweep predicates](https://github.com/ethereum/consensus-specs/blob/f892a3ec6cc036732042a1ad32001bcd19e70ab7/specs/electra/beacon-chain.md#L662-L713)
require `0x01` or `0x02`, even after the withdrawable epoch. A [queued partial withdrawal](https://github.com/ethereum/consensus-specs/blob/f892a3ec6cc036732042a1ad32001bcd19e70ab7/specs/electra/beacon-chain.md#L719-L729)
requires no exit, so it cannot pay an exited validator either.

To check a replacement validator record, upgrade two unregistered validators with 35 ETH each and 32 ETH effective
balance. Give one `0x00` credentials with a nonzero hash suffix and the other `0x01` credentials naming address zero.
Run the sweep over both with a full parent at the fork and again at the withdrawable epoch, without intervening
balance changes. The first retains 35 ETH. The second pays 3 ETH then 32 ETH to zero. A validator already due for a
full withdrawal skips the partial step.

The [closed record draft](https://github.com/ethereum/consensus-specs/blob/8c9f9876240e4437160c8f4e9f283c8c651cca6c/specs/_features/pq/fork.md#L253-L257)
and the [Izar upgrade in PR 6016](https://github.com/ethereum/consensus-specs/blob/af22a1d02e6d32862a413a4455fae01d3333c94b/specs/izar/fork.md#L301-L324)
map both cases to zero and [allow both payouts](https://github.com/ethereum/consensus-specs/blob/af22a1d02e6d32862a413a4455fae01d3333c94b/specs/izar/beacon-chain.md#L1171-L1198).
The [nonzero check in PR 6019](https://github.com/ethereum/consensus-specs/blob/e36aa20b659582faced659dd87b79f035a53bc25/specs/izar/beacon-chain.md#L1175-L1206)
blocks both automatic payouts for both validators. Preserving the PQ orbit distinction requires retaining whether
the validator had an execution credential. Preserving the proof input for future recovery also requires the hash.

**Deposits after the fork.** Deposits continue, as in EIP-8530. A new validator is named by `XMSS_DEPOSIT_PREFIX`
(12 zero bytes, which no compressed BLS key starts with) followed by its XMSS key, and the first 36 bytes of the
deposit's signature field are its VRF root. When applied, it is registered if the key is not already registered,
whatever the amount, then activated as before once it holds 32 ETH, and then it is a candidate of the attesting
set ([`0696477df`](https://github.com/ethlabs-org/consensus-specs/commit/0696477df0fa66ca49790755971a3f01f0a2165d)).
A deposit for an XMSS key a validator already holds tops that validator up. A new validator named by a BLS key gets a
legacy key and is exited at once; the sweep returns its balance. Every new builder initiates its exit at once, since no builder registers a key after the fork. A
registered validator exits by a voluntary exit signed with XMSS at a new leaf, which the system contract verifies before
it emits the request (EIP-8531); its withdrawal address can also ask for a full exit with an EIP-7002 request.

**No deposit signature is verified**
([`2f7a0fe35`](https://github.com/ethlabs-org/consensus-specs/commit/2f7a0fe3575a70c84f05786593cbd05a8f6520b9)),
as upstream PQ does. A BLS deposit signature proves nothing against a quantum attacker. Keeping the check also had a
concrete cost here: with signing roots padded to 36 bytes, it failed every honest signature, so a BLS-named deposit
still pending at the fork was dropped with its funds.

**Front-running is an accepted risk.** A deposit carries no proof that the depositor holds the key. Anyone who sees a
deposit for a new XMSS key can get a deposit for the same key with its own withdrawal credentials applied first; the
victim's deposit then tops up the copier's validator. EIP-8205 preregistration is the only protection: the key holder
binds the key to its withdrawal credentials and VRF root with a signature at a new leaf, checked by the system contract,
and while the binding is stored, a deposit for the key that does not match it is discarded, and the matching deposit
consumes it. What stays open, read from the spec:

| Case | Outcome |
| --- | --- |
| Deposit without a stored binding, copied with other credentials and applied first | Theft of the deposit and every later one to that key |
| Binding stored before any deposit names the key | Copies with other credentials are discarded; their ETH is lost |
| Binding front-run by a deposit in the same payload (deposits are processed before preregistrations) | The binding is refused; theft as in the first row |
| Exact copy (same key, credentials and VRF root), any amount | Harmless: it registers under the owner's credentials, and the owner's deposit tops it up |
| The owner's own deposit that does not match its binding | Discarded; its ETH is lost |

The owners parked a fix on 2026-12-09 (refund a deposit to an existing name unless its withdrawal address matches,
about 17 lines) and accepted these risks, with tooling expected to preregister well ahead.

**Context: Glamsterdam dormant switches.** Between now and the PQ fork, a BLS break would threaten forged slashings
and exits under BLS. Separately from this spec, dormant switches were drafted for Glamsterdam: a limit of 2,048 ETH
of BLS-slashed stake per epoch (rather than turning BLS slashing off), BLS voluntary exits off, and payload
timeliness votes where the first vote wins. They apply only until the PQ fork, which restores full slashing with XMSS
evidence. Registration itself does not depend on BLS: EIP-8483 requests come from the withdrawal address and carry
an XMSS proof of possession.

### Alternatives and why they lost

| Alternative | What it was good at | What killed it | Could it come back? |
| --- | --- | --- | --- |
| Keep unregistered validators active in a paid reserve: 9/10 of an attester's attestation pay, frozen effective balance, registration open after the fork (`pq-fast/gloas-min`, the previous design) | Missing the deadline cost income, not stake: 0.27M ETH exited (only `0x00`) instead of 0.32M to 14.04M | Paid duty-free stake needed a frozen effective balance and closed entry, or it became a risk-free staking product (9/10 of the 56/64 that attestation flags carry, 78.75% of an attester's consensus-layer income, with no key and no slashing exposure). Late registration needed a finality gate before a late key could sign, new state and code. It conflicted with the goal that every candidate signs sometimes. EIP-8530 exits unregistered validators. Replaced on 2026-12-09 together with top N ([`d7bf14425`](https://github.com/ethlabs-org/consensus-specs/commit/d7bf14425f2fdc3c8660312a5f0c42647027f1e9)) | Only as a later fork's recovery path if a large class misses the fork; it would bring back the freeze and the gate |
| Late registration with no deadline, without a reserve | Same protection for slow contracts | Needs the upgrade to keep unregistered validators active, a post-fork registration path, and a finality gate on candidacy and proposing, so that a key is the same on every branch before it signs. Not restored | Yes, as about three self-contained pieces, if the registration window proves too short |
| Shared-key rule: validators with identical `0x02` credentials register one key and merge at the fork (`pq-fast/heze-shared-pq-key` @ `156660f3c`) | Key merge without an EL contract change | Upstream #5976 consolidation entries do the same with an explicit target; the owners chose upstream on 2026-12-09. See [maxeb-8192](2026-12-10-maxeb-8192.md) | Only as the fallback if #5976 misses the Heze freeze |
| Any leaf from a counter, no reserved range (upstream PQ) | Fewer constants; no fixed leaves to track | First set aside because a counter that starts at 0 re-signs the public proof of possession at leaf 0, and messages for system contracts are made by other tools than the validator client | Adopted later: `pq-orbit` now follows upstream, with the counter starting at leaf 1 |
| An absolute "never reuse a leaf" MUST | Simplest to state | Needlessly forbids resubmitting identical bytes, which is safe for a deterministic signer; the spec states the narrow rule plus a SHOULD | n/a |
| Signature-based RANDAO reveal | No VRF tree | XMSS signatures are not unique, so the reveal can be ground | No |
| Keep verifying BLS deposit signatures | Familiar | Proves nothing against the threat; failed every honest signature after the 36-byte root change | No |
| Stop deposits at the fork | No front-running surface | Breaks liquid-staking flows with a small first deposit and top-ups, and strands or burns ETH sent anyway; upstream keeps deposits | Only with a new deposit contract |
| Refund deposits to an existing name unless the withdrawal address matches | Closes theft without preregistration | Parked by the owners; EIP-8205 kept instead | Yes, about 17 lines |
| A 27-hour (256-epoch) withdrawal delay for unregistered validators instead of 2^14 epochs | Faster exit for stake caught at the fork | Follows EIP-8530; on the snapshot it would help 109 pending validators with 2,224 ETH | Low value |

## What it means for the spec

- The fork depends on the EIP-8483 contract and Heze freezing early enough for contract-held stake to upgrade.
  The spec cannot change who registers; it only states the consequence, which `fork.md` does.
- Leaf protection is a client requirement the beacon chain cannot check. A leaf-state record that moves with the key
  (keymanager import and export, an interchange format) is not specified anywhere yet.
- The registrations are read from the state the upgrade starts from, including unfinalized epochs. A registration
  rewritten after the last finalized checkpoint before the fork can name different keys on two branches; `fork.md`
  accepts this, and states that an upgrade activating only on a finalized epoch would close it. See
  [upgrade-boundary](2026-12-10-upgrade-boundary.md).
- Rewards for the validators that stay are in [rewards-and-issuance](2026-12-10-rewards-and-issuance.md); how they
  reach the core in [core-entry-and-churn](2026-12-10-core-entry-and-churn.md).

## Open questions

- Will Lido's vault, EigenPods, Rocket Pool and the smaller upgradeable families have a registration path in the
  state at the fork? Each one missed exits whole.
- Can contracts handle a protocol-forced full withdrawal at the fork plus 2^14 epochs? Lido's accounting oracle sanity
  check passed about 9,435 newly exited validators a day, against 152,382 in one epoch if the vault misses.
- Distributed validators had no leanXMSS key generation in December 2026; their keys cannot register.
- Open with the owners: an identical resubmission at a later slot currently restamps the registration, which exits a validator whose key was already finalized if the resubmission is not finalized by the upgrade. Whether a resubmission of the same bytes should keep the earlier slot is undecided.
- No standard format carries XMSS leaf state between clients or machines.
- No builder joins after the fork at this SHA: builders do not preregister, and a new builder exits at once. Builder
  entry with EIP-8205 builder preregistrations landed on `pq-orbit` after this SHA
  ([b98ed259c](https://github.com/ethlabs-org/consensus-specs/commit/b98ed259cbebf51954a08db3216d89f891a5e791) to
  [bda788d40](https://github.com/ethlabs-org/consensus-specs/commit/bda788d4083c74cf06d86acf4c46eed105f319e9), the
  head of `pq-orbit` on 2026-12-10); this record does not describe it yet.
- Should front-running of deposits without a stored preregistration stay accepted, given that a binding can itself be
  front-run in the same payload?
- With no reserved leaves, tools that sign exits or preregistrations outside the validator client must share the
  validator client's leaf record, or reuse a leaf.
