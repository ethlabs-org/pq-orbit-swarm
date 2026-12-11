---
kind: analysis
title: At MaxEB 8,192 an attacker that packs its stake into 8,192-ETH validators holds a third of a slot committee once a year with about 16% of the vote at the Hegotá forecast whatever the set design, and with 12–15% while honest validators stay unconsolidated; the 128-member PTC follows the attacker's vote share, and the 40% payload margin's theft and griefing costs are accepted risks
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@b9cc5af44ab45b7ab5765ef34f42bac7a51295ad, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-11-ptc-at-32.md
updated: 2026-12-11
---

## Question

Slot committees are cut from a shuffle that ignores balances, and then each member votes with its effective
balance. With effective balances from 32 to 8,192 ETH, how much more than its overall share can an attacker hold
in one slot's committee, or in the payload timeliness committee (PTC) drawn from it? How does that depend on
MaxEB and on the design of the attesting set? How many local reorgs does it allow? Which PTC size and payload
vote margin should pq-orbit use?

## Method

**What the spec does** (at 30c8fc45e):

- Each epoch the attesting set (the 6,144-seat core plus the 2,048-seat orbit) is shuffled by count into 32 slots
  of 256 members, on average 192 from the core and 64 from the orbit. Each member's vote counts at its effective
  balance.
