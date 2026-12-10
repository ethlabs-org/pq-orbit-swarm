---
kind: analysis
title: Accountable safety is a third of the core's stake, 4.1M / 11.2M / 13.3M ETH, less about 2δ per epoch of churn; three routes outside the formula remain open
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@613c2731b1b628b2378683d36da1854f73db39fd, ethlabs-org/consensus-specs@413a4c0762daefa632f9af453c5b374b7d0954e7, ethlabs-org/consensus-specs@908b1f7b041716519a79eb86b502f2034c4fc8e6, ethlabs-org/consensus-specs@61686ae9be263700dffaeda97b57967bdd9f0df4, ethlabs-org/consensus-specs@d309f40edc3ea4cb3b790a67d7c30145ab153698, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-maxeb-8192.md
updated: 2026-12-10
---

## Question

How much stake is provably slashable if two conflicting checkpoints are finalized in pq-orbit, how fast does that
amount erode as the core rotates (exit churn, core entry churn, slashed seats refilled, the orbit redrawn), and what
weak subjectivity period does the spec derive from it? Give figures for today's credentials, the Hegotá forecast and
the consolidation plateau.

## Method

**The bound.** For two quorums of two thirds of sets X and Y that finalize conflicting checkpoints, at least
ST(X, Y) = |X ∩ Y| − (|X| + |Y|)/3 of stake must have double-voted or surround-voted (the "minimum slashable
validators" lemma of the [Runtime Verification weak subjectivity proof](https://github.com/runtimeverification/beacon-chain-verification/blob/7563b9b338eef019a11edadb8d8e520775a165bf/weak-subjectivity/ws-period.tex)). Justification at 30c8fc45e counts only the
core's target votes ([`process_justification_and_finalization`](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md)),
so X and Y are cores. Two cores of the same epoch give ST = C/3. Each ETH that changes on one chain only lowers ST:
a departure by 2/3, an arrival by 1/3. Both chains churn at δ (weighted) per epoch, so after E epochs
ST ≥ C/3 − 2δE. The weak subjectivity period is the E at which this reaches (1/3 − `SAFETY_DECAY`/100)·C, plus
`MIN_VALIDATOR_WITHDRAWABILITY_DELAY` (256 epochs), during which an exited validator stays slashable.

**The weights** in [`compute_weak_subjectivity_period`](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/weak-subjectivity.md)
at 30c8fc45e, with the total t = the current core's stake:

| Term | Weight | Why |
| --- | ---: | --- |
| Exit churn | 1 | The exit leaves the core (2/3), and the seat it frees refills from the balance that left (1/3) |
| Activation churn | 1/3 | Only top-ups of core members change the core; a new validator outside the core weighs 0 |
| Consolidation churn | 1 | Source leaves (2/3), target grows (1/3) |
| Core entry churn, half the consolidation churn | 1 | An entrant displaces the last-ranked member; (2x + y)/3 per y charged, which tends to 1 |

All churn limits are Gloas's (`CHURN_LIMIT_QUOTIENT_GLOAS` 32,768, activation capped at 256 ETH, consolidation
quotient 65,536), computed on the attesting set's stake (core plus orbit), which slightly overstates them and so only
shortens the period.

**Populations.** A model of the beacon state at mainnet slot 15,805,056 (2026-12-05): "today's credentials" leaves
balances as they are (720k validators, cap 2,048); the Hegotá forecast (310k validators) and the plateau (100k) apply
key merge to an 8,192 ETH cap with 77.5% and 93% of stake consolidated and every leftover 0x01 validator registering.
C is the stake of the 6,144 largest; R the expected stake of a uniform 2,048-validator orbit. One epoch is 6.4
minutes, 225 a day.

**Script.** [ws_numbers.py](2026-12-10-accountable-safety-under-rotation/ws_numbers.py) evaluates the spec formulas
for the three populations (`python3 ws_numbers.py`, no dependencies). Figures for slashed seats and the departed
balance come from earlier runs of pyspec on the minimal preset with mainnet arithmetic, cited where used.

## Result

### 1. The baseline: a third of the core

