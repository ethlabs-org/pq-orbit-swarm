---
kind: analysis
title: At MaxEB 8,192 the core's Nakamoto coefficient at a third is 2 with Lido as one entity and 2–5 by operator (3–5 if Lido's vault registers), and core size from 4,096 to 16,384 moves it by at most one; 6,144 seats avoid the one case where Lido alone holds a third
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@a8b0e5ed63eca81e03eada2e77130bee3a79f6e1, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-design-overview.md
updated: 2026-12-10
---

## Question

pq-orbit's finality and fork choice count only the core, the `CORE_SIZE` validators with the largest effective
balances. How many entities together hold more than a third, a half and two thirds of the core's stake at MaxEB
8,192, for core sizes from 4,096 to 16,384, and does that favour the 6,144 the spec uses?

## Method

**Inputs.** No data is shipped; each input is public:

- Validators, balances, credentials and pending consolidations: the finalized mainnet beacon state at slot
  15,805,056 (2026-12-05; 43.85M ETH active, 43.66M with execution withdrawal addresses).
- Entity per validator: a public validator-entity label table (ethseer), last updated 2026-10-20. Newer
  validators (25,675; 2.31M ETH) inherit their withdrawal address's label. Kraken's addresses come from a public
  Dune label set.
- Lido operator per key: Lido's curated NodeOperatorsRegistry and the registry of its second curated module, read on chain
  at execution block 26,599,000 (2026-12-10). 8.62M of the vault's 9.55M ETH maps to 33 curated operators of
  253k–265k ETH each. One of them describes itself on chain as a BitMine company, so the operator view adds its
  265k ETH to BitMine.
- Rocket Pool node operator and EigenPod owner per withdrawal contract, read on chain.

Labels name the operator running a validator, not always the owner of its funds. 27% of stake has no mergeable
label (solo stakers, depositor-only labels, unlabelled addresses) and counts as one entity per withdrawal address.
That flatters the coefficient at two thirds and barely touches it at a third.

**Population.** Owners (withdrawal addresses) convert 0x01 stake to 0x02, largest first, until the target share
of stake is consolidated. An owner that merges packs its stake into 8,192-ETH validators plus a remainder. A
converted owner that does not merge packs at 2,048. Lido's stake packs per curated operator, since a merged key
belongs to one operator, and its community-module and DVT keys do not merge. That puts 0.9M ETH less in the core
than packing Lido per withdrawal address, as [2026-12-10-maxeb-8192.md](2026-12-10-maxeb-8192.md) does: 75.0%
against 77.1% of stake in a 6,144 core at Hegotá. Candidates rank by effective
balance; the core is the top `CORE_SIZE`. The orbit (2,048 drawn uniformly from the rest) is added as expected
weight.

**Scenarios.**

| Scenario | Consolidated | Who merges to 8,192 |
| --- | ---: | --- |
| Incentive, Hegotá | 77.5% | Every owner |
| Incentive, plateau | 93% | Every owner |
| Some merge | 77.5% | Half of owners (one draw, in which Lido does not merge; plus 200 random halves) |
| Pessimistic | 70.5% | Only the 31 entities with at least 100k ETH |
| Pessimistic, Lido and EigenPods unregistered | 70.5% | Same, with Lido's vault and every EigenPod exited at the fork |

77.5% is the share of stake forecast to be consolidated when the Hegotá upgrade ships; 93% is where voluntary
consolidation is expected to level off. "Incentive" is what an extra reward for consolidating would buy if it worked. The spec has no such incentive.

**Entity views.** *Lido as one*: Lido is one entity; other operators count once per label. *By operator*: Lido
split into its operators, each joined to the same operator's own label, and Coinbase's batch-deposit addresses
(2.18M ETH) joined to Coinbase. The coefficient is the smallest number of entities whose combined core stake
exceeds the threshold.

## Result

### The coefficient barely depends on core size

Entities holding more than a third / a half / two thirds of core stake. Each cell: Lido as one → by operator.

