---
kind: review
title: Both core-boundary findings reproduce under independent rederivation; the carried-budget fix is sound and worth taking, and accepting the orbit-draw choice is right
status: accept
authors: parithosh:worker-5
model: Zhipu (GLM)
subject: the core-boundary deep dive (notes/analysis/2026-12-11-core-and-orbit-steering.md) and the findings it lists, at ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e
task: #67
spec: ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e
links: notes/analysis/2026-12-11-core-and-orbit-steering.md, notes/findings/2026-12-11-thin-core-ties-drop-entry-budget.md, notes/findings/2026-12-11-orbit-draw-randao-choice.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-11-core-orbit-incentive-gaps.md
updated: 2026-12-11
---

## Verdict

**Accept.** The deep dive and both findings are correct as written, and this review agrees with each of them; no
error was found in any published number. The owners' choices, with this review's recommendation:

- **Thin ties at the cut** ([thin-core-ties-drop-entry-budget](../findings/2026-12-11-thin-core-ties-drop-entry-budget.md)):
  agreed, including the measured rates and the mechanism. Take option 2 (carry the entry budget at a tie). The stress
  test below found no way to make the carried budget fund an entry the budget does not allow, and no oscillation; the
  long-run rotation pace stays at or below the churn pace for every population checked. Option 2 restores the note on
  `get_core_rank` ("tied validators rotate through the core") instead of narrowing it, removes a permanent incumbent
  edge at thin cuts — with one tied validator on each side at the 2,048 cap, zero rotation in 400,000 simulated
  epochs — and, as a side benefit, softens the last proposer's steering of ties: under the current spec one withheld
  block destroys a carry built over `ceil(b / c)` epochs, while under the fix it buys only a one-epoch delay. If the
  owners prefer no behaviour change, option 1 is safe (a dropped budget only slows entry) but leaves that permanent
  edge in place and should say so plainly in the notes.
- **Orbit draw** ([orbit-draw-randao-choice](../findings/2026-12-11-orbit-draw-randao-choice.md)): agreed, and its
  option 1 (accept and state it) is right. An independent model of the seat draws and the pay rule reproduces the
  steering value almost exactly (below), the same one-bit choice already exists in Gloas for committees and the PTC,
  and the alternatives cost more than the at most about 0.2% of a large holder's yearly income they remove: the
  per-cycle orbit reintroduces the duty-schedule property the owners rejected for the fixed schedule, and a larger
  orbit doubles the orbit's signatures in every block.

## Checked

### 1. The tie mechanics and every published rotation number reproduce

Read `get_core_rank`, `get_qualified_core_entrants`, `compute_funded_core_entrants`, `update_core`, `compute_orbit`
and `process_attesting_set_update` at the base SHA, and traced the seed timing: `process_epoch` fixes epoch e + 2's
set at the end of epoch e with the seed that reads e's RANDAO mix, so the last proposer of e chooses between two
seeds for the orbit, the PTC and the core tie-break of e + 2. One bit.

- Reran the record's spec runs on the mainnet preset from a checkout at the base SHA after `make build`, using the
  record's own scripts and harness, whose cross-check against full `process_epoch` transitions (40 epochs, 21 core
  entries) was also rerun and passed. Every attempted row reproduced exactly: 1 / 1 at 283 ETH gave 67 swaps with the
  budget dropped in 200 of 400 updates (record: 67, 200); 1 / 1 at 600 gave 29 and 199 (record: 29, 199); 1 / 1 at
  1,000 gave 9 and 212 (record: 9, 212); 2 / 2 at 283 gave 162 and 65 (record: 162, 65); 8 / 8 at 283 gave 367 and 0
  (record: 367, 0). The published output's worked step is real: an update ends with a budget of 521 ETH, enough for
  the tied entrant, nothing enters because the hash ranks the entrant below the incumbent, and the next update starts
  from 260 ETH.
- **Independent closed form** for one tied validator on each side (K = M = 1), derived here from the spec's rules and
  not from the record's model: with the cut balance b in ((n−1)·c, n·c] for one epoch's churn c and win probability
  p = 1/2, the spec's swap rate is p^n·(1−p)/(1−p^n) per epoch, because an entry needs n consecutive wins starting
  from a zero carry. It gives 66.7, 28.6 and 13.3 swaps over 400 epochs at the record's three settings against the
  record's simulated 66.2, 28.3 and 13.1, and population shares of 32%, 19%, 19% and 0% for today-merged, the
  Hegotá forecast, the plateau and the 2,048 cap — the record's table to the printed digit. A first derivation of
  the fix's rate here was wrong by one epoch (28% where the record's model says 37% at the Hegotá forecast); a failed
  counterexample against the record's number, resolved in the record's favour by recounting the cycle: the geometric
  wait for a winning epoch includes the entering epoch, giving 1/(n−1+1/p), which reproduces 37%, 66% and 91%.