| | Today's credentials | Hegotá forecast | Plateau |
| --- | ---: | ---: | ---: |
| Core stake C | 12.25M ETH | 33.66M | 39.87M |
| Expected orbit stake R (share of attesting stake) | 90k (0.73%) | 67k (0.20%) | 83k (0.21%) |
| **Slashable, conflicting finalizations at once: C/3** | **4.08M** | **11.22M** | **13.29M** |

Today's credentials give a third of what the forecasts give because the core is capped at 2,048 ETH per seat; key merge
and the 8,192 ETH cap are what raise it (see [MaxEB 8,192](2026-12-10-maxeb-8192.md)).

### 2. Erosion by churn

| Per epoch (ETH) | Today's credentials | Hegotá forecast | Plateau |
| --- | ---: | ---: | ---: |
| Exit churn | 376 | 1,029 | 1,219 |
| Activation churn (counted at 1/3) | 256 | 256 | 256 |
| Consolidation churn | 188 | 514 | 609 |
| Core entry churn | 94 | 257 | 304 |
| Weighted δ | 743 | 1,885 | 2,218 |
| **Erosion of the bound, 2δ** | **1,487 per epoch, 334k a day** | **3,771, 848k a day** | **4,436, 998k a day** |
| **Weak subjectivity period at 30c8fc45e** | **4.80 days** (1,079 epochs) | **5.10 days** (1,148) | **5.13 days** (1,154) |
| Slashable at the end of the churn term, (1/3 − 0.10)·C | 2.86M | 7.85M | 9.30M |

So two conflicting finalizations a day apart still make at least C/3 − 2δ·225 slashable: 3.75M, 10.37M and 12.29M ETH.
These are worst cases in the proof's model, where both chains churn at the limit in disjoint ways.

The tie-break at the core's cut (a hash of the epoch's orbit seed and the index) makes validators tied at the cut
rotate through the core, but each such swap is a displacement charged to the core entry budget, so it is inside δ. See
[core entry and churn](2026-12-10-core-entry-and-churn.md).

### 3. Rotation of the orbit costs nothing

The orbit is redrawn every epoch, but it takes no part in justification, so its turnover needs no term
([core-only finality](2026-12-10-core-only-finality.md)). Before core-only FFG, the orbit's turnover used 0.2 of the
10 `SAFETY_DECAY` points in the forecasts, 0.7–0.9 with today's credentials and 7.0–8.7 in a pessimistic case (cap
2,048, Lido and EigenPods unregistered, orbit 8.2% of attesting stake), none of which the formula counted.

### 4. Routes outside the formula at 30c8fc45e

