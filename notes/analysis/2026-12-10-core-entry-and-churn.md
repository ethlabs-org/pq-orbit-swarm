---
kind: analysis
title: The core changes only within an entry budget of half the consolidation churn plus the balance that left, with ties broken by the orbit seed, which bounds the weak subjectivity period at about 5 days
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@a8b0e5ed63eca81e03eada2e77130bee3a79f6e1, ethlabs-org/consensus-specs@0067c1d0b230c8ff7331807c8918615a0167fd30, ethlabs-org/consensus-specs@e9682eb092a2eec899c23cfcc6b29febd8443f16, ethlabs-org/consensus-specs@5c920fa96b49ebfc7a82ab1d47891960170ab6fc, ethlabs-org/consensus-specs@413a4c0762daefa632f9af453c5b374b7d0954e7, ethlabs-org/consensus-specs@908b1f7b041716519a79eb86b502f2034c4fc8e6, ethlabs-org/consensus-specs@9be8811ecaebf74b28686cd5eb408c1abd255415, ethlabs-org/consensus-specs@ded0319a712e475e2fe21a33473ff10299a91ce5, ethlabs-org/consensus-specs@fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-upgrade-boundary.md, ethlabs-org/consensus-specs@f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef
updated: 2026-12-11
---

## Question

The core, the 6,144 candidates with the largest effective balances, is the only stake whose votes justify and
count in fork choice. How does it change from epoch to epoch and at the fork, how fast can it turn over, and what
does that do to the weak subjectivity period?

## Method

- Read at `30c8fc45e`:
  [beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md)
  (`process_attesting_set_update`, `get_attesting_candidates`, `update_core`, `get_core_rank`, `get_core_entrants`,
  `can_enter_core`, `enter_core`, `get_core_entry_churn_limit`),
  [fork.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/fork.md)
  (`compute_upgrade_attesting_set`) and
  [weak-subjectivity.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/weak-subjectivity.md).
- Two independent pyspec reviews on the minimal preset. The first ran 40 epoch transitions with 64 validators all
  at 8,192 ETH (every candidate tied), a core of 48 and an orbit of 8, recording the budget, the set fixed with the
  candidates in 12 random orders, and the set fixed with each recent RANDAO mix perturbed or the epoch's last block
  withheld; and 24 random RANDAO histories through the upgrade. The second reran the upgrade cases on 192 runs
  (tied, partly tied, untied above the cut, and a merge target lifted at the epoch after the fork).
- Mainnet arithmetic on a snapshot at slot 15,836,224 (2026-12-09), at three candidate populations from our
  consolidation forecast, every class that can register having registered, and every owner merging its `0x02` stake
  into validators of up to 8,192 ETH at the fork: "today, merged" (no further conversion to `0x02`; 668,965
  candidates), 77.5% of stake in `0x02` (the Hegotá forecast, 304,367) and 93% (the plateau, 97,684). T is the stake
  of the attesting set (core plus expected orbit), which every churn limit counts. "Today, merged" is not the
  "today's credentials" of [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md) and
  the overview, which keeps every validator as it is at the 2,048 cap (core 12.25M ETH); see below.
- Weak subjectivity periods computed here from `compute_weak_subjectivity_period` with the mainnet config.

## Result

### Decision

**One step per epoch.** At the end of epoch e, `process_attesting_set_update` fixes the attesting set of e + 2, when
its seed is fixed, so duties are known an epoch ahead as proposers are. `update_core` then:

