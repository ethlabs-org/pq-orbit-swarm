---
kind: analysis
title: pq-orbit signs with leanXMSS keys registered in Heze, lets a core of the 6,144 largest validators decide finality and fork choice, and pays everyone else through a 2,048 orbit drawn uniformly each epoch
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethlabs-org/consensus-specs@2bd5af7172e96eff235714486e67532d2408b818, ethlabs-org/consensus-specs@61d4f90e900b4efb9ff7a974cc2b4562dc2caa19, ethereum/consensus-specs#5982, ethereum/consensus-specs#5976, ethereum/consensus-specs#5975, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-open-questions.md
updated: 2026-12-11
---

## Question

What is pq-orbit, why does it look the way it does, and where is the evidence for each choice? This record is the
entry point to the design records: it states the design at the spec head, the constraints that shaped it, the
headline numbers, and which record to read for each decision, including the designs that lost.

## Method

This record and the ones it links distil the design work behind
[ethereum/consensus-specs#5982](https://github.com/ethereum/consensus-specs/pull/5982) from 2026-12-05 to 2026-12-10:
analyses, simulations, prototype branches and independent reviews. Every statement about the current design was
checked against the spec at
[30c8fc45e](https://github.com/ethlabs-org/consensus-specs/tree/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq)
(`specs/_features/pq/` on `pq-orbit`). Where an older analysis disagrees with the spec, the spec wins and the record
says so.

Terms used across the records:

| Term | Meaning |
| --- | --- |
| F | The upgrade epoch (`PQ_FORK_EPOCH`); F−1 is Heze's last epoch |
| Candidate | An active, unslashed validator. All candidates hold an XMSS registration, since the upgrade exits the rest |
| Core | The `CORE_SIZE` = 6,144 candidates with the largest effective balances, changing only within an entry budget |
| Orbit | `ORBIT_SIZE` = 2,048 other candidates, drawn uniformly each epoch with the `DOMAIN_ORBIT` seed |
| Attesting set | Core plus orbit of an epoch; what `get_active_validator_indices` returns in PQ |
| Snapshot | The finalized mainnet beacon state at slot 15,805,056 (2026-12-05, 43.85M ETH, 720,543 validators), the input to most numbers |
| Hegotá forecast | The snapshot with 77.5% of stake consolidated by key merge to 8,192 ETH, about 310k validators |
| Plateau | The same with 93% consolidated, about 100k validators |
| Calibration rule | The owners' rule that small adversarial gains, or attacks needing about 30% of stake or more, do not drive decisions |

## Result

### The constraints

- **Emergency scope.** pq-orbit is the smallest upgrade from Heze that moves validator and builder signatures to
  leanXMSS, for the case where BLS must be retired before full post-quantum consensus (with leanVM aggregation) is
  ready. It must be shippable a few weeks after Hegotá, so it is a small diff on Heze, and it follows upstream
  wherever upstream already has a mechanism (EIP-8483 registrations, EIP-8530's exit of unregistered validators,
  #5976's consolidation entries, Gloas deposit handling). Every deviation needs a stated reason.
- **No aggregation.** A leanXMSS signature is 1,894 bytes and cannot be aggregated without leanVM. Blocks and gossip
  carry about 256 signatures a slot comfortably, so about 8,192 validators can sign each epoch, against roughly
  700k validators today and 100k–310k expected after consolidation
  ([networking-and-block-limits](2026-12-10-networking-and-block-limits.md)).
- **Minimal staker disruption.** A registered validator earns an attester's pay in expectation: in the core every
  epoch, outside it in the epochs it is drawn into the orbit. An unregistered one is exited at the fork, and 0x00
  stake stays locked until a later fork can recover it.

### The design at 30c8fc45e

| Piece | What the spec does | Why | Record |
| --- | --- | --- | --- |
| Keys | XMSS keys and VRF roots of existing validators come from Heze's EIP-8483 registrations (0x01 and 0x02 since #5975), and those of validators created after F from their XMSS-prefixed deposit; since [`61d4f90e9`](https://github.com/ethlabs-org/consensus-specs/commit/61d4f90e900b4efb9ff7a974cc2b4562dc2caa19) (upstream PQ's EIP-8530 key model) the upgrade puts each registered key into the validator or builder record, gives unregistered ones a legacy key derived from their BLS key, and drops the registration lists; deposits and execution-layer requests name validators by `XMSS_DEPOSIT_PREFIX` followed by the key; 144-bit leanXMSS, 36-byte keys | Follows upstream PQ; every signature is checked against the key in the record | [keys-and-registration](2026-12-10-keys-and-registration.md) |
| Unregistered stake | Exited at F with no churn, withdrawable 2^14 epochs later | No key, so it cannot sign; a paid reserve for it was dropped | [keys-and-registration](2026-12-10-keys-and-registration.md), [attesting-set-alternatives](2026-12-10-attesting-set-alternatives.md) |
| MaxEB | `MAX_EFFECTIVE_BALANCE_PQ` = 8,192 ETH, reached by a churn-free key merge at F (#5976-style consolidation entries) or a stored cap of 2,048–8,192 in new 0x02 deposits; every other 0x02 validator stays at 2,048 with today's sweep, 0x01 at 32 | 6,144 seats can then hold all consolidated stake | [maxeb-8192](2026-12-10-maxeb-8192.md) |
| Attesting set | Core of the 6,144 largest candidates plus an orbit of 2,048 drawn uniformly each epoch; three epoch-tagged sets in the state, fixed two epochs ahead | Concentrates finality in the largest validators within the signature budget, while every candidate signs sometimes | [attesting-set-alternatives](2026-12-10-attesting-set-alternatives.md) |
| Core entry | Leavers drop; entrants enter largest first within half the consolidation churn plus the balance that left; no entry during a leak unless the core emptied; ties at the cut broken by a hash of the epoch's orbit seed | Churn-bounded change keeps the weak subjectivity period at about 5 days; ties rotate instead of favouring low indices | [core-entry-and-churn](2026-12-10-core-entry-and-churn.md) |
| Finality and fork choice | Only the core's votes count, for justification, fork choice, proposer boost and fast confirmation | Accountable safety becomes a third of the core with no orbit term; a redraw cannot flip justification | [core-only-finality](2026-12-10-core-only-finality.md) |
| Rewards | Weights 15/26/15/8 (source, target, head, proposer; 15/27/14/8 until 2bd5af717); orbit deltas scaled by candidates outside the core over orbit size; base reward over all active stake; proposers drawn from all candidates | Every candidate earns an attester's pay in expectation and issuance stays on the curve | [rewards-and-issuance](2026-12-10-rewards-and-issuance.md) |
| Network and blocks | Raw signatures, one attestation subnet, at most 1,024 signatures per block counting attester slashings; PTC of 128 with a 40% payload vote margin | Every node with validators needs every vote anyway; 0.48 MB normal and 1.94 MB worst blocks | [networking-and-block-limits](2026-12-10-networking-and-block-limits.md), [committee-security](2026-12-10-committee-security.md) |
| Upgrade | F−1 written as an empty attesting set; F's core is the top 6,144 with no budget and F+1 keeps it; proposer lookahead recomputed; exit queue restarts, consolidation queue carried; clients must not reuse pre-upgrade committee caches for epochs from F | F−1 belongs to Heze; nothing enters without a budget twice | [upgrade-boundary](2026-12-10-upgrade-boundary.md), [client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md) |

### Headline numbers

| | Today's credentials | Hegotá forecast | Plateau |
| --- | ---: | ---: | ---: |
| Core stake | 12.25M ETH | 33.66M | 39.87M |
| Accountable safety, a third of the core | 4.08M | 11.22M | 13.29M |
| Weak subjectivity period at 30c8fc45e | 4.80 days | 5.10 | 5.13 |
| A candidate outside the core is drawn into the orbit every | 1.44 days | 0.65 | 0.20 |

The first three rows use the 2026-12-05 snapshot: "today's credentials" keeps all 720,543 validators as they are,
at the 2,048 cap, and the forecasts apply key merge to 8,192 ETH. The last row uses the registered candidates of a
2026-12-09 snapshot (668,965 / 304,367 / 97,684), where owners' `0x02` stake is merged to 8,192 ETH at the fork in
every column ([rewards-and-issuance](2026-12-10-rewards-and-issuance.md)); counting all 720,543 validators as
candidates instead gives 349 epochs (1.55 days).

- **Committee security.** At MaxEB 8,192 an attacker that packs its stake into 8,192-ETH validators holds a third of
  one slot committee once a year with about 16% of the vote at the Hegotá forecast, whatever the set design, and with
  12–15% while honest validators stay unconsolidated; 8,192 is the ceiling for count-sampled committees
  ([committee-security](2026-12-10-committee-security.md)).
- **Decentralization.** The core's Nakamoto coefficient at a third is 2 with Lido as one entity and 2–5 by operator
  (2 only if Lido's vault misses the fork); core size from 4,096 to 16,384 moves it by at most one
  ([nakamoto-coefficient](2026-12-10-nakamoto-coefficient.md)).
- **Exits at the fork.** Between 0.32M ETH (every class that can register does) and 14.04M (only EOAs and wallets
  register) is exited at F, depending on whether pools such as Lido, EigenPods and Rocket Pool have a working
  registration path in time ([keys-and-registration](2026-12-10-keys-and-registration.md)).
- **Clients.** No client is blocked; the risk sits in caches carried across the upgrade
  ([client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md)).

### How the design got here

| Date | Step |
| --- | --- |
| 2026-12-05 | Signature budget fixed at about 256 a slot; stake-weighted rotating seats shown to fit it |
| 2026-12-06 | PTC of 128 with the 40% payload vote margin; calibration rule set |
| 2026-12-07 | Top N signers plus a paid, non-signing reserve built as the smaller alternative to seats; rotation through churn rejected |
| 2026-12-08 | Top N with key merge chosen over seats, dynasties and stake-weighted sampling |
| 2026-12-09 | The reserve criticized as pay for no work; the core plus a uniform orbit replaces it and the per-validator attester records; #5976 chosen for key merge |
| 2026-12-10 | Core-only finality and fork choice; 144-bit leanXMSS; one subnet; RANDAO tiebreak; 15/27/14/8 weights; 0x02 switch raise dropped; stored cap floored at 2,048 |
| 2026-12-11 | Weights re-decided as 15/26/15/8: the sync committee's 2/64 go to source and head, target back at Altair's 26 |

Each dropped design, with what it was good at and what killed it, is in
[attesting-set-alternatives](2026-12-10-attesting-set-alternatives.md) and the "Alternatives" sections of the other
records; [LESSONS.md](../../LESSONS.md) lists them in short form.

### Reading map

- Start here, then [attesting-set-alternatives](2026-12-10-attesting-set-alternatives.md) for why core plus orbit.
- Security: [core-only-finality](2026-12-10-core-only-finality.md),
  [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md),
  [committee-security](2026-12-10-committee-security.md),
  [nakamoto-coefficient](2026-12-10-nakamoto-coefficient.md).
- Mechanisms: [maxeb-8192](2026-12-10-maxeb-8192.md), [core-entry-and-churn](2026-12-10-core-entry-and-churn.md),
  [rewards-and-issuance](2026-12-10-rewards-and-issuance.md),
  [keys-and-registration](2026-12-10-keys-and-registration.md),
  [networking-and-block-limits](2026-12-10-networking-and-block-limits.md).
- The fork itself: [upgrade-boundary](2026-12-10-upgrade-boundary.md),
  [client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md).
- What is not settled: [open-questions](2026-12-10-open-questions.md).

### Spec rationale by function

The spec keeps one or two sentences per function, as upstream specs do. The reasoning behind each rule, its edge
cases and its history are in one record per spec file:
[beacon-chain](2026-12-10-spec-rationale-beacon-chain.md), [upgrade](2026-12-10-spec-rationale-fork.md),
[fork choice](2026-12-10-spec-rationale-fork-choice.md), [p2p](2026-12-10-spec-rationale-p2p.md) and
[validator](2026-12-10-spec-rationale-validator.md).

## What it means for the spec

Nothing new: this record describes the spec at 30c8fc45e. Several fixes for the upgrade boundary exist on public
trial branches of ethlabs-org/consensus-specs and await an owner's decision; they are listed in
[upgrade-boundary](2026-12-10-upgrade-boundary.md) and [open-questions](2026-12-10-open-questions.md).

## Open questions

Collected in [open-questions](2026-12-10-open-questions.md). When a record here changes because the spec moved, its
`spec` field and `updated` date change with it, and this overview is updated to match.
