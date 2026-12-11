---
kind: finding
title: The last proposer of an epoch can choose between two orbit draws for its own validators outside the core, worth up to about 0.2% a year of a large holder's income when it keeps mid-size validators below the core's bar
status: open
severity: low
authors: casparschwa:orbit-7
task: #23
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/analysis/2026-12-11-core-orbit-incentive-gaps.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-11-leak-core-and-orbit.md
updated: 2026-12-11
---

## Summary

The orbit of epoch E+2 is drawn from the RANDAO mix at the end of epoch E, so the proposer of E's last slot chooses,
by publishing or withholding its block, between two independent orbit draws. Each draw pays a validator outside the
core C/K epochs of flag rewards, so a holder with validators outside the core can raise its expected pay above what
the design intends, which is the same expected pay as a core member. The gain is about 0.01% a year or less for a 1%
holder, and up to about 0.2% of a large holder's income when it keeps mid-size validators just below the core's bar
(0.21% for a fifth of stake in 96-ETH validators at today's credentials; 0.13% for a fifth of stake with 4.9M ETH in
256-ETH validators at the Hegotá forecast). In 32-ETH validators it stays under 0.08%. It grows with the balance of
the validators kept below the bar, so it pulls against consolidating into the core, as the leak shelter does.

## Where

`specs/_features/pq/beacon-chain.md` at the SHA above: `process_attesting_set_update` (fixes the set of
`current_epoch + MIN_SEED_LOOKAHEAD + 1`), `compute_orbit` (seed `get_seed(state, epoch, DOMAIN_ORBIT)`, which reads the
mix at `epoch - MIN_SEED_LOOKAHEAD - 1`), and the scaling at the end of `get_flag_index_deltas`. `get_core_rank`
breaks ties at the core's cut with the same seed, so the same proposer also picks which tied validators enter or leave
the core; with equal expected pay inside and outside, that part is worth about nothing outside a leak.

## Evidence

- Spec run, `notes/analysis/2026-12-11-core-orbit-incentive-gaps/randao_orbit_check.py` (minimal preset, CORE_SIZE
  16, ORBIT_SIZE 32, 2,048 candidates outside the core, one holder owning 512): over 300 epochs,
  `process_attesting_set_update` under two mixes differing by a random 32-byte value, standing in for the last
  block's reveal (PQ's `process_randao` hashes the reveal into the mix), gave the holder a different seat count in 90% of them. The spread of the difference, 3.40 seats, and the average gain from picking the
  better mix, 1.36 seats, match two independent hypergeometric draws (3.44 and 1.37).
- Model, `yield_model.py` in the same folder (output `randao_orbit.csv`), at 42.58M ETH active, a withheld block
  costing its 0.0516 ETH proposer reward plus an EL payment drawn from 30 days of MEV-Boost payments, one tail slot:

| Population | C/K used | Holder's stake share | Kept outside the core | Gain a year | Share of all its income | Today's sync-committee choice, same holder |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Today's credentials | 237.0 | 20% | 8.5M ETH in 96-ETH validators | 544 ETH | 0.21% | 65 ETH |
| Today's credentials | 323.6 | 20% | 8.5M ETH in 32-ETH validators | 196 ETH | 0.077% | 65 ETH |
| Hegotá forecast | 80.5 | 20% | 4.9M ETH in 256-ETH validators | 326 ETH | 0.13% | 65 ETH |
| Hegotá forecast | 117.2 | 5% | 2.1M ETH in 256-ETH validators | 57 ETH | 0.089% | 9 ETH |
| Hegotá forecast | 145.6 | 5% | 2.1M ETH in 32-ETH validators | 1.9 ETH | 0.003% | 9 ETH |
| Plateau | 22.8 | 20% | 1.5M ETH in 768-ETH validators | 72 ETH | 0.028% | 65 ETH |
| Any | 38.5–319.3 | 1% | 0.43M ETH in mid-size validators | 1.1–1.6 ETH | about 0.01% | 0.7 ETH |

  C/K is lowered from the population's (323.6, 145.6, 44.7) when the holder's stake sits in validators larger than
  32 ETH, since the population counts that stake as 32-ETH validators.

  The sync committee, removed in PQ, gave the same kind of choice once per 256 epochs; the orbit's is worth more
  than it only for holders with millions of ETH outside the core in mid-size validators.

## Proposed fix

The owners would be choosing between:

1. **Accept and state it** (no code). One sentence in the note of `get_flag_index_deltas` or the introduction's
   attesting-set item: the last proposer of an epoch can choose between two orbit draws for the epoch after next,
   which is worth up to about 0.2% a year to large holders that keep mid-size validators outside the core. Cost: the
   incentive stays.
2. **Draw the orbit as one permutation per cycle.** Shuffle the candidates outside the core once per cycle of
   ⌈C/K⌉ epochs and take the cycle's i-th block of K as epoch i's orbit, so each candidate is drawn once per cycle.
   The seed then matters only at cycle starts, a draw's timing within a cycle is worth nothing in expectation, and the
   attestation-income spread outside the core disappears. Cost, estimated: about 10–20 spec lines (a cycle start and
   seed in the state, and a rule for candidates that enter or leave mid-cycle), and every validator's duty is known up
   to a cycle ahead (about 0.65 days at the Hegotá forecast), which is the "nodes can sleep between turns" objection
   that dropped the fixed schedule (LESSONS.md, 2026-12-09).
3. **A larger orbit.** The spread of the choice scales with b·√(N·C/K), so doubling ORBIT_SIZE cuts it by about √2;
   since the withheld block's cost is fixed, the net gain falls by more, roughly half. Cost: twice the orbit's
   signatures in every block, against the block budget in the networking record.

The cheapest is 1. Option 2 is the only one that removes the gain.

## Resolution