1. takes the candidates of e + 2: validators active at e + 2 and not slashed, including those whose activation
   epoch is e + 2 ([`e9682eb09`](https://github.com/ethlabs-org/consensus-specs/commit/e9682eb092a2eec899c23cfcc6b29febd8443f16)
   applies this at the epoch after the fork too);
2. keeps the previous core's members that are still candidates. Leavers drop out: a validator that reached its exit
   epoch (a consolidation source included, which stays a candidate until then) or was slashed;
3. sets the budget to the carried balance, plus `get_core_entry_churn_limit` (half the consolidation churn, T / 131,072),
   plus the effective balance of the members that left;
4. walks the entrants (candidates outside the core that are not exiting) in rank order. Each enters while it fills a
   free seat or outranks the last-ranked member, which it replaces, and while its effective balance fits in the
   budget. An entrant larger than the budget stops the walk and the budget carries to the next epoch. Once no
   entrant waits, nothing carries.

The rank is effective balance first, then the first 8 bytes of `sha256(orbit seed of the epoch ‖ index)`, then the
index. Because what leaves funds the seats it frees, and a carry stops at the first entrant that does not fit, the
effective balance entering the core over any run of epochs is at most the carry into them (below
`MAX_EFFECTIVE_BALANCE_PQ`), plus their churn, plus what left.

**Scale at mainnet** (snapshot arithmetic):

| | Today, merged | Hegotá forecast | Plateau |
| --- | ---: | ---: | ---: |
| Core entry churn, ETH an epoch | 165 | 252 | 299 |
| Core bar (smallest member plus one increment) | 106 ETH | 283 ETH | 794 ETH |
| Bar after 1,000 entrants with no exits | 228 ETH | 610 ETH | 3,201 ETH |
| Entrants at the bar a day, from churn alone | 350 | 200 | 85 |
| Epochs of churn for one 8,192-ETH entrant | 50 | 33 | 28 |

With today's credentials left as they are (all validators at the 2,048 cap, core 12.25M ETH, the population of
[accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md)), core entry churn is 94 ETH an
epoch (T / 131,072 at T = 12.34M ETH), the bar is about 1,892 ETH (the smallest of the 6,144 largest validators
held 1,891 ETH on the 2026-12-05 snapshot), and the largest possible entrant, at 2,048 ETH, needs about 22 epochs
of churn.

A validator below the bar loses nothing by it: it is a candidate, proposes, and is drawn into the orbit, paid as an
attester in expectation ([rewards-and-issuance](2026-12-10-rewards-and-issuance.md)).

