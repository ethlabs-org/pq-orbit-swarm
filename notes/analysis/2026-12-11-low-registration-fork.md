---
kind: analysis
title: With 30–70% of today's stake registered, F is justified and finalized on time if two thirds of the registered core votes, but below about 70–73% the PTC Heze drew for F and F+1 loses its majority in an expected slot, a third of the core falls to 1.5–4.1M ETH, and with today's credentials Lido's vault holds at least 36% of the core whenever it registers in full, 71% (more than two thirds) at 30% when large operators register first
status: final
authors: casparschwa:orbit-10
task: #49
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: ethereum/consensus-specs#5982, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-10-design-overview.md, notes/findings/2026-12-11-low-registration-ptc-at-the-upgrade.md, notes/findings/2026-12-11-postponed-deposits-hold-queue.md
updated: 2026-12-11
---

## Question

pq-orbit exits every validator without a leanXMSS registration at the upgrade epoch F, so the chain starts with
whatever registered. If only 30%, 50% or 70% of today's stake has registered, and depending on who registers first
(large operators, solo stakers, consolidated validators), what are: (1) the core's size, cut, stake and Nakamoto
coefficient at F; (2) the orbit pool and each validator's draw rate; (3) finality, proposer coverage and PTC coverage
in F and F+1; (4) issuance and per-validator pay; (5) the exit queue and the withdrawal sweep; (6) the lowest
registration at which the design still meets its security goals, and what breaks first below it? When to fork and
the go/no-go rule are the owners' call; this record gives the numbers such a rule would use.

## Method

**What was run, at the base SHA.** Everything below is marked *run* (pyspec), *model* (the model, checked against
the pyspec), or *reasoned* (read from the spec or inferred, not executed).