| Route | What happens | Effect | Fix and status |
| --- | --- | --- | --- |
| **Slashed seats refill outside churn** | A slashed core member stops being a candidate and leaves the core two epochs later, whatever the exit queue, and its seat refills from its effective balance ([`update_core`](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md)). Mainnet keeps a slashed validator in the justification total until its churn-limited exit | Depends on which stake counts toward the threshold. At 33.7M ETH with 2,048 ETH of core stake slashed every epoch, the period is 38% below normal if only stake slashed for the conflicting votes counts, 25% below if stake still newly slashable on the honest chain counts, and unchanged if all stake slashed in the period counts. The loss grows with the slashing rate. Mainnet keeps its normal period under all three readings | The spec takes the third reading: its note says the validator that left "is slashable already". The alternative keeps slashed members seated until their exit epoch, as mainnet does: one line in `update_core`, built as [d309f40ed](https://github.com/ethlabs-org/consensus-specs/commit/d309f40edc3ea4cb3b790a67d7c30145ab153698) on a trial branch, not landed. It restores the normal period under all three readings but costs liveness as on mainnet: at 2,048 ETH slashed per epoch, justification stops after 9.6–11.1 days at 12.6M ETH of attesting stake, 33.1–39.2 days at 33.7M and 42.4–60.6 days at 40.0M (mainnet at Gloas: 31.7–35.6 days at 33.7M). Open |
| **Departed balance funds displacements** | The entry budget is churn plus the effective balance of core members that left ([413a4c076](https://github.com/ethlabs-org/consensus-specs/commit/413a4c0762daefa632f9af453c5b374b7d0954e7)). That balance was meant to refill freed seats, but it also pays for displacements of the last-ranked member, which the formula counts only at the core entry churn | On an earlier commit with the same entry rule, whose formula took the attesting set as its total, the worst case cut the period from 5.11 to 3.56 days at the Hegotá forecast (3.46 today, 3.57 at the plateau). Not recomputed at 30c8fc45e | Fund only freed seats from departed balance, and add 1/3 to consolidation churn for the seat a consolidation source frees: [61686ae9b](https://github.com/ethlabs-org/consensus-specs/commit/61686ae9be263700dffaeda97b57967bdd9f0df4), with [ea076ae65](https://github.com/ethlabs-org/consensus-specs/commit/ea076ae65068a1ec14d4a2dd9c7043ef6cf1e3e8) so that a budget carried from an update that left seats free funds only seats, on a trial branch, not landed. With it the period is 4.51 / 4.77 / 4.80 days (script output), and the churn-fed worst case 4.48 / 4.76 / 4.78. Open |
| **Seats emptied by an inactivity leak** | No validator enters the core during a leak; the budget banks what leaves, capped at `MAX_EFFECTIVE_BALANCE_PQ`, so at most 8,192 ETH enters at once after it | Bounds post-leak entry. The hole refills at core entry churn: freed seats refill within about 8.3 days at the plateau and 2.8 at the Hegotá forecast (29 days is an upper bound for a 5% hole). Accountable safety is lower until then, as the core holds less stake | Landed and documented |

Also measured: slashing evidence included on one chain is valid on the conflicting chain, and it has no age bound; it
stays includable until the validator's withdrawable epoch there. That is what the 256-epoch term covers. An attacker
who escapes through voluntary exits stays slashable for those 256 epochs after its exit, so the escape is what the
exit-churn term already bounds.

### 5. Across the upgrade

- **Registrations that differ between branches** (fork.md, accepted in the spec): a registration rewritten after the
  last finalized checkpoint before the upgrade can name different keys on two branches. A conflict whose last shared
  finalized checkpoint is before the upgrade does not hold those validators accountable. An upgrade that activates
  only on a finalized epoch would close it.
- **The voter set changes at once (inferred, not run).** Heze finalizes with its whole active set H; from the upgrade
  epoch on, finality counts the core C ⊂ H, chosen with no entry budget. For one link on each side of the upgrade the
  lemma gives ST = (2C − H)/3. With about 43.9M ETH active, that is about 7.8M ETH at the Hegotá forecast and 11.9M at
  the plateau, and zero with today's credentials, where C is under half of H. This applies only to conflicts whose
  last shared finalized checkpoint is before the upgrade.
- **Proportional slashing** measures the slashed stake against the attesting set's stake, so an attacker slashed for
  a third of the core loses C/(C+R) of its balance: over 99% in all three populations.

## What it means for the spec

- The quotable figure is "a third of the core's stake, less churn": 4.1M ETH with today's credentials, 11.2M at the
  Hegotá forecast and 13.3M at the plateau, with a weak subjectivity period of 4.8–5.1 days.
- Two pending trial commits would make the formula a true bound: funding only freed seats from departed balance with
  consolidation at 4/3 (it shortens the stated period by about 0.3 days, to 4.5 / 4.8 / 4.8), and keeping slashed core
  members seated until exit (it trades the slashing route for mainnet's liveness limit). Both need an owner's decision.
- The weak subjectivity guide should say which stake counts toward the threshold, since the slashed-seat result depends
  on it.

## Open questions

- Which objective does the weak subjectivity period protect: stake slashed for the conflicting votes only, or all
  stake slashed in the period? The spec's note assumes the second.
- Should the upgrade activate only once an epoch shortly before it is finalized? It would bound both upgrade routes
  above to the registrations of the last epochs.
- The departed-balance worst case has not been recomputed at 30c8fc45e.
- The cross-upgrade bound (2C − H)/3 is an inference from the lemma; nobody has run it.