**No entry during an inactivity leak**
([`9be8811ec`](https://github.com/ethlabs-org/consensus-specs/commit/9be8811ecaebf74b28686cd5eb408c1abd255415)).
Activation needs a finalized eligibility epoch, and core entry follows the same rule. During a leak the budget gains
no churn and banks the balance of departing members, capped at `MAX_EFFECTIVE_BALANCE_PQ`
([`ded0319a7`](https://github.com/ethlabs-org/consensus-specs/commit/ded0319a712e475e2fe21a33473ff10299a91ce5)):
one seat's worth refills as soon as the leak ends, the rest from later departures and churn. A core that the leak has
emptied takes entrants within the budget even during the leak
([`fb9dcbd93`](https://github.com/ethlabs-org/consensus-specs/commit/fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df)):
justification counts only the core, and an empty core's total is floored at one increment, so it would justify and
finalize with no votes while the orbit kept attesting.

**Ties are broken by the orbit seed**
([`a8b0e5ed6`](https://github.com/ethlabs-org/consensus-specs/commit/a8b0e5ed63eca81e03eada2e77130bee3a79f6e1)). Many
validators can share an effective balance at the cut, for example 2,048 or 8,192 ETH after consolidation. Ranked by
index, the lowest indices were first in line for every freed seat, and a core of equal balances was closed to every
other validator at that balance. With the hash, a candidate tied with the last-ranked member displaces it if it ranks
higher that epoch, within the budget, so tied validators rotate through the core at the pace of core-entry churn.
Measured on the minimal run with every candidate tied: 34 swaps in 40 transitions, 0.85 a transition overall and 0.868
averaged from the third transition on, against a budget of 0.875 seats; no transition exceeded carry plus churn plus
departures; with index ties there were none. At mainnet a core tied at balance b rotates T / (131,072 · b) seats an
epoch; with every candidate tied that is 1/16 of a seat an epoch, about 14 a day, whatever b is.

Two properties held on the run. The ranking is a total order computed from the state alone: the same core and carry
came out for all 12 candidate orders at each of 40 transitions. And the set of e + 2 reads only epoch e's mix, the
same seed its orbit and proposers use: perturbing the mixes of e − 3, e − 2, e − 1 or e + 1 changed no core. The cost
is a small grinding surface. Withholding the last block of epoch e changed 1.7 core seats of e + 2 on average in the
transitions that had a swap: the last proposer's choice picks which tied validators rotate, not how many. The same bit
already moves most of the orbit.

**At the fork.** `compute_upgrade_attesting_set` ranks the candidates of the fork epoch F by F's seed and takes the
first 6,144 as F's core, with no budget. F + 1 keeps that core, less any validator no longer a candidate
([`5c920fa96`](https://github.com/ethlabs-org/consensus-specs/commit/5c920fa96b49ebfc7a82ab1d47891960170ab6fc),
[`0067c1d0b`](https://github.com/ethlabs-org/consensus-specs/commit/0067c1d0b230c8ff7331807c8918615a0167fd30)).
A validator activated at F + 1 is a candidate there and can be drawn into F + 1's orbit, which carries no consensus
weight, but it enters the core only through `update_core`. Before this rule, ranking F + 1 anew let an F + 1
activator tied at the cut take a seat with no budget in 11 of 24 runs, and an untied one above the cut in every run.
After it, F + 1's core equalled F's in all 192 runs; activators entered through the budget, a 33-ETH one at F + 3 and
a 64-ETH one at F + 5.

**Slashed members leave, and their seats refill.** A slashed validator is not a candidate, so it drops out of the
core at the next set, and its effective balance funds a refill outside the churn limits. The justification note
accepts this because the validator that left is already slashable. Slashed validators cannot enter the core or be
drawn into the orbit.

**Weak subjectivity.** The period's total is the core's stake, whose votes justify. The weights:

| Term | Gloas | pq-orbit | Why |
| --- | ---: | ---: | --- |
| Exit churn | 2/3 | 1 | An exit also frees a seat, which a new validator fills from the balance that left, as an activation that weighs 1/3 |
| Activation churn | 1/3 | 1/3 | Unchanged |
| Consolidation churn | 1 | 1 | Unchanged |
| Core-entry churn | n/a | 1 | An entrant joins the attesting set and the validator it replaces leaves it, still slashable |

The orbit takes no part in justification, so its turnover needs no term. The churn limits count the attesting set,
slightly more than the core, which only shortens the period. Computed from the formula with `SAFETY_DECAY` = 10:

| Population | Core stake | T | Period, pq-orbit | Gloas formula on the same T |
| --- | ---: | ---: | ---: | ---: |
| Today, merged | 21.63M ETH | 21.70M | 1,125 epochs (5.0 days) | 1,521 epochs (6.8 days) |
| Hegotá forecast | 33.08M | 33.14M | 1,148 epochs (5.1 days) | 1,566 epochs (7.0 days) |
| Plateau | 39.21M | 39.30M | 1,154 epochs (5.1 days) | 1,580 epochs (7.0 days) |
| Today's credentials at the 2,048 cap (2026-12-05) | 12.25M | 12.34M | 1,079 epochs (4.8 days) | 1,433 epochs (6.4 days) |

Refills of slashed seats are not priced by the formula; see open questions.

### Alternatives and why they lost

| Alternative | What it was good at | What killed it | Could it come back? |
| --- | --- | --- | --- |
| Ties broken by the lower index (until 2026-12-10) | The core of e + 2 was predictable from balances alone, with no seed and no grinding surface | Lowest indices first in line for every freed seat; a tied core closed to every other validator at its balance | No |
| Rank the core anew each epoch, with no budget (a plain top 6,144) | Simplest; no carry state | A small change in balance swaps two validators' whole balances: a 1-ETH top-up can put an 800-ETH validator in place of another, so turnover is unbounded relative to the churn the period counts | No |
| Refill freed seats at no charge, meter only displacement ([`908b1f7b0`](https://github.com/ethlabs-org/consensus-specs/commit/908b1f7b041716519a79eb86b502f2034c4fc8e6), 2026-12-09) | A seat freed by an exit fills at once | A 32-ETH exit could seat up to 8,192 ETH, which the period does not count; replaced the same day by funding freed seats with the balance that left ([`413a4c076`](https://github.com/ethlabs-org/consensus-specs/commit/413a4c0762daefa632f9af453c5b374b7d0954e7)) | No |
| Bank every departed balance during a leak | Every seat refills right after the leak | The first healthy epoch could admit everything that left over the whole leak, outside the period's accounting; capped at one maximal validator | No |
| No entry during a leak, without exception | One rule | A leak can empty the core, which would then justify with no votes | No |
| Seats: top N by finalized registration, a newcomer replacing the smallest holder outside the top set, paced by consolidation churn (the previous top-N design) | Entry gated on finality; larger balance booked against churn | Updates stopped whenever consolidation churn fell to 32 ETH (about 2.1M ETH attesting); the whole top-N line was replaced by core and orbit on 2026-12-09. See [attesting-set-alternatives](2026-12-10-attesting-set-alternatives.md) | Only with that design |
| Rank the epoch after the fork anew | Same code as the fork epoch | With no budget at the fork, F + 1 activators and validators tied under another seed took seats for free | No |
| Keep slashed members seated, and in the core's total, until their exit (`pq-fast/gloas-min-ring-v3-slashed-stay-trial` on ethlabs-org/consensus-specs) | Matches mainnet, where slashed stake stays in the total until its churn-limited exit; earlier analysis found it restores the full period under the stricter safety objectives | Slashed stake is dead weight in the total: measured on an earlier version, with 2,048 ETH of core stake slashed every epoch, justification stops after 9.6–11.1, 33.1–39.2 and 42.4–60.6 days at 12.6M, 33.7M and 40.0M ETH attesting (mainnet under Gloas's churn at 33.7M: 31.7–35.6 days), as in [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md). Recommended in review but not in the spec at this SHA | Yes; open |
| Exit churn at Gloas's 2/3 | Matches Gloas | Undercounts: an exit also frees a seat that a new validator refills | No |

## What it means for the spec

- `core_entry_balance` is new state that clients must carry and that the bound depends on. The upgrade starts it at 0.
- The core of e + 2 depends on epoch e's RANDAO mix, so clients cannot compute it from balances alone before that mix
  is final. Caches keyed by the dependent root stay correct. The spec's note says the same of caches keyed by the
  seed, which [client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md) (trap 2) disputes: two equivocating
  blocks share a seed while one can carry a slashing that changes the set.
- *Changed at [f7dcb5cba](https://github.com/ethlabs-org/consensus-specs/commit/f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef),
  by reading:* fork choice before justification reaches the fork epoch now reads the justified block's state
  processed to the fork epoch and upgraded there (`get_checkpoint_state`), whose core breaks ties with the fork
  epoch's seed as that state computes it. The seed reads the RANDAO mix of two epochs before the fork, which the
  justified block's state holds in final form only when justification is one epoch before the fork. In that case,
  the common honest one, the mismatch below is gone by reading; a trial run with the same fork-epoch state found the
  justified core equal to the chain's with 140 candidates tied for 100 seats and no turnover, and nothing was rerun at
  f7dcb5cba. With an earlier justified epoch the mix can differ from the chain's and the mismatch can remain. See [upgrade-boundary](2026-12-10-upgrade-boundary.md) §4. *As it stood at 30c8fc45e:*
  Fork choice before justification reaches the fork epoch uses a justified state upgraded in its own epoch, whose
  core breaks ties with that epoch's seed. Where candidates tie at the cut, the core it counts differs from the
  chain's: in the review's runs with every candidate tied, they matched in 0 of 24 at each of three justified epochs.
  `fork-choice.md` states this. See [upgrade-boundary](2026-12-10-upgrade-boundary.md).
- Accountable safety under this churn is in [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md).

## Open questions

- Refills of slashed seats: should slashed members stay seated until exit, at the liveness cost above? Under the refill
  rule, with 2,048 ETH of core stake slashed every epoch at 33.7M ETH attesting, the period falls 38% or 25% below
  normal under the two stricter readings of which slashed stake counts, and is unchanged under the reading the spec
  takes; see [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md).
- Head-of-line blocking: an entrant larger than the budget holds back smaller ones behind it for up to about 50 epochs
  with today's `0x02` stake merged at the fork (about 22 epochs for a 2,048-ETH entrant if nobody merges). Accepted so
  far, not measured against real entry demand.
- Refill after a long leak restores seats, not stake: seats refill one maximal validator at once and then at churn.
  Accepted and documented.
- An earlier review proposed weighting consolidation churn at 4/3 in the period; the spec keeps Gloas's 1. Not settled
  in a record.
- How many validators will tie at the cut after the fork depends on how owners consolidate (2,048 and 8,192 ETH are
  natural targets); the tie-induced fork-choice gap before justification reaches the fork grows with it.
