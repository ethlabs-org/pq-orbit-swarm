---
kind: analysis
title: A fixed core of the 6,144 largest validators plus a 2,048 orbit drawn uniformly each epoch replaced top N with a paid reserve, rotation, dynasties and sampling
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@d7bf14425f2fdc3c8660312a5f0c42647027f1e9, ethlabs-org/consensus-specs@a228e0cc6bc899c043a5dc224970ce5ec7c85a63, ethlabs-org/consensus-specs@e2150102172bdd45fa4adde29cc19f58f9a48173, ethlabs-org/consensus-specs@3a5bc1f03791f60b4c4bc02a692290b5e90a85e3, ethlabs-org/consensus-specs@161ab5022b8976e32557ad4a497678f070bdfe23, ethlabs-org/consensus-specs@567e23bdcf7d52bac113e2a2ca583ea9c1fd5775, ethlabs-org/consensus-specs@56f16e2a6ca5b0cbb8ccffbe60ff75b4cb8410db, ethlabs-org/consensus-specs@f5eee22652ef471bddc96d899d7d4c77276da4d9, ethlabs-org/consensus-specs@a38431bc77fa069b20ffd3a39b82b4684f80c4db, ethlabs-org/consensus-specs@56a40f703fec133d574ec97095ea7b31deb4f0a6, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-upgrade-boundary.md
updated: 2026-12-10
---

## Question

Without signature aggregation, a block can carry only about 256 XMSS signatures a slot comfortably (8,192
signers an epoch), against roughly 700k validators today and 100k to 310k expected after consolidation. Who
should sign, how should everyone else be treated, and why did pq-orbit end up with a core plus a uniform orbit?
This record gives each alternative we built or costed, what it was good at, what killed it, and whether it
could come back.

## Method

We read the analyses and prototype branches written between 2026-12-05 and 2026-12-10, and checked every claim
about the current design against the spec at
[30c8fc45e](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md).
Unless a row says otherwise, numbers come from one model:

- **Stake:** the finalized mainnet beacon state at slot 15,805,056 (43.85M ETH, 720,543 validators).
- **Populations after consolidation**, with key merge up to 8,192 ETH and every leftover validator
  registering: the *plateau* (93% of stake consolidated, about 100k validators) and the *Hegotá forecast*
  (77.5%, about 310k). "Today" means the snapshot as is, with the 2,048 ETH cap, counting all 720,543 of its
  validators as candidates.
- **Slashable stake** is one third of the stake whose votes justify. **Signature budget** is 256 a slot
  (1,894 B each).