- Fork choice and fast confirmation weigh only the core's votes
  ([fork-choice.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/fork-choice.md),
  since [b9cc5af44](https://github.com/ethlabs-org/consensus-specs/commit/b9cc5af44ab45b7ab5765ef34f42bac7a51295ad)).
  FFG counts the core's target votes over a whole epoch, so it sees stake shares exactly and does not depend on
  how committees are cut.
- `compute_ptc` walks the slot's committees in their shuffled order and accepts each member with probability
  `effective_balance / MAX_EFFECTIVE_BALANCE_PQ` until it has `PTC_SIZE_PQ` = 128 seats, wrapping to the start
  if needed
  ([beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md)).
- `should_extend_payload` keeps a timely payload ahead of an honest proposer that built on the empty payload only
  if the PTC's "yes" votes are a majority and exceed the "no" votes by more than 40% of the 128 positions
  (`has_payload_vote_margin`, reusing `PROPOSER_SCORE_BOOST`). This is "the PTC margin".

**Populations.** Built from the finalized mainnet beacon state at slot 15,805,056 (2026-12-05, 43.85M ETH):
the snapshot as is; the Hegotá forecast (77.5% of stake consolidated, the share forecast for when the Hegotá
upgrade ships); and the plateau (93%, where voluntary consolidation is expected to level off). In the last two,
owners merge to the MaxEB at the fork. The "combined bad case" adds 70.5% consolidation, half of owners merging,
and Lido's vault and EigenPods unregistered.

**Attacker.** The worst placement owns the largest validators and repacks its own stake at the MaxEB, whatever
honest validators do ("heavy", or "in the largest validators"). "Spread" gives each validator to the attacker
with probability α. Two conventions for α appear below, and they differ by the core's share of stake (77% at
Hegotá, 91% at the plateau):

- **Vote share:** α of the weight that votes.
- **Stake share:** α of all stake. An attacker in the largest validators sits entirely in the core, so its vote
  share is α divided by the core's share of stake: 25% of stake is 32.4% of the vote at Hegotá.

**Events.**

- *Slot majority:* the attacker holds more than half of one slot's committee weight.
- *Ex-post reorg:* the attacker proposes slot n+1, withholds its slot-n votes, and orphans the honest block at n.
  It succeeds if the honest slot-n weight is below 40% of an average slot's weight (the boost).
- *Ex-ante reorg:* the attacker proposes slot n, withholds its block and votes, and overturns the honest block
  at n+1. It succeeds if A_n > 0.4·W̄ or A_n + A_{n+1} > H_{n+1}. Fork choice keeps the attacker's withheld slot-n
  votes next to its slot-n+1 votes, so two attacker committees face one honest committee: the threshold is about
  a third of the vote in any design.
- *Payload theft:* the attacker proposes slot n+1 and builds on the empty payload although slot n's payload was
  timely. With the margin it needs 39 of 128 PTC positions voting "no". The builder of slot n still pays its bid.
- *PTC griefing:* PTC members send "no" to the next proposer and "yes" to everyone else, so attesters overrule an
  honest proposer that built on the empty payload. With the margin this needs 27 of 128 equivocating positions.

**Computation.** Exact where possible: hypergeometric in the count of attacker and honest validators at the
largest balance, other members on a 32-ETH lattice, and an FFT convolution for slot-majority tails. The PTC uses
a dynamic program over the spec's walk, with importance sampling for rare tails. Two-slot and ex-ante events use
a Monte Carlo of whole shuffled epochs (consecutive slots of one shuffle). A year is 2,629,800 slots. Python 3.12,
numpy 2.1.3, scipy 1.14.1; each run takes minutes on 8 cores. The populations need the full validator snapshot,
which is not shipped. [`2026-12-10-committee-security/tails.py`](2026-12-10-committee-security/tails.py) is a
self-contained two-balance version of the tail computation (section 1). Run it with
`uv run --python 3.12 --with scipy==1.14.1 --with numpy==2.1.3 python3 tails.py`.

## Result

### 1. The attacker sets its own tail, and MaxEB bounds it

Per-slot security depends on the slot's stake counted in MaxEB units. For any set, the attacker's share W of a
slot's committee weight has an effective committee size

K_eff = α(1 − α) / Var(W) ≥ (S / 32) / MaxEB,

where S is the stake that votes. Neither the set size nor the smallest balance enters. The bound is reached when
most stake sits in validators at the MaxEB, and an attacker can get close to it alone by packing its own stake
that way.

Our earlier analysis (2026-12-09) corrected the public MaxEB security note (notes.ethereum.org/@fradamt/meb-increase-security),
which asked only about committee majorities and treated consolidation as one network-wide level. With two balance
classes, S = 34.4M ETH, a 25% threshold (the one-slot fast confirmation bound) and at most one failing slot a
year:

| Balances | Largest α | Loss against 25% |
| --- | ---: | ---: |
| All 32 ETH | 23.86% | 1.1 pp |
| All 2,048 ETH | 16.58% | 8.4 pp |
| Attacker 2,048, honest 32 | 17.74% | 7.3 pp |
| Attacker 32, honest 2,048 | 20.36% | 4.6 pp |

So "most stake today is 32 ETH, so the loss is small" is wrong: the attacker chooses its own balances. Windows of
several slots shrink the loss (7.3, 5.2, 3.6 and 2.4 pp for 1, 2, 4 and 8 slots), and a full epoch has none,
which is why FFG is unaffected. The table is `tails.py`'s output (T1, T2).

### 2. Attacker size that reaches a slot-committee threshold once a year

Largest vote share α whose share of one slot committee reaches θ at most once a year. The attacker is at the
MaxEB and the honest population merged at the same MaxEB. Each cell gives top 2^13 / top 2^14 / core 6,144 +
orbit 2,048:

| θ | Population | MaxEB 2,048 | MaxEB 4,096 | MaxEB 8,192 |
| --- | --- | --- | --- | --- |
| 20% | today | 9.8 / 10.9 / 8.6% | 7.5 / 8.5 / 6.3% | 4.9 / 5.8 / 3.6% |
| 20% | Hegotá | 10.0 / 12.4 / 8.7% | 9.8 / 10.0 / 8.7% | 7.0 / 7.0 / 7.0% |
| 20% | plateau | 10.0 / 12.4 / 8.9% | 10.0 / 10.7 / 8.7% | 7.8 / 7.9 / 7.8% |
| 1/3 | today | 20.2 / 21.9 / 18.5% | 17.7 / 19.0 / 15.8% | 13.7 / 15.2 / 11.7% |
| 1/3 | Hegotá | 20.4 / 23.8 / 18.7% | 20.2 / 20.5 / 18.6% | 16.2 / 16.2 / 16.1% |
| 1/3 | plateau | 20.4 / 23.8 / 18.9% | 20.4 / 21.5 / 18.7% | 17.5 / 17.5 / 17.3% |
| 1/2 | today | 35.1 / 37.4 / 32.9% | 33.3 / 34.7 / 31.1% | 29.4 / 30.6 / 27.1% |
| 1/2 | Hegotá | 35.0 / 39.3 / 33.1% | 35.0 / 35.6 / 33.0% | 30.2 / 30.2 / 30.0% |
| 1/2 | plateau | 35.0 / 39.3 / 33.3% | 35.0 / 36.8 / 33.1% | 31.9 / 32.0 / 31.6% |

- At 8,192 the designs converge: a slot holds about 165 MaxEB units of stake, so the set size stops mattering.
  At 2,048 and 4,096 the top 2^14 is best and the core plus orbit is worst.
- "today" (honest validators unconsolidated, attacker consolidated) is the worst row at 8,192.
- The core plus orbit's effective committee size is 141 at Hegotá and 168 at the plateau at 8,192, against 194
  and 196 at 4,096.

### 3. Slot majorities: end state and fork day (top-N design, 16,384 seats)

An independent re-check reproduced the earlier top-N figures exactly and corrected one premise: the key merge
sets the 8,192 cap on day one, so the fork, not the end state, is the weak point.

| | K_eff (floor) | 1/3 attacker, slot majorities a year | 1/4 attacker |
| --- | ---: | ---: | ---: |
| Full consolidation at 2,048 | 509 (505) | about 0 | about 0 |
| Full consolidation at 8,192 | 181 (164) | 2.5 | 3e-7 |
| Fork day at 8,192, Hegotá / plateau / pessimistic | 138 / 166 / 126 | 61 / 9.5 / 126 | at most 0.003 |
| Full consolidation at 16,384 | 94 (82) | 672 | 0.14 |

16,384 is material: a third of the stake holds a slot majority about twice a day. 32,768 and above is unsafe: a
quarter holds a slot majority 126 or more times a year. These rows were computed for top N. The core plus orbit
has a lower K_eff at 8,192 (141 at Hegotá), so we infer its slot-majority rates are at least as high; section 2
gives its thresholds directly.

### 4. Local reorgs

A public claim held that "at MaxEB 8,192 a 33% attacker gets 8 local reorgs a year". It is the old note's model
(every validator at 8,192, slot majority counted every slot), and it reproduces: 8.2 a year. But a slot majority
is the wrong event for the spec's fork choice. The ex-ante reorg needs only about a third of the vote, and at 33%
it succeeds in about half of the attacker's opportunities in every design and at every MaxEB, today's mainnet
included: about 297,000 a year. What MaxEB decides is the range from 20% to 30%.

Ex-ante reorgs a year at 25% of the vote, attacker at the MaxEB (top 2^13 / top 2^14 / core plus orbit):

| Population | MaxEB 2,048 | MaxEB 4,096 | MaxEB 8,192 |
| --- | --- | --- | --- |
| Hegotá | 10 / 0.003 / 130 | 14 / 17 / 149 | 1,210 / 1,465 / 1,243 |
| Plateau | – | – / – / 137 | 400 / 550 / 476 |

Ex-post reorgs at 25% of the vote stay below 0.4 a year everywhere.

The vote-share convention flatters small caps on the core plus orbit, because at 4,096 the core holds only 57.6%
of stake. Held at the same stake (25% of stake in the largest validators; ex-ante from consecutive slots of one
shuffle, proposers drawn by stake from all candidates):

| | MaxEB 8,192 | MaxEB 4,096 |
| --- | ---: | ---: |
| Ex-ante reorgs a year, Hegotá: attacker in largest / spread | 188,500 / 1,254 | 447,000–493,000 / 167 |
| Ex-ante reorgs a year, plateau: in largest / spread | 6,310 / 459 | 95,000–493,000 / 158 |
| Ex-post reorgs a year at a third of stake, Hegotá, in largest | 162 | 1,860–224,000 |
| Two-slot reorgs a year at a third of stake, Hegotá, in largest | 189 | 14,000–276,000 |

The 188,500 is large because 25% of stake held in the largest validators is 32.4% of the vote at Hegotá, near
the ex-ante threshold. The event exists at a third of the vote in any design. What the cap and the core size
decide is how little stake reaches a third of the vote.

### 5. The PTC: size, walk and margin

*Superseded for PTC size: the spec now uses 32; see [ptc-at-32](2026-12-11-ptc-at-32.md). This section analyses 128.*

**The walk follows the attacker's vote share.** Up to MaxEB 8,192, the 128 seats are close to a stake-weighted
draw, so the attacker's seats follow Bin(128, v), with v its vote share. The committee's own composition hardly
enters. The earlier model drew each seat from the committee with probability W, which overstated PTC capture: at
8,192 on top N, a third of stake wins a strict PTC majority (65 or more of 128 seats) about 106 times a year, not
3,400, and the same as at 2,048 (105). Above 8,192 the walk wraps and capture grows with MaxEB. On the core plus
orbit at Hegotá a pass accepts about 125 members, and the walk matches Bin(128, v) in every checked cell (spread
25%: theft 0.098 against 0.094).

**Size.** Gloas uses 512, upstream's PQ feature (ethereum/consensus-specs branch `pq` at 764c4c7ae) uses 32, and
pq-orbit uses 128. PTC votes are raw XMSS signatures (1,894 bytes at 30c8fc45e) sent to every node. Theft odds
per own slot for spread stake, Bin(n, α), computed for this record:

| PTC size | Signature bytes a slot | Theft with the 40% margin: 20% / 25% / 30% / 1/3 | Theft, majority rule only: 20% / 25% / 1/3 |
| ---: | ---: | --- | --- |
| 32 | 61 kB | 0.090 / 0.26 / 0.51 / 0.66 | 1.4e-4 / 2.0e-3 / 0.038 |
| **128** | **242 kB** | **0.0032 / 0.094 / 0.49 / 0.78** | 3.7e-14 / 1.1e-9 / 7.2e-5 |
| 512 | 970 kB | 3.9e-8 / 0.0053 / 0.50 / 0.95 | about 0 |

128 cuts the PTC's message count to a quarter of Gloas's, but not its bytes: at about 1,944 B a message
(signature plus data) 128 votes are about 249 kB a slot, against 512 × 146 B ≈ 75 kB in Gloas, about 3.3 times
more. Against 32 it keeps theft at or below 0.094 per own slot up to 25% of the vote, where 32 gives 0.26; from
about 30% the sizes converge. The owners settled 128 on 2026-12-06. Against 256 the difference (with spread stake,
a third of stake holds at least half of a 128-member PTC, 64 or more seats, about 190 slots a year under
Bin(128, 1/3), and well under once a year at 256) did not count under the calibration rule below.

**The margin.** Blocks no longer carry PTC votes, so a member can show "no" to the next proposer and "yes" to
everyone else. The margin protects an honest proposer that built on the empty payload: attesters overrule it only
if "yes" exceeds "no" by more than 51 of 128 positions, so equivocators need more than half that margin (27
positions). The cost is that a proposer whose set holds 39 "no" positions can drop a timely payload, where the
majority rule needs 64. No margin value both stops the griefing and keeps theft at today's level, because an
attester cannot tell the two cases apart. The owners (fradamt) chose the 40% margin on 2026-12-06 and later
confirmed it.

**Accepted risks**, on the core plus orbit at MaxEB 8,192, Hegotá (plateau), with a PTC of 128. At 32 the theft and
griefing rows change; [ptc-at-32](2026-12-11-ptc-at-32.md) gives them. The reorg row does not involve the PTC.

| Risk | 25% of stake in the largest validators | 25% spread |
| --- | --- | --- |
| Payload theft, odds per own slot | 0.71 (0.24) | 0.094 |
| PTC griefing at 20% of stake, share of slots | 91% (62%) | 41% |
| Ex-post boost reorgs at a third of stake, a year | 162 (0.01) | 0.12 |

A coordinated set holding 25 / 30 / 33% of PTC positions that must also propose the next block drops a timely
payload in about 0.094 / 0.49 / 0.78 of the slots it proposes (the table above), which is about 2.4 / 15 / 25% of
all slots. The **calibration rule** the owners set for this fork is that an adversary gaining a few percentage
points, or attacks needing about 30% of stake, do not drive decisions. Under it these figures are accepted and
stated, not fixed. Two trial changes, not in the spec at 30c8fc45e, would limit what can be limited: not counting
votes from members already slashed
([db1c2e1e6](https://github.com/ethlabs-org/consensus-specs/commit/db1c2e1e6cf2958918063cd969223fea256ee819)), and
counting a member with two different votes as absent, with the second vote forwarded once in gossip
([6ab6ebfce](https://github.com/ethlabs-org/consensus-specs/commit/6ab6ebfce5f7ea80b17582a1d946ab33a8d034a3)). At
30c8fc45e `on_payload_attestation_message` keeps a member's last vote with no slashed check, and gossip IGNOREs a
second vote from the same member, so it is not forwarded. See
[upgrade-boundary](2026-12-10-upgrade-boundary.md) §7.

## What it means for the spec

- MaxEB 8,192 is the ceiling for count-sampled committees at today's stake. 16,384 would need a different
  committee draw (below).
- Per-slot rules that treat one committee as a sample of the stake, such as single-slot fast confirmation with
  its 25% bound, lose several percentage points of margin at 8,192: a 20% attacker exceeds 25% of one slot's
  weight in about 5% of slots on top N at full consolidation. Multi-slot windows recover most of it.
- The earlier risk figures counted orbit votes in fork choice. Since b9cc5af44 only the core counts. The orbit
  held 0.15–0.9% of the weight, so we infer the figures move by less than their stated precision; they were not
  rerun.
- No spec change is proposed. PTC size, margin and MaxEB are as in the spec at 30c8fc45e.

## Open questions

- **Drawing committees by stake.** If each slot drew its members in proportion to effective balance, with each
  draw counting one unit, the attacker's share would follow Bin(K, v) at any MaxEB: on a 4,096 core at MaxEB
  16,384, ex-post reorgs at a third fall from 6,100 to about 1 a year. A fixed committee size and equal weight per
  vote carry the benefit. It does not change theft, griefing or ex-ante reorgs, which follow vote share. Not
  specified.
- **Drawing the PTC from the whole attesting set** rather than the slot's committees would make it Bin(128, v) at
  any MaxEB. A one-call change, not taken.
- Not modelled: RANDAO bias, runs of several attacker slots (which lower the ex-ante threshold to 1/(k+2)),
  Gloas payload nodes in reorg events, vote splitting, and entity grouping beyond withdrawal address. Each would
  raise the rates.
- The fork-day populations were not run through the PTC walk on the core plus orbit. By inference they land near
  Bin(128, v).