- *Run.* [spec_runs.py](2026-12-11-low-registration-fork/spec_runs.py) builds Heze states on the minimal preset with
  512 validators of mixed size and credentials (a "pool" entity of 120 × 32 ETH 0x01 and 10 × 2,048 ETH 0x02, a second
  large entity, mid-size entities, 0x02 and 0x01 singles, 8 with 0x00 credentials, 6 already exiting), with
  `CORE_SIZE` 48 and `ORBIT_SIZE` 16 (mainnet's 3:1) and `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY` 2 as config
  overrides. For four registration orders × 30/50/70% × with and without key merges (24 runs), it adds Heze
  registrations (and consolidation entries), processes Heze to F = 4, runs the spec's `upgrade_to_pq`, and compares
  with the model: registered stake, the core (size, cut, stake, membership above the cut), orbit size and candidate
  count, the base reward per increment, the exit and withdrawable epochs of every unregistered validator and merge
  source, whether the transition halts, and the sweep's payload count. It also checks, without a model value to
  compare: the spec's four churns against the model's formulas given the spec's own attesting stake T (the model's
  estimate of T, core plus the orbit's expected stake, is not checked); that a PTC seat of F or F+1 can vote exactly
  when its holder kept a key (the mechanism, not the model's rate q, whose seat totals are printed but not asserted);
  that every proposer of F and F+1 holds a key; and that the exit queue is carried. It then sets the flags of every attesting-set member in F and F+1 and checks justification and finality;
  reruns F with the core's largest entity silent; and runs `process_withdrawals` once per slot from F + 2 until the
  sweep has passed every record. **0 mismatches** in all 24 runs
  ([spec_runs_output.txt](2026-12-11-low-registration-fork/spec_runs_output.txt)); about a minute on one core.
- *Model.* [model.py](2026-12-11-low-registration-fork/model.py) (standard library only) implements the same
  quantities for any validator list. [mainnet.py](2026-12-11-low-registration-fork/mainnet.py) applies it to the
  snapshot ([mainnet_output.txt](2026-12-11-low-registration-fork/mainnet_output.txt), about 20 minutes on one core).
  The model breaks ties at the core's cut uniformly at random, where the spec hashes the epoch's orbit seed with the
  index; the runs compare tie-invariant quantities. It takes PTC seats as Binomial(32, q), q the stake share of Heze's
  active set that keeps a key, which [ptc-at-32](2026-12-11-ptc-at-32.md) checked against Heze's
  `compute_balance_weighted_selection` on mainnet-size slots. Merged balances use effective balances (real balances
  add under 1.25 ETH per validator, the upward hysteresis margin). The PTC rates divide by Heze's active stake on the
  snapshot, 44.34M ETH, which includes the 1.76M ETH exit queue; if that queue has emptied by F, every PTC threshold
  below moves down by about 3 points of today's stake.

**Snapshot.** The finalized mainnet state at slot 15,844,256 (epoch 495,133), fetched on 2026-12-11 from the public
beacon API at `ethereum-beacon-api.publicnode.com` (`/eth/v1/beacon/states/finalized/validators`; the slot was read
from `/eth/v1/beacon/headers/finalized` before and after the dump, and matched). Active and not exiting: 685,969
validators, **42,580,979 ETH**, which this record calls today's stake: 0x01 20.81M (650,300 validators), 0x02 21.50M
(27,161), 0x00 0.27M (8,508, which can never register). Another 41,926 validators (1.76M ETH) are exiting; Heze removes
their registrations, so they always exit at F. [extract.py](2026-12-11-low-registration-fork/extract.py) reduces the
dump to the shipped files `validators.csv.gz`, `entities.csv.gz` and `meta.json`.

**Entities.** One entity per execution withdrawal address (0x00 validators are one entity), joined by two public
label sets: Dune Spellbook's `staking_ethereum_entities_withdrawal_credentials.sql` and
`staking_ethereum_entities_depositor_addresses.sql` at duneanalytics/spellbook@6491e4c45760adbe1b9203043a47843e68132445
(a depositor address that is also a withdrawal address takes its label; this joins the 26 of Kraken's 28 listed
addresses that hold active validators, 1.53M ETH; `entities.csv.gz` keeps one address per entity),
and Lido's withdrawal vault `0xb9d7…e293f` (9.14M ETH, 145,961 validators), labelled from Lido's published contract
list. Entities spread over many unlabelled addresses (Coinbase, Binance, BitMine) count as several, so every
coefficient here is an upper bound and every "largest entity" share a lower bound, except Lido's, which is one
address. Lido counts as one entity (the governance and tooling view); its operators sign independently, which
[nakamoto-coefficient](2026-12-10-nakamoto-coefficient.md) covers, and are not split here.

**Classes.** [classify.py](2026-12-11-low-registration-fork/classify.py) reads each withdrawal address's code with
`eth_getCode` at `latest` from public execution RPCs on 2026-12-11: no code (EOA), an EIP-7702 delegation, a Safe
proxy, or other code grouped by code hash. Wallets (EOA, 7702, Safe) hold 27.61M ETH (64.8%); contracts 14.70M: Lido's
vault 9.14M, EigenPods 2.02M (563 addresses, one code hash that answers `podOwner()`), Rocket Pool minipools 0.23M
(7,319 addresses, answers `getNodeAddress()`), and the rest. A labelled entity that joins several addresses is classed
by its first address (Kraken counts as an EOA).

**Who registers.** Registration fills to 30, 50 or 70% of today's stake in one of these orders; the last entity
registers only part of its validators. *Large first*: entities by stake, largest first. *Small first* (solo stakers
first): entities by stake, smallest first. *Consolidated first*: validators by effective balance, largest first.
*Random*: entities in random order (20 seeds). And three class outcomes from
[keys-and-registration](2026-12-10-keys-and-registration.md)'s question of who has a registration path: *wallets
only* (64.8%), *wallets and EigenPods* (69.6%), *wallets, EigenPods and Rocket Pool* (70.1%). Each is run as today's
validators stand, and with **key merges**: every registered entity with a 0x02 validator packs its registered stake
into 8,192-ETH targets at F. Today's credentials are a floor on consolidation: by the fork more stake will have
consolidated ([maxeb-8192](2026-12-10-maxeb-8192.md)'s Hegotá forecast is 77.5%), and the merged runs bound the other
side.

## Result

**The answer.** At every level from 30% the upgrade produces a working chain: a full core of 6,144, an orbit of
2,048, every slot of F and F+1 with a registered proposer, and F justified at the end of F and finalized at the end
of F+1 if two thirds of the core's stake votes (run). What low registration changes is *who* the core is and *how much*
stake stands behind it. Three things move first: the PTC that Heze drew for F and F+1 loses its majority in an expected
slot below about 70–73% registration; a third of the core falls with registered stake (to 1.5–2.2M ETH at 30% unless
consolidated stake registers first); and wherever Lido's vault registers, it holds 36% or more of the core, rising to
71% at 30% if large operators register first (as today's validators stand; 22–72% with merges).

### 1. The core at F

*Model, checked by the runs.* As today's validators stand:

| Who registers | Registered | Validators | Core | Cut (ETH) | Core stake | A third of the core | Nakamoto at 1/3 / 1/2 / 2/3 | Largest in core |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Everyone who can | 99.4% | 677,461 | 6,144 | 1,892 | 12.26M | 4.09M | 1 / 5 / 35 | Lido 36% |
| Everyone but Lido's vault | 77.9% | 531,500 | 6,144 | 1,683 | 11.83M | 3.94M | 16 / 65 / 141 | Kraken 11% |
| Large first, 70% | 70% | 429,887 | 6,144 | 1,857 | 12.21M | 4.07M | 1 / 3 / 22 | Lido 37% |
| Large first, 50% | 50% | 354,866 | 6,144 | 32 | 10.13M | 3.38M | 1 / 2 / 3 | Lido 45% |
| Large first, 30% | 30% | 202,427 | 6,144 | 32 | 6.49M | 2.16M | **1 / 1 / 1** | **Lido 71%** |
| Small first, 70% | 70% | 476,581 | 6,144 | 1,444 | 11.49M | 3.83M | 35 / 96 / 176 | Kraken 8% |
| Small first, 50% | 50% | 325,797 | 6,144 | 761 | 10.04M | 3.35M | 106 / 181 / 281 | 0.6% |
| Small first, 30% | 30% | 249,373 | 6,144 | 98 | 4.93M | 1.64M | 186 / 424 / 676 | 0.4% |
| Consolidated first, 70% | 70% | 286,748 | 6,144 | 1,892 | 12.26M | 4.09M | 1 / 5 / 35 | Lido 36% |
| Consolidated first, 50% | 50% | 20,617 | 6,144 | 1,892 | 12.26M | 4.09M | 1 / 5 / 35 | Lido 36% |
| Consolidated first, 30% | 30% | 6,415 | 6,144 | 1,892 | 12.26M | 4.09M | 1 / 5 / 35 | Lido 36% |
| Random (seed 1), 70% | 70% | 494,188 | 6,144 | 1,536 | 11.97M | 3.99M | 1 / 3 / 33 | Lido 38% |
| Random (seed 1), 50% | 50% | 339,955 | 6,144 | 302 | 10.49M | 3.50M | 1 / 2 / 12 | Lido 43% |
| Random (seed 1), 30% | 30% | 261,286 | 6,144 | 32 | 4.61M | 1.54M | 11 / 34 / 70 | 14% |
| Wallets and EigenPods | 69.6% | 445,957 | 6,144 | 1,543 | 11.69M | 3.90M | 15 / 62 / 139 | Kraken 12% |
| Wallets only | 64.8% | 413,624 | 6,144 | 1,365 | 11.46M | 3.82M | 11 / 58 / 134 | Kraken 12% |

Random order over 20 seeds (median, range): the largest entity holds 21% (3–75%) of the core at 30%, 15% (7–46%) at
50% and 37% (11–38%) at 70%; one entity holds more than a third in 5, 8 and 12 of the 20 seeds, and more than two
thirds in 1 (at 30%); core stake is 6.20M (4.30–7.14M), 10.18M and 11.97M. Where Lido's share is below 36% in these
seeds, the vault registered only part of its validators (the last unit to register).

- **Lido's vault decides the coefficient, at any level.** Its 2,195 validators above the full-registration cut
  (1,473 at 2,048 ETH and 722 at 1,892–2,047 ETH; 4.47M ETH) fill more than a third of a 12.26M core whenever they
  register, and the
  coefficient at a third is 1. That holds at full registration too: with today's credentials, the 6,144 seats hold
  29% of all stake and Lido holds 36% of them. The 2 that [nakamoto-coefficient](2026-12-10-nakamoto-coefficient.md)
  reports for Lido as one entity rests on others consolidating by the fork; with merges at F (below) Lido falls to
  32% at full registration.
- **Large first is the concentrating order.** Lido is the first 21.5% of stake; at 30% it holds 71% of the core, more
  than two thirds, so it could justify and finalize alone. It drops below two thirds at 32%.
- **Consolidated first leaves the core unchanged and shrinks everything else.** The 6,144 largest validators are the
  same as at full registration, so the core is identical from 30% up; at 30% it is 96% of registered stake and the
  orbit draws from 271 candidates.
- **Small first and the class outcomes spread the core** (coefficient 11 to 186 at a third, as upper bounds), but the
  cut falls and so does core stake: 4.93M at 30% small first.
- **The core is always full.** Even the smallest registered population here (6,415 validators) exceeds 6,144.

With key merges at F, the core takes more stake but concentrates where large entities merge:

| Who registers, merged | Validators | Core | Cut | Core stake | A third of the core | Nakamoto at 1/3 / 1/2 / 2/3 | Largest in core |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Everyone who can | 429,948 | 6,144 | 231 | 28.54M | 9.51M | 2 / 5 / 85 | Lido 32% |
| Large first, 70% / 50% / 30% | 198,118 / 136,164 / 1,575 | 6,144 / 6,144 / **1,575** | 32 / 32 / 1,871 | 23.66M / 17.13M / 12.78M | 7.89M / 5.71M / 4.26M | 1/2/16, 1/1/2, **1/1/1** | Lido 39% / 53% / 72% |
| Small first, 70% / 50% / 30% | 428,410 / 296,619 / 233,529 | 6,144 | 84 / 64 / 34 | 16.26M / 11.98M / 5.50M | 5.42M / 3.99M / 1.83M | 51, 122, 203 at 1/3 | 7%, 1%, 0.4% |
| Consolidated first, 70% / 50% / 30% | 179,256 / 9,319 / 1,827 | 6,144 / 6,144 / **1,827** | 138 / 99 / 1,873 | 24.17M / 21.14M / 12.78M | 8.06M / 7.05M / 4.26M | 2, 3, 1 at 1/3 | Lido 27% / 22% / 35% |
| Wallets and EigenPods | 345,953 | 6,144 | 97 | 18.70M | 6.23M | 11 / 73 / 200 | 15% (one EOA) |

At 30% with merges, large first and consolidated first register fewer than 6,144 validators: the core holds all of
them and the orbit is empty (spec runs: an empty orbit works; `get_attester_base_reward` and the orbit scaling never
divide by an empty orbit).

### 2. The orbit and the draw rate

*Model.* The orbit is always 2,048 when at least 8,192 validators register; a candidate outside the core is drawn
with probability 2,048 / C each epoch and paid C / 2,048 times an epoch's flags when drawn. Fewer candidates mean more
frequent draws and steadier pay:

| Who registers | Orbit candidates C | Drawn every | Draws a month | Spread of a month's attestation pay |
| --- | ---: | --- | ---: | ---: |
| Everyone who can | 671,317 | 328 epochs (1.46 d) | 21 | 22% |
| Large first 70 / 50 / 30% | 423,743 / 348,722 / 196,283 | 207 / 170 / 96 epochs | 33 / 40 / 70 | 18 / 16 / 12% |
| Small first 30% | 243,229 | 119 epochs (0.53 d) | 57 | 13% |
| Wallets and EigenPods | 439,813 | 215 epochs (0.95 d) | 31 | 18% |
| Consolidated first 50 / 30% | 14,473 / 271 | 7 epochs / every epoch | 955 / 6,750 | 3% / 0 |

### 3. F and F+1: finality, proposers, PTC

**Finality (run).** In all 21 runs that complete, with every key holder voting, F is justified at the end of F and
finalized at the end of F+1, at 30, 50 and 70% in every order. F−1's attesting set is empty, so F−1 counts only
through Heze's own processing at the start of F. With the core's largest entity silent in F, justification matched
the two-thirds-of-the-core rule in every run; those runs did not land near the one-third boundary, so that the
denominator is the core's stake rests on reading `process_justification_and_finalization`, which divides by
`get_total_core_balance`. So at mainnet scale, F's finality needs two thirds of
the registered core online at F: a lone entity can delay it wherever it holds more than a third (Lido in every order
where it registers, table 1), and justify alone where it holds two thirds (Lido, large first, 30%).

**Proposers (run).** The upgrade recomputes the proposer lookahead of F and F+1 from registered candidates, so every
slot of F and F+1 has a registered proposer at any level. The trial that keeps Heze's proposers for F
([upgrade-boundary](2026-12-10-upgrade-boundary.md) §9) would miss the slots Heze gave to unregistered validators: in
expectation 32 · (1 − q) slots, q the registered share of Heze's active stake: 10.5, 16.6 and 22.8 of F's 32 slots
at 70, 50 and 30% registered.

**PTC (run for the mechanism, model for rates).** Heze drew the PTC of F and F+1; the upgrade keeps each committee's
first 32 seats. In every run a seat could vote exactly when its holder kept a key; unregistered validators, exiting
validators and merge sources hold the legacy key, which nothing signs. A timely payload over the PTC needs 17 of 32
([ptc-at-32](2026-12-11-ptc-at-32.md)). The share of seats able to vote is the registered share of Heze's active stake
(44.34M, exiting validators included):

| Registered | Seats able to vote | Slots below 17, per slot | Expected over F and F+1 (64 slots) | At least one slot |
| ---: | ---: | ---: | ---: | ---: |
| 99.4% (everyone who can) | 95% | 1e-13 | 7e-12 | 7e-12 |
| 77.9% (everyone but Lido) | 75% | 0.22% | 0.14 | 13% |
| 70% | 67% | 3.2% | 2.1 | 88% |
| 69.6% (wallets and EigenPods) | 67% | 3.6% | 2.3 | 91% |
| 50% | 48% | 66% | 42 | 100% |
| 30% | 29% | ~100% | 64 | 100% |

With key merges the sources' seats are empty as well, and the rates are those of the registered stake *less* the
merged sources: 7–43% of seats can vote in the merged scenarios, 50% even at full registration, so 36 to 64 slots of
F and F+1 fail. The merge-source remap trial ([ptc-at-32](2026-12-11-ptc-at-32.md)) restores the unmerged rates but
not more. Drawing F's and F+1's PTC from the upgraded state instead, with PQ's `compute_ptc`, gave seats only to key
holders in all 21 completing runs, at every level and with merges
([finding](../findings/2026-12-11-low-registration-ptc-at-the-upgrade.md)). What a slot without a PTC majority loses
is the payload protection, not liveness: a boosted next proposer can build on the empty payload and orphan a timely
one.

**An edge case at toy sizes (run).** In 3 of the 24 runs, merges left fewer attesting validators than slots in an
epoch (3 or 6 against 8 on minimal), as the model predicted. A slot then has no committee and `compute_ptc` fails its `assert total > 0` at the
end of F, so no state transition past F exists. On mainnet this needs fewer than 32 registered validators; the
smallest population above has 1,575.

### 4. Issuance and pay

*Model, from the spec's formulas.* The base reward reads all active stake S (`get_total_active_stake`), and the
unregistered stake is not active from F, so from F's first block every validator's base reward is that of the smaller
S. Expected pay per validator is the same in the core and the orbit, as at full registration:

| Registered | S | Base reward per increment (Gwei/epoch) | Consensus yield at full participation | × full registration | Issuance a year |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 99.4% | 42.31M | 311 | 2.56% | 1.00 | 1,081k ETH |
| 70% | 29.81M | 370 | 3.04% | 1.19 | 906k ETH |
| 50% | 21.29M | 438 | 3.60% | 1.41 | 766k ETH |
| 30% | 12.77M | 566 | 4.65% | 1.82 | 594k ETH |

Issuance follows √S, so it falls to 84%, 71% and 55% of full registration, while each remaining validator earns
1.19–1.82 times as much. The spec runs reproduced the base reward per increment exactly in every run.

### 5. Exits and the withdrawal sweep

*Run on minimal, model for mainnet.* Every unregistered validator gets `exit_epoch` F with no churn and becomes
withdrawable at F + 16,384 epochs (72.8 days), or earlier if already due; merge sources exit at F with nothing. The
exit queue is carried from Heze (`earliest_exit_epoch` unchanged; run), and 0x00 validators are never withdrawn (run).

| Who registers | Exited at F | Of which 0x00, locked | Validators withdrawn in full | Sweep pass before (days) | Pass that withdraws them (days) | Re-entry of that stake at the activation churn (days) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 30% (any order) | 29.81M | 0.27M | 416k–671k | 0.0–2.2 | 5.7–5.8 | 517–933 |
| 50% (any order) | 21.29M | 0.27M | 323k–657k | 0.0–3.0 | 5.7–5.8 | 370 |
| 70% (any order) | 12.77M | 0.27M | 183k–391k | 2.3–4.1 | 5.7–5.8 | 222 |
| Wallets and EigenPods | 12.95M | 0.27M | 231,504 | 3.7 | 5.7 | 225 |

- **The release lands in about six days, 72.8 days after F.** All unregistered validators become withdrawable in the
  same epoch, and the sweep withdraws at most 16 per payload, so one pass of 5.7–5.8 days pays out 12.5–29.5M ETH,
  about 2–5M ETH a day. In the minimal runs every unregistered validator with an address was withdrawn within that one
  pass, in exactly the payload count the model predicts. During it the skims of registered validators wait for the
  longer pass (today's pass is 6.1 days).
- **Re-entry is slow.** The activation churn reads the attesting set's stake T, capped at 256 ETH an epoch; at 30%
  large first T is 6.56M and the churn 200 ETH. Bringing the exited stake back by deposit takes 222 days at 70% and
  370 days at 50%; at 30%, 517 to 933 days depending on T. These divide all exited stake, the 0.27M ETH of 0x00
  validators included, which can never redeposit; they are about 1% high.
  Re-entry can also wait behind deposits that name validators exited at F: each is postponed until its validator is
  withdrawable and counts against the 16 deposits processed an epoch
  ([postponed-deposits](../findings/2026-12-11-postponed-deposits-hold-queue.md)). With 183k–671k validators exited
  at F, top-ups still sent to them by pools or tooling would hold up the queue (reasoned, not run).
- **The exit queue after F.** The carried queue is whatever Heze holds at F: on the snapshot its tail is epoch
  500,887, 25.6 days out, and every validator in it is exited at F anyway, since Heze removed its
  registration. New exits after F drain at T / 32,768: 377 ETH an epoch at full registration with today's credentials
  (11.8 days per 1M ETH), 200 at 30% large first (22.2 days), 142 at 30% random (31 days), 873 with every owner merged
  (5.1 days), against 1,353 (3.3 days) for Heze's churn on the snapshot's 44.34M. That churn reads the attesting set by
  design ([two-totals](2026-12-10-two-totals-at-the-fork.md)); low registration only lowers T further.

### 6. The lowest registration that meets the security goals

The design's goals are relative (shares of the core, shares of the vote), so registration level alone breaks none
of them; it scales every absolute cost with the registered and core stake, and it changes who holds the shares. The
goals below are read from the records; the bars are this record's reading, for the owners to set.

| Goal | At full registration (today / merged) | Lowest registration that meets it, by who registers (as-is: scan in 2-point steps; merged: lowest of the 30/50/70% runs) |
| --- | --- | --- |
| Every slot of F and F+1 has a registered proposer | yes | any level |
| Fewer than one slot of F and F+1 without 17 PTC voters | yes / **no** (36 slots) | **74%** in every order (72%: 1.2 slots; 72.5% exactly; about 70% if Heze's exit queue has emptied by F). With merges: never; with the remap trial, 74%; with a redraw from the upgraded state, any level |
| No entity holds two thirds of the core (it could justify alone) | yes | large first **32%**; consolidated first 12%; small first and the class outcomes: any level; random: at 30%, 1 of 20 seeds fails (Lido 75%) |
| No entity holds a third of the core (it could stall finality alone) | **no**: Lido 36% / yes: 32% | as-is: never once Lido's vault registers (36–71%); holds where Lido does not register (small first, the class outcomes, everyone but Lido). Merged: large first not met at 70% (39%) |
| A third of the core at least the design's lowest stated figure, 4.08M ETH (today's credentials) | 4.09M / 9.51M | as-is: consolidated first 30%, large first 82%, random 96%, small first not below 99% (3.97M at 90%). Merged: 30% large and consolidated first (4.26M), small first 70% (5.42M) |

**What breaks first, as registration falls:**

1. **The PTC of F and F+1, below about 70–73%.** It is transient (64 slots) and costs payload protection, not safety or
   liveness, but it is the first goal to fail in every order, and with merges it fails at any level. A redraw from the
   upgraded state removes it (finding).
2. **Concentration in the core, by who registers rather than how many.** If Lido's vault registers, it alone can
   stall F's finality at any level from 30% (with today's credentials, also at full registration), and below 32%
   registration with large operators first it can justify alone. If it does not register, the core spreads out.
3. **Absolute costs, roughly with registered stake.** A third of the core falls to 1.5–2.2M ETH at 30% unless
   consolidated stake registers first (4.1M); every attack the calibration rule prices at "about 30% of stake" costs
   30% of the registered stake: 3.8M ETH at 30% registered against 12.7M at full.

Not breaking: the core stays full (6,144) and the orbit 2,048 at every level as validators stand; signers stay within
8,192 an epoch; the base reward and issuance follow the curve; core entry churn is T / 131,072 (no floor) and the
exit churn T / 32,768 (floor 128 ETH, which binds only below T = 4.19M), so their ratio to the attesting stake, and so
the weak subjectivity period, stays about as at full registration (reasoned, not computed). The activation churn does
change: capped at 256 ETH above T = 8.39M (as at full registration, T = 12.36M), it is T / 32,768 below, about 1.5
times more per unit of T in the 30% cases.

**The numbers a go/no-go rule would use**, from this record: the registered share of today's stake; the share of
Heze's active stake that keeps a key (PTC of F and F+1, threshold about 0.70, exactly 0.696, of Heze's active stake); the largest
entity's share of the core that registration would produce (Lido's vault: 36% with today's credentials); the core's
stake (a third of it is accountable safety); and the exited stake that the sweep releases 72.8 days after F.

### Reasoned, not run

- How stakers react: a 4.65% yield at 30% registration invites deposits, but the activation churn admits at most
  57,600 ETH a day.
- Fork choice in F while the justified checkpoint is before F: a rush of registrations in F−2 and F−1 changes the
  justified checkpoint's core against the chain's ([upgrade-boundary](2026-12-10-upgrade-boundary.md) §3); low
  registration makes such a rush likelier, but this record did not measure turnover.
- Validators that registered but are offline at F count as silent core stake; each point of them adds a point to the
  stake needed for finality and to the PTC's empty seats.
- Lido split by operator, and multi-address entities joined, would change the coefficients (lower and higher
  respectively); neither was done here.

## What it means for the spec

- **Redraw the PTC of F and F+1 at the upgrade** from the upgraded state with PQ's `compute_ptc`, as the upgrade
  already does for proposers and as Gloas's upgrade did with `initialize_ptc_window`. It removes the first goal to
  fail at low registration, and makes the merge-source remap unnecessary. See the
  [finding](../findings/2026-12-11-low-registration-ptc-at-the-upgrade.md).
- No other spec change is proposed. The upgrade itself copes with every level tested: the core fills, the orbit is
  drawn or empty without error, F is justified and finalized on schedule when two thirds of the core vote, and the
  unregistered stake leaves without churn.
- For the owners' go/no-go rule: the registration level that matters most is not a single number. The PTC of F and
  F+1 needs about 70–73%; the core's concentration depends on whether Lido's vault (and its 2,195 validators above
  the cut) registers and on how much others consolidate or merge by F.

## Open questions

- The snapshot is today's: by the fork more stake will have consolidated, which raises the core's stake and dilutes
  Lido's 2,048-ETH validators; rerun the model on a state from the last weeks before F.
- Entity labels undercount multi-address entities; a labelled validator set (per operator, Lido split) would tighten
  every coefficient here.
- Whether a fork with a third or more of the core in one entity is acceptable at all is a go/no-go question, not a
  spec one.
- The trial that keeps Heze's proposers for F costs 10.5 to 22.8 of F's 32 slots at 70 to 30% registration; it should
  be weighed against that if registration may be low.