| Core | Incentive, Hegotá | Incentive, plateau | Some merge | Pessimistic | Pessimistic, Lido and EigenPods unregistered |
| ---: | --- | --- | --- | --- | --- |
| 4,096 | 2/3/8 → 4/9/24 | 2/4/10 → 5/12/31 | 3/6/13 → 3/6/11 | **1**/2/4 → 3/8/19 | 2/3/8 → 2/3/6 |
| 5,120 | 2/4/9 → 4/10/25 | 2/5/13 → 5/11/30 | 3/6/12 → 3/7/14 | 2/3/5 → 3/8/20 | 2/4/10 → 2/3/7 |
| **6,144** | **2/4/10 → 4/10/25** | **2/6/14 → 5/11/31** | **2/4/9 → 4/8/18** | **2/3/6 → 3/8/21** | **2/5/11 → 2/3/7** |
| 7,168 | 2/4/10 → 4/10/25 | 3/6/15 → 5/12/32 | 2/3/8 → 4/9/23 | 2/3/7 → 3/8/21 | 2/5/12 → 2/4/7 |
| 12,288 | 2/4/10 → 4/10/26 | 3/6/16 → 5/12/33 | 2/3/9 → 4/9/24 | 2/3/8 → 3/9/23 | 2/5/14 → 2/4/8 |
| 16,384 | 2/4/10 → 4/10/26 | 3/6/16 → 5/12/33 | 2/4/10 → 4/10/25 | 2/3/8 → 4/9/23 | 2/5/15 → 2/4/8 |
| All candidates | 3/7/18 → 5/14/39 | same | same | same | 5/11/61 → 3/8/24 |

- **With Lido as one, two entities hold a third in almost every case:** Lido (22–34% of core stake whenever it merges in
  the fixed scenarios, up to 43% in some-merge draws at 4,096 seats) and BitMine (11–18%). By operator it takes 4–5
  where every owner merges, 3–4 otherwise, and 2 if Lido's vault misses the fork (then BitMine, 22–25%, and Binance,
  15–18%).
- **From 4,096 to 16,384 seats the coefficient at a third moves by at most one** in every scenario and view.
  With full merging, every 8,192-ETH validator is in the core already at 4,096 seats (3,328 at Hegotá, 3,823 at
  the plateau). More seats add smaller validators from thousands of owners, and the leaders' shares fall by 2–4
  points.
- **The core is more concentrated than stake as a whole.** Lido and BitMine hold 32% of all candidates' stake but
  39–42% of a Hegotá core, because their stake sits in 8,192-ETH validators while about a quarter of all stake is
  in validators too small for any core up to 16,384.
- **The orbit hardly counts.** Its expected weight is 0.16–0.52% of the counted weight (up to 1% with partial
  merging), and it changes no coefficient at a third. Under core-only finality it does not count at all.

### One case crosses a line: the smallest core with only large entities merging

| Core | Lido's share of core stake, pessimistic | Some merge, 200 random halves: Lido's share when it merges | Coefficient at a third over the 200 halves, Lido as one: median (range) |
| ---: | ---: | --- | --- |
| 4,096 | **34.2%** | 37.2% (33.4–42.8%) | 3 (1–4) |
| 5,120 | 32.0% | 34.1% (31.0–38.8%) | 2 (1–3) |
| 6,144 | 30.7% | 31.6% (29.1–35.5%) | 2 (1–3) |
| 7,168 | 29.9% | 29.6% (27.6–32.8%) | 2 (1–2) |
| 12,288 | 29.0% | 26.4% (26.3–26.6%) | 2 (2–2) |
| 16,384 | 28.8% | 26.2% | 2 (2–2) |

- If only large entities merge, Lido alone holds more than a third of a 4,096 core. At 6,144 it holds 30.7%.
- When who merges is a coin flip, a small core is decided by it. At 4,096 seats Lido holds more than a third of
  the core in every draw where it merges, and often no seat at all where it does not. From 12,288 seats every
  draw gives the same answer.
- An incentive to merge removes most of this dependence at any size: the coefficient at a third is then 2–3
  (Lido as one) or 4–5 (by operator) from 4,096 seats up.

### What core size costs: stake behind finality and signatures

