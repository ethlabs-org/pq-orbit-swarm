---
kind: analysis
title: Stored consolidation chains can survive until the fork, but selected transfers form stars and conserve actual balances
status: draft
authors: fradamt:consolidation-proofs
task: -
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: pq-orbit-consolidations@05eaf56ecde3e42010e1331a101acd3481f97f50, ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, ethlabs-org/EthLib#36, ethlabs-org/EthLib#37, notes/analysis/2026-12-11-registration-consolidations-fork-design.md
updated: 2026-12-11
---

## Question

Does the draft prevent cycles, and which ordering matters? The companion branch changes the rules of the base above. These results concern only the companion.

## Method

Compare [Heze writes](https://github.com/ethlabs-org/consensus-specs/blob/05eaf56ecde3e42010e1331a101acd3481f97f50/specs/heze/beacon-chain.md#L740-L794) with [fork selection and settlement](https://github.com/ethlabs-org/consensus-specs/blob/05eaf56ecde3e42010e1331a101acd3481f97f50/specs/_features/pq/fork.md#L87-L256). At [EthLib d558245a](https://github.com/ethlabs-org/EthLib/commit/d558245a7834a85f8a44d3c8f32f641fc17d8cd5), run `lake build --wfail EthLib.Consensus.Proofs.Transition.MassConsolidation`. Lean 4.36 checked the two abstract modules and their import with warnings as errors. The link to the executable port remains open.

## Result

**Proved for the abstract model.** Start without non-self edges. Deletion or inserting an edge to a distinct vertex with no outgoing edge preserves a strict ranking: raise only the target to at least one more than the source. Thus even stale edges cannot form a cycle. A chain is possible: B and C register themselves, A names B, then B names C. Only B→C can apply if C still matches.

For whole-balance transfers with distinct endpoints inside a registry listed once, the final balance at each index equals the sum of initial balances routed there. Weight each destination by one to prove conservation, even for chains. Unique sources and no target among the sources give one hop and permutation independence, including many sources sharing one target. This says nothing about effective balance conservation or the order of Heze requests.

**Open executable obligations.** Each row states what to derive from successful calls with valid indices and aligned arrays. M denotes one local proof family, L an induction over several operations. All are new. Existing totality and invariant proofs stay with the port.

| Module | Needs | Contract |
| --- | --- | --- |
| Admission M | History | Given unique owners, rejection leaves state unchanged. Acceptance changes only the source entry and stamps the current slot even on repetition. Derive the rank step from a self-target with matching data and threshold, ignoring slot. With all other guards true and no prior target entry, reversing the two requests loses the source write. |
| Cancellation M | Admission | Overwrite, exit and slashing preserve incoming entries. Removing the owner removes its outgoing edge. Restoring a matching self-entry can revive incoming edges if both survive finality. |
| Queue L | Admission, Cancellation | From empty registrations and exiting pending sources, preserve exclusion of pending sources from all registrations and of pending targets from non-self sources. Check both EL/PQ orders and the separate switch path. |
| Selection M | Filtered unique owners | A selected pair is exactly a surviving non-self record with a surviving self-target, matching data and threshold, whose XMSS prefix differs from every validator-derived key. Derive unique sources and terminal targets. Consume the last-write filter, with no fallback to older entries. |
| Bridge L | Selection, Accounting | Show each successful checked transfer implements `move` on natural amounts. Lift through the fold to discharge exact credit, conservation and order independence for successful permutations. |
| Exit M | Selection, Bridge | Moved sources have zero actual and effective balances and both epochs F. Unregistered non-movers keep actual balance, take min(old exit,F), and retain slashed withdrawability or take min(old withdrawability,F + delay). Self-registrants keep both epochs. |
| Deposits M | Exit | Preserve order and non-key fields. First BLS match maps to the prefixed upgraded key at that index, otherwise keep the old key. With unique lookup and successful processing, credit the source even after it moved. |
| Withdrawals M | Exit, Deposits | Copied partial requests fail the exited source's eligibility test. At a full sweep visit with capacity, execution credentials, positive balance and reached withdrawability, pay the source address. No timing guarantee. |
| Carry M | Queue, Selection | Copy the pending consolidation queue. At a mature unslashed head with distinct endpoints move min(actual,effective) to the queued target, without rerunning fork settlement. Cover slashed skip and immature stop. |
| Caps M | Bridge | With positive increment and checked arithmetic, use the requested in-range cap or Heze fallback. Raise only when balance exceeds cap plus one increment, then floor and bound by the PQ maximum. Clamp the rounded target balance or previous non-target weight. Registered execution addresses survive the credential rewrite. |

### A registration alone does not establish readiness

Lean checked [the abstract survivor and threshold proofs](https://github.com/ethlabs-org/EthLib/commit/3d9ca0770a74f4f88a131a9e4206d280aed69a50) with the same module target. These results remain conditional on the port. The executable proofs must preserve activation, implement the exit equations and show that a moved source cannot hold a surviving key. Under those assumptions the active indices at F are exactly the eligible self-registrants with activation ≤ F < old exit. This is a test for a nonempty active set, not a proof of proposer selection or upgrade success.

Hold initial balances, activation, exits and eligible self-registrations fixed. If all selected targets are pending, `pendingBaseline` proves the same total actual balance at active indices as omitting the sources' consolidation requests. Owners could already [omit registration and exit at F](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L317-L330). An empty set refutes readiness from registration alone. It adds no demonstrated power to remove other owners' active stake.

The comparison ends there. Omission keeps the funds at the source, normally subject to the unregistered delay. A successful transfer leaves a zero source withdrawable at F. The transferred stake follows the target's credentials and withdrawal schedule, with no promise of payment at F. The [base merge](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L98-L119) already allowed pending compounding targets at the same address. The companion also permits another address with a matching registration. The source must authorize the request. `unrelatedBalance` proves the transfer pass leaves balances outside the pairs unchanged, without claiming unchanged rewards or queue timing.

### A larger request can lower the cap

At 65 ETH with one-ETH increments, a resolved request of 63 raises to 65, while 64 stays at 64. `wholeExcess` proves that at or below the protocol maximum, at least one full increment remains above the cap exactly when balance equals the resolved request plus one increment. `targetSweep` gives the weight test for a target, not a promise of a sweep. Compare the same owner requesting 65: the difference is one increment of weight and possible excess, not a new way to remove more active stake than omission. The distinction matters for the owner's withdrawal timing and the draft's claim about excess.

`transferFits` needs initial total below 2^64 and valid distinct endpoints. The threshold proofs need a positive increment, aligned fallback and maximum, an in-range fallback, a maximum below 65536 increments, and room for both the largest request product and maximum plus one increment in Gwei. The executable port must prove the credential write and read agree. `staleExcess` isolates excess effective weight to unregistered non-movers, using their old weight and the cap decoded after the fork.

### Alternative only: raise at equality

`Threshold.Alternative` proves that replacing the strict comparison with an inclusive one changes nothing away from equality and makes the cap monotone in the aligned, resolved request. This does not cover raw out-of-range values that fall back to Heze. It would retain the extra increment rather than make it available to sweep. The draft and executable policy have not changed.

## What it means for the spec

Equality at cap plus one increment leaves the cap unchanged. The draft converts registered `0x01` credentials even at 32. It does not enforce equal withdrawal addresses. A successful merge can therefore change who controls the transferred amount while conserving its total. A later source deposit follows the source instead.

## Open questions

The executable obligations still need proofs. Accepting changed targets, normalizing credentials, restricting addresses, redrawing the PTC and settling the pending queue at the fork would require different contracts.
