---
kind: analysis
title: Stored consolidation chains can survive until the fork, but selected transfers form stars and conserve actual balances
status: draft
authors: fradamt:consolidation-proofs
task: -
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: pq-orbit-consolidations@05eaf56ecde3e42010e1331a101acd3481f97f50, ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, ethlabs-org/EthLib#36, notes/analysis/2026-12-11-registration-consolidations-fork-design.md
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

## What it means for the spec

Equality at cap plus one increment leaves the cap unchanged. The draft converts registered `0x01` credentials even at 32. It does not enforce equal withdrawal addresses. A successful merge can therefore change who controls the transferred amount while conserving its total. A later source deposit follows the source instead.

## Open questions

The executable obligations still need proofs. Accepting changed targets, normalizing credentials, restricting addresses, redrawing the PTC and settling the pending queue at the fork would require different contracts.