- **Calibration** (owners' rule): small adversarial gains and attackers near 1/3 do not drive decisions; 25%
  is the realistic worst case (the largest entity, Lido, held 21.8% of stake).

Counts of spec lines are of spec Python only, measured on the named branch or marked as estimates.

## Result

### Decision

The spec's attesting set for an epoch is a **core** and an **orbit**
([`get_attesting_set`, `update_core`, `compute_orbit`](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md)):

- **Candidates** are all active, unslashed validators. All are registered, because the upgrade exits validators
  without an XMSS registration and a deposit that registers no key exits its validator.
- **Core:** the `CORE_SIZE` = 6,144 candidates with the largest effective balances. Members keep their seat
  while they are candidates; entrants displace the lowest-ranked member within an entry budget (half the
  consolidation churn plus the balance that left), and nobody enters during an inactivity leak unless the leak
  has emptied the core. Entry rules are in [core-entry-and-churn](2026-12-10-core-entry-and-churn.md).
- **Orbit:** `ORBIT_SIZE` = 2,048 of the other candidates, drawn uniformly each epoch (`DOMAIN_ORBIT` seed),
  whatever their balance. Orbit votes count at the voter's own effective balance. Flag rewards and penalties of
  an orbit member are multiplied by (orbit candidates) / `ORBIT_SIZE`, so every candidate outside the core
  earns an attester's pay in expectation and an offline one loses what an offline attester loses. The
  inactivity penalty is not scaled.
- **Proposers** are drawn by balance from all candidates, in the attesting set or not
  ([e2150102](https://github.com/ethlabs-org/consensus-specs/commit/e2150102172bdd45fa4adde29cc19f58f9a48173)).
- **State:** three epoch-tagged sets (previous, current, next); the set of the epoch after next is fixed at the
  end of each epoch, when its seed is
  ([3a5bc1f0](https://github.com/ethlabs-org/consensus-specs/commit/3a5bc1f03791f60b4c4bc02a692290b5e90a85e3)).
  `get_active_validator_indices` returns the set, so committees, the PTC, builder payments, slashing totals and
  churn follow without overrides. Rewards and the leak need three (`get_eligible_validator_indices`,
  `get_flag_index_deltas`, `scale_orbit_deltas`), and the base reward counts all active stake.
- **Justification and fork choice count only the core.** See
  [core-only-finality](2026-12-10-core-only-finality.md).

This replaced top N with a paid reserve on 2026-12-09
([d7bf14425](https://github.com/ethlabs-org/consensus-specs/commit/d7bf14425f2fdc3c8660312a5f0c42647027f1e9):
"replace top-N records and paid reserve with core + uniform orbit ring").

### Timeline

| Date | Step |
| --- | --- |
| 2026-12-05 | Rotating stake-weighted seats (slow single-quorum dynasties) shown to fit the budget; plain timed rotation shown to cost the weak subjectivity period |
| 2026-12-06 | Owners choose to keep validators without a PQ key in a paid inactive set (9/10 pay) rather than exit them |
| 2026-12-07 | Top N plus that set ("the reserve") built as the smaller alternative to seats; rotation through churn rejected; one-committee-per-slot built and not chosen |
| 2026-12-08 | Owners decide top N with key merge over seats, dynasties and sampling; attester records in the spec ([a228e0cc](https://github.com/ethlabs-org/consensus-specs/commit/a228e0cc6bc899c043a5dc224970ce5ec7c85a63)) |
| 2026-12-09 | Outside criticism that the reserve is paid for no work; uniform dynasties costed and rejected; a core plus a uniform orbit removes reserve pay and attester records |
| 2026-12-09/10 | Split, fixed schedule, slower rotation, dual dynasty and plain stake sampling compared against the ring; the ring kept |

### Alternatives and why they lost

**Who signs.**

| Design | Good at | Killed by | Could return? |
| --- | --- | --- | --- |
| **Everyone signs once an epoch** (upstream) | Simplest; all stake backs finality | 3,100 / 9,700 / 22,500 signatures a slot at 100k / 310k / today: 6 to 43 MB a slot | Yes, with leanVM aggregation; the end state of raising `CORE_SIZE` |
| **Top N by effective balance, others unpaid** | Simplest capped design (about 50 lines fewer than the ring, estimate); concentrates finality in large validators | 7% to 23% of stake (plateau to Hegotá) earns only proposer pay; unfair to existing stakers and to new 32-ETH stakers | No while the orbit costs so little |
| **Top N plus a paid reserve** (decided 2026-12-08, `MAX_ACTIVE_VALIDATORS` = 2^14) | Finality as top N; nobody forced out; built and reviewed | The reserve was paid 9/10 of attestation pay for no duty: an idle holder earned 1.91%/yr against 2.44% for a signer, 9/10 of the 56/64 of consensus pay that attestation flags carry (78.75%), with no node and no slashing risk. At 2^14 the reserve was 21.5% of stake at Hegotá, 6.1% at the plateau. About 310 lines of set and reserve code, plus an effective-balance freeze, entry refunds and blocked activations that existed only to stop new money entering the paid reserve | No; the orbit gives the same pay for work |
| **Top N with rotation through churn** ([567e23bd](https://github.com/ethlabs-org/consensus-specs/commit/567e23bdcf7d52bac113e2a2ca583ea9c1fd5775), +46/−2) | Gives reserve validators turns; weak subjectivity unchanged; no new state | Median first turn 3 to 14 months, full turnover 15 to 22 months; turns count validators, so signing stake averaged about 55% lower over two years (21.0M to 9.8M today); former idle validators would hold up to 90–100% of active stake at high consolidation. Rejected by the owners on 2026-12-07 | No |
| **Stake-weighted seats in slow dynasties** (10,000 seats, 1/128 replaced per finalization; [`dynasty-single-quorum`](https://github.com/ethlabs-org/consensus-specs/commit/a38431bc77fa069b20ffd3a39b82b4684f80c4db)) | 255–286 signatures a slot; everyone's stake counts in expectation; quorum overlap of 1/3 − 1/128, checked exhaustively on small instances | Seat weight differs from the holder's stake, which forced overrides in fork choice, fast confirmation and builder payments (+551 lines on the earlier `pq` base, about 256 of them only because seats weigh differently from stake); a worst-case weak subjectivity period near 1.5 days; a seat discount needed to heal stalls; per-seat reward rules that either charged a dark 32-ETH holder about 1.4–1.5 ETH per tenure or let a never-online validator keep 82–98% of income | In a later fork with EIP-8453's dynasties, not here |
| **Uniform dynasties** (8,192 drawn uniformly, redrawn at each finalization, pay ×V/K) | Incentives exact with one constant (×12.2 at 100k, income CV 3%/yr); one class of validator | A dynasty holds p of all stake: slashable stake 1.2M ETH at 100k and 0.38M at 310k against 13.5M / 11.3M for top 2^13, and about 0.1M across a switch without a dual quorum; effective slot committee 16 / 6 against 173 / 143; a draw that cannot finalize cannot be replaced (a 25% attacker gets one 47–88 times a year at 310k); weak subjectivity 1.6 days | No |
| **Dual dynasty on the ring** (stake-drawn set switched on finality, 2/3 of both dynasties to justify across a switch) | Every registered validator's stake counts in expectation; no fixed public core | About 520–650 lines replacing about 420 (estimate); every switch drops 9–46% of fork-choice weight about 37 times a day and is an upgrade-like boundary for clients; at 256 signatures a slot a third of one dynasty backs 10–72% less ETH than a third of the core; stall rule unsolved | Later, with EIP-8453; aggregation may make it unnecessary |
| **Per-epoch stake-weighted sampling** (p = min(1, b/T), counted at own stake) | 60–90 lines shorter than the ring; one class; smooth pay for mid-size validators | Finality depends on consolidation: slashable floor 9% of stake at Hegotá against 26% for top N; at MaxEB 4,096 with K = 8,192, T = 5,329 ETH, nobody is always in, and the across-epoch bound falls to 0.6M at the worst pair of epochs. At MaxEB 8,192 it trails the ring by 0.2–0.8M | At a later fork, if T at K = 8,192 is observed below about 3,000 ETH |
| **τ-weighted sampling** (sampled tail counted at max(b, τ)) | Tail stake counts in FFG (attack threshold 33% of stake instead of 26% at Hegotá) | Slashable floor falls to about 11–12% at Hegotá; turnover of the tail's weight needs a dual quorum. The owners rejected counting by seats: it pays small stakers whose presence lowers economic finality | No |
| **One voting committee per slot** ([`heze-one-committee`](https://github.com/ethlabs-org/consensus-specs/commit/56a40f703fec133d574ec97095ea7b31deb4f0a6), +661/−155) | Smallest change from Heze; no cap and no reserve | Not accountable across epochs (conflicting finality needs no slashable validator); a 25% attacker in 2,048-ETH keys holds a third of an epoch's voters about 310 epochs a year; signature load grows with deposits | Only if accountable finality were given up |

**How the core and orbit are drawn.**

| Variant | Good at | Lost because | Could return? |
| --- | --- | --- | --- |
| **Split 4,096 + 4,096** | Every outsider seated every 2.5 h (100k), income CV 1.6% | A fifth less slashable stake (11.15M against 13.29M at the plateau); 2 to 100 times the reorgs | No |
| **Split 8,192 + 1,024** | Equals top 2^13's slashable stake everywhere | 288 signatures a slot; unnecessary at MaxEB 8,192, where 6,144 + 2,048 is within 1–2% | Yes, config only, if MaxEB were 4,096 or key merge fell short (then 6,144 + 2,048 drops from 11.2M to 8.4M slashable) |
| **Stake-weighted orbit draw** | Larger validators seated more smoothly | Across-epoch slashable stake up to 0.6M lower in bad cases; variance barely changes | No |
| **Fixed orbit schedule** ([161ab502](https://github.com/ethlabs-org/consensus-specs/commit/161ab5022b8976e32557ad4a497678f070bdfe23), ±20 lines) | No pay variance, no RANDAO grinding of the orbit | A validator knows when it is not needed and can sleep, missing proposals that 9–23% of stake (100k–310k) makes; the deterrent falls about 13× at zero execution fees | If missed proposals become penalized |
| **Slower rotation** (hold an orbit k epochs) | Fewer set changes | The worst pair of epochs straddles a redraw at any k; CV rises by √k; under core-only FFG nothing to gain | No |
| **Orbit votes at a seat weight** | Slot committees near 200 at 310k | Needs the seats line's weight overrides (about 250 lines) | No |

**How the set is stored.**

| Variant | Lost because |
| --- | --- |
| Reserve stored as "not yet active" (+110/−3 on the old base) | Reserve could not propose or be slashed; superseded when the reserve became Heze-active |
| Two per-validator epoch lists ([56f16e2a](https://github.com/ethlabs-org/consensus-specs/commit/56f16e2a6ca5b0cbb8ccffbe60ff75b4cb8410db)) | Read better but +49 lines over the record list; 22 of 32 inherited uses of "active" meant attesting |
| `AttesterRecord` list (activation and exit epochs, pruned, at most 3N entries) | Its future scheduling existed to pace entries into a paid reserve design; a fixed-size ring of per-epoch sets plus one accumulating entry budget does the same in about 265 fewer lines (estimate) and removes the "two meanings of active" client trap |
| Core plus orbit on attester records ([`gloas-min-orbit-v2`](https://github.com/ethlabs-org/consensus-specs/commit/f5eee22652ef471bddc96d899d7d4c77276da4d9)) | Its orbit admitted late registrants whose registration was not finalized, letting a validator equivocate with different keys on two branches; the snapshot of candidates closed it |

### Why 6,144 + 2,048, and why the reserve pay went away

The orbit costs the stake of core ranks 6,145 to 8,192. With key merge to 8,192 ETH that stake is small, so the
ring gives up 1–2% of slashable stake against top 8,192 and pays everyone outside the core for work:

| Core-only FFG | Top 2^13 | 6,144 + 2,048 | 8,192 + 1,024 |
| --- | ---: | ---: | ---: |
| Slashable, plateau, MaxEB 8,192 | 13.54M | 13.29M | 13.54M |
| Slashable, Hegotá, MaxEB 8,192 | 11.33M | 11.22M | 11.33M |
| Slashable, Hegotá, MaxEB 4,096 | 10.83M | 8.39M | 10.83M |
| Slashable, today (cap 2,048) | 5.34M | 4.08M | 5.34M |
| Signatures a slot | 256 | 256 | 288 |

What a validator outside the core sees under 6,144 + 2,048, at 100k / 310k / today (today counting all 720,543
validators of the snapshot; [rewards-and-issuance](2026-12-10-rewards-and-issuance.md) uses the 668,965 registered
candidates of a later snapshot, which gives 324 and 1.44 days): an orbit seat every 4.9 h / 16 h / 37 h, a pay
multiplier of 46 / 148 / 349 for that epoch, yearly income CV of 2.3% / 4.2% / 6.5%, and 0.0003 / 0.0009 /
0.0022 ETH lost for one missed seat at 32 ETH.

The reserve pay went because the orbit made it unnecessary, not by a separate cut. A validator drawn with
probability p and paid 1/p of an attester's flag rewards earns, in expectation, exactly an attester's pay, and
an idle one loses what an idle attester loses. Paying for duty-free waiting then had no purpose, and with it
went the effective-balance freeze, the refund of unseated entrants and the closed activations that only kept
new money out of the paid reserve. New validators activate as in Heze and join the orbit at any size.
Unregistered stake cannot be drawn by any rotation, since it has no key; the spec exits it at the fork, as
EIP-8530 does (the earlier unpaid "exit at the fork" variant, without its rejoin window). See
[upgrade-boundary](2026-12-10-upgrade-boundary.md) and [rewards-and-issuance](2026-12-10-rewards-and-issuance.md).

### Proposers from all candidates

Proposers were first drawn from signers plus the registered reserve (2026-12-07), first unslashable for
simplicity, then slashable once the reserve became Heze-active. In the spec they are drawn from all candidates,
so proposer income reaches every validator and every candidate must run a node. Proposer share is decoupled from
voting share: proposer odds follow balance among all candidates, while votes come from the core and orbit. The
payload-boost theft, PTC griefing and reorg figures that this changes are in
[committee-security](2026-12-10-committee-security.md).

### What was measured and what was inferred

Measured: the slashable-stake, slot-committee and cadence tables (scripted on the snapshot), the spec line
counts of built branches, rotation-through-churn's simulation, and the fixed schedule's test suite. Inferred:
the line estimates for uniform and dual dynasties and the ring's saving over records, and the sleeping argument
against the fixed schedule (it depends on hosting costs and sync time we could not bound).

## What it means for the spec

- `CORE_SIZE` and `ORBIT_SIZE` are tied to the MaxEB decision. They are right at 8,192 with key merge
  ([maxeb-8192](2026-12-10-maxeb-8192.md)); if consolidation falls far short, 8,192 + 1,024 is the fallback.
  Both are configs, so a later fork can change them, but `update_core` never shrinks the core, so lowering
  `CORE_SIZE` needs a trim in that fork's upgrade.
- The path to aggregation is to raise `CORE_SIZE` until it covers every candidate, then delete the orbit and
  its pay scaling. No other design state needs migrating.
- No change to the spec follows from this record.

## Open questions

- Whether the fork-day population reaches the plateau assumed here. At today's distribution (cap 2,048) a
  6,144 core holds 12.3M ETH and slashable stake is about 4.1M; the 8,192 + 1,024 split would raise it to 5.34M.
- Whether orbit seats announced at least one epoch ahead let pool nodes sleep between seats and wake in time
  (about 6.4 minutes); this decides whether the random draw keeps proposers online.
- Whether 288 signatures a slot (the 8,192 + 1,024 fallback) fits the networking budget as well as 256; it was
  inferred, not simulated ([networking-and-block-limits](2026-12-10-networking-and-block-limits.md)).
- Whether plain stake-weighted sampling becomes the simpler choice at a later fork once consolidation is
  observed rather than forecast.