Under core-only finality, breaking finality accountably takes a third of the core's stake.

| Core | Signatures a slot (with the 2,048 orbit) | Slashable stake: incentive Hegotá / plateau | Some merge | Pessimistic | Smallest core seat, incentive Hegotá (ETH) |
| ---: | ---: | --- | ---: | ---: | ---: |
| 4,096 | 192 | 10.25M / 11.07M | 5.21M | 8.45M | 3,245 |
| 5,120 | 224 | 10.80M / 12.35M | 5.91M | 9.01M | 580 |
| **6,144** | **256** | **10.92M / 13.01M** | **6.61M** | **9.40M** | **258** |
| 7,168 | 288 | 10.99M / 13.16M | 7.31M | 9.66M | 129 |
| 12,288 | 448 | 11.07M / 13.31M | 10.40M | 9.97M | 32 |
| 16,384 | 576 | 11.11M / 13.36M | 10.96M | 10.01M | 32 |

With full merging, going from 4,096 to 6,144 seats adds 0.7M (Hegotá) to 1.9M (plateau) slashable ETH; beyond
6,144 the gain is under 0.35M. With half of owners merging, a small core loses much more: 5.21M at 4,096 against
6.61M at 6,144 and 10.96M at 16,384. Cores of 12,288 and 16,384 need 448 and 576 signatures a slot, above the
256 that network simulations found comfortable; 576 is also above the 512 they found marginal (see
[2026-12-10-networking-and-block-limits.md](2026-12-10-networking-and-block-limits.md)). A 16,384 core plus the
2,048 orbit would also exceed `ATTESTING_SET_LIMIT` (16,384), which would have to be raised.

## What it means for the spec

- **6,144 is supported, not decided, by this analysis.** It fits the signature budget (6,144 + 2,048 = 8,192
  signers an epoch, 256 a slot). It keeps Lido under a third of the core in the pessimistic case (30.7%, against
  34.2% at 4,096). It holds most of the slashable stake larger cores would (within 0.2M at Hegotá and 0.35M at the plateau, with full merging), and
  its coefficient at a third matches 16,384's within one entity in every scenario.
- **Decentralization of the core is set by who registers and who merges, and by how one counts Lido,** not by
  core size. No core size within the signature budget changes the coefficient at a third by more than one.
- **The core count is not the whole picture.** The coefficient over all candidates is 3 (Lido as one) or 5 (by
  operator). The core concentrates the largest owners because their stake sits at the cap. A smaller MaxEB would
  not fix that within 6,144 seats; it would cap the core's stake instead (see
  [2026-12-10-maxeb-8192.md](2026-12-10-maxeb-8192.md)).

## Open questions

- **Ties at the core's cut.** The model breaks ties by lowest index. The spec breaks ties at the cut by the
  epoch's orbit seed, at the fork too
  ([a8b0e5ed6](https://github.com/ethlabs-org/consensus-specs/commit/a8b0e5ed63eca81e03eada2e77130bee3a79f6e1)).
  This matters only where the cut falls inside a tie: in the some-merge draw at 4,096–7,168 seats it sits in a tie
  of 7,139 validators at exactly 2,048 ETH, of which Lido owns 4,215 on recent indices. By index Lido gets 123
  seats at 4,096 and 1,875 at 6,144; with a random tiebreak it would get about 59% of the tied seats. Those cells
  were not recomputed, and Lido's share there is likely higher than shown.
- **Snapshot age.** Stakes are from 2026-12-05 and labels from 2026-10-20; the fork is months away. BitMine, a
  treasury still accumulating at the snapshot, is the entity most likely to grow.
- **Hidden links** (custodians staking for ETFs, operators under several labels, shared cloud, client or relay)
  are not modelled. They would lower the coefficient.
- **Which view matters.** For attacks that need keys (equivocation, withholding, a finality stall) the operator
  view applies; Lido's operators sign independently. For capture through governance or a correlated failure in
  one protocol's tooling, Lido acts as one.
- Whether to add an incentive to merge to 8,192, which is what makes the coefficient insensitive to who merges.