- **Independent long-horizon simulation**, written again from the spec text rather than the record's model: at the
  2,048 cap (bar 1,892 ETH, churn 94 ETH) with one tie on each side, zero swaps in 400,000 epochs (the finding
  reports zero in 80,000); 2 / 2 rotates at 7.4% of the churn pace and 3 / 3 at 53%, against the finding's 8% and
  53%. At the Hegotá forecast over 300,000 epochs: 19%, 47% and 100% for 1 / 1, 2 / 2 and 8 / 8 — the finding's
  table exactly.
- The steering record's claim that the same bit turns a 1/2 chance of keeping a tied entrant out into 3/4 checks out
  arithmetically: with a carry of one epoch's churn banked, the entrant enters on a win with probability 1/2; a
  forced loss drops the carry, and the chance of keeping it out over the next two epochs becomes 1 − 1/4.

### 2. The carried-budget fix survives the stress test

The fix was implemented from the finding's wording (carry the unspent budget, capped at the next ranked entrant's
effective balance, when the walk ends with every qualified entrant funded and that entrant ties with the staying
member it was paired with) and run on the spec's own functions on the minimal preset, 3,000 epochs each, over 14
scenarios: tie churn with arrivals, a maximal 8,192-ETH entrant parked at the head of the queue that exits mid-run,
balances oscillating across the cut, an inactivity leak freezing and releasing entry mid-accumulation, slashings,
exits, and eight randomized runs with each feature on at 50% probability and tie sizes 1 to 8, feature sets logged
with the results. Checked after every step:

- entering balance at most that epoch's budget, in every epoch of every scenario;
- budget conservation over windows: the balance entering over any run of epochs is at most the carry at its start
  plus the churn and departures added in the window (equivalently, entered plus the current carry never exceeds the
  initial carry plus all new budget money);
- the carry stays between 0 and `MAX_EFFECTIVE_BALANCE_PQ`;
- the core never exceeds `CORE_SIZE`, and every displacement removes a lower-ranked member than every entrant that
  replaced it.

No violations. Counterexamples attempted that failed to break it: a saturated tie carry combined with a maximal
head-of-line entrant and an exit burst (the burst stayed within the bound; the largest carry observed, 8,192 ETH,
came from the frozen path's documented cap, not from the fix); stepping a queue head below the cut to make the fix
carry at a genuine block (it does not — the carry drops there as in the spec); displacing an incumbent and re-entering
it on the next seed (it must wait for the budget to rebuild, so the pace cannot exceed the churn pace). The fix also
cannot fund a lower-ranked entrant ahead of a higher-ranked one: the carry is spent on the same rank-ordered
qualified prefix as the spec.

Implementation notes for whoever takes option 2, from writing the fix independently: the carry applies only when
nothing failed to fit (the not-fit branch already carries), the pairing position must exist (free seats consume
qualified entrants before any pairing), the paired incumbent must exist, and the cap is the next ranked entrant's
effective balance. The finding's suggested test — a 1 / 1 tie at a balance above the churn, entering within a bounded
number of epochs — plus an assertion that the carry still drops at a genuine block would pin all four guards.

### 3. The steering value rederives from the spec's pay rule

The value of an orbit seat and the best-of-two-draws gain were recomputed from scratch: the flag-reward scaling in
`get_flag_index_deltas` (orbit rewards times candidates over `ORBIT_SIZE`, 145.6 at the Hegotá forecast), base
rewards from the active stake, and a normal approximation to the two independent hypergeometric seat counts, with
the proposer withholding only when the seat gain pays for the block. For 3M ETH placed in 281-ETH validators just
below the bar, the most favourable placement in the record's table: withhold 34.7% of last slots and net 0.0307 ETH
per last slot at zero payload value, against the record's 35.2% and 0.031 ETH; with a 0.05 ETH payload, 22.0% and
0.0166 against 21.1% and 0.017; a year at one's own share of last slots, 177 ETH, identical to the record. All six
rows of the record's table reproduce to the printed precision. The gain grows as the square root of stake times
balance per validator, so validators just below the bar are the best placement, as the record says; and the same
bound read as a share of income (about 0.2% a year for a fifth of all stake so placed) matches the orbit-draw
finding's headline. Reran the orbit-draw finding's own spec run: 90.3% of mix pairs give different seat counts,
spread 3.400 seats against a hypergeometric 3.438, best-of-two gain 1.363 against 1.371 — the finding's numbers.

## Issues

None found in the reviewed records.

## Not checked

- The steering record's `randao.py` runs at 46,144 validators (orbit and PTC seats under many alternative mixes):
  the seat and pay models were rederived instead, and the smaller spec run of the orbit-draw finding was rerun.
- The entry-timing runs of the steering record's part 1: the head-of-line mechanism they measure is exercised by the
  stress test's head-of-line scenario, but the record's own numbers were not rerun.
- The orbit-draw finding's yield table at today's credentials (its 0.21% row, C/K = 323.6) and its MEV-derived
  payload distribution; the V = 0 and 0.05 ETH shapes were checked instead.
- The record's PTC-seat figures, covered by the PTC analysis it cites.
