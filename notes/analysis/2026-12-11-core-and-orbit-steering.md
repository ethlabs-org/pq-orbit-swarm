---
kind: analysis
title: Stakers and proposers move the core only within its entry budget, and withholding a last block to steer the orbit draw nets at most about 0.03 ETH per slot even with 3M ETH placed for it; but tied validators at a thinly tied cut rotate at a fifth of the churn pace, or not at all at the 2,048 cap
status: final
authors: casparschwa:orbit-4
task: #24
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/findings/2026-12-11-orbit-draw-randao-choice.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-nakamoto-coefficient.md, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/findings/2026-12-11-thin-core-ties-drop-entry-budget.md
updated: 2026-12-11
---

## Question

How far can a staker's legitimate choices (timing deposits, top-ups, consolidations and exits) or a proposer's choice
of RANDAO reveal shape which validators sit in the core or the orbit, and at what cost? In four parts: (1) timing
against the core's entry budget, (2) churn and ties at the core's effective-balance cut, (3) the proposer's choice of
the mix that seeds the orbit draw and the core tie-break, (4) what each costs at mainnet sizes.

## Method

**Ran.** The pyspec built at the base SHA (`make build`, uv 0.13). Every claim below marked as a spec run (entries,
displacement, carry, ties, orbit seats, PTC seats) comes from the spec's own functions on constructed states, with the
scripts and their outputs in
[2026-12-11-core-and-orbit-steering/](2026-12-11-core-and-orbit-steering/):

- `harness.py` builds a mainnet-preset `BeaconState` by hand (validators active, `0x02` credentials, effective
  balances set by the scenario, finality one epoch behind so no leak) and advances it one epoch at a time: it writes
  the epoch's RANDAO mix where `get_seed` reads it for the epoch after next and calls `process_attesting_set_update`,
  which runs `update_core` (`get_core_entry_budget`, `get_core_entrants`, `get_qualified_core_entrants`,
  `compute_funded_core_entrants`, `get_displaced_core_validators`) and `compute_attesting_set` / `compute_orbit`.
  Effective balances do not drift with rewards; scenarios change them directly, as a top-up, withdrawal or
  consolidation would after `process_effective_balance_updates`.
- `xcheck.py` checks the harness against full `process_epoch` transitions (minimal preset, core of 48, orbit of 8, 96
  validators with moving balances): over 40 epochs and 21 core entries, the attesting sets and `core_entry_balance`
  were identical.
- `entry_timing.py` (part 1), `ties.py` (part 2) and `randao.py` (part 3) are the stress tests, on states of
  8,500–46,000 validators with a full core of 6,144 (4,030 at 8,192 ETH, the rest spread over up to 500 ETH above the bar).
  Core entry churn in these states is 260.5–272 ETH an epoch, close to the Hegotá forecast's 252. Every update in
  `entry_timing.py` and `ties.py` asserts that the balance entering is at most the budget.

**Model, checked against the runs.** `ties_model.py` reproduces the tie rule on an abstract tied group for
populations the runs cannot reach; `randao_model.py` gives the orbit draw (hypergeometric) and PTC seats (a simulation
of the `compute_ptc` walk over slot committees) at mainnet size, with the Hegotá core modelled as 3,900 validators at
8,192 ETH and 2,244 between 283 and 800 ETH. Each script's `check` mode compares the model with the spec runs.

**Reasoned, not run.** Mainnet populations, bars and churn come from
[core-entry-and-churn](2026-12-10-core-entry-and-churn.md) (today merged / Hegotá forecast / plateau: bar 106 / 283 /
794 ETH, core entry churn 165 / 252 / 299 ETH an epoch; today's credentials at the 2,048 cap: bar about 1,892, churn
94). Reward rates come from [rewards-and-issuance](2026-12-10-rewards-and-issuance.md) (42.58M ETH active; attestation
flags 2.23% a year, proposals 0.32%). The execution value of a block is not modelled. Rerun: from a consensus-specs
checkout at the base SHA after `make build`, `.venv/bin/python <script>` in the folder; the model scripts need only
Python 3. The outputs of every run are in `out/`, with `out/README.txt` mapping each file to its command. Run time on 4 cores was about two hours for everything, most of it `randao.py`.

## Result

**The core moves only within its entry budget, and nothing a staker or proposer can do changes that.** Choices of
timing reorder who enters and when, and delay others by at most `ceil(8,192 / churn)` epochs per maximal entrant
(about 3.5 hours at the Hegotá forecast); keeping others out for longer means bringing in one's own stake at the full
entry churn, which then sits in the core. A proposer's choice of the last mix of an epoch moves the orbit and the PTC
of the epoch after next. Withholding only when the extra orbit pay beats the block's consensus reward nets at most
0.03 ETH per last slot held, even for a staker that places 3M ETH in validators just below the bar for it, and
0.0015 ETH with 32-ETH validators; over a year that is about 0.2% of a large holder's income at most, as the
existing finding [orbit-draw-randao-choice](../findings/2026-12-11-orbit-draw-randao-choice.md) found from another
model.
**One counterexample needs action:** the spec's note says tied validators rotate through the core, and they do when
many share the cut's balance, but when only one or two validators on each side share it and that balance exceeds
one epoch's churn, the budget is dropped every time the best tied entrant loses its tie-break. Rotation then runs at
19–47% of the churn pace at the Hegotá forecast (spec runs and model), and stops altogether with one tied validator on
each side at today's 2,048 cap (zero swaps in 80,000 model epochs). Finding:
[thin-core-ties-drop-entry-budget](../findings/2026-12-11-thin-core-ties-drop-entry-budget.md).

### 1. Timing against the entry budget

All from `entry_timing.py` on the spec, 70 updates each. The bar (last-ranked member) holds 300 ETH; 40 validators
raised to 400 ETH wait outside; churn is 261 ETH an epoch.

| Stress test | Inputs | What happened (spec run) | Cost to whoever does it |
| --- | --- | --- | --- |
| Base | Queue only | One queued entrant every 1–2 updates, 40 by update 61; each displaced the last-ranked member (the 40 smallest, 300–307 ETH) | None |
| One large entrant | At update 10 a staker's outside validator is raised to 8,192 ETH (a consolidation into it, or a deposit) | It ranks first, so the budget banks while it waits: no queued entrant entered in updates 10–41 (longest gap 33 against 2 in the base); it entered at update 40 on a budget of 8,301 ETH and the queue resumed, 25 of 40 in by update 69 | 8,192 ETH that enters the core |
| Large entrant that exits before entering | As above, and at update 30 it initiates its exit, so it is no longer an entrant | The 5,691-ETH budget banked while it waited let 14 queued entrants in at once; all 40 were in by update 61, as in the base | An 8,192-ETH validator exited through the exit queue |
| Seat handoff | A staker's 8,192-ETH core member reaches its exit epoch at update 10; its outside validator was raised to 8,192 ETH at update 8 | The outside validator entered in the update the member left, on the departed balance (budget 9,063 ETH); two queued entrants entered in the same update; the queue lost one update while the raised validator waited (updates 8–9) and caught up, all 40 in by update 61 as in the base | None beyond the exit |
| Displacement at the bar | At update 10, 30 staker validators outside are raised to 301 ETH; no queue | Each entry displaced exactly one last-ranked member: first the five 300-ETH members, then, once the bar reached 301, tied 301-ETH members, the staker's own included, at random by the tie-break. Over 60 updates: 47 staker entries and 39 staker departures, 13 departures and 5 re-entries of other members; net, 8 other members out and 8 staker validators in, with most of the budget spent rotating the tie, 301 ETH a swap | 301 ETH per seat, which stays staked |

What this bounds at mainnet (reasoned from the runs' rule and the populations above):

- **A delay, not a loss.** An entrant ranking first holds every other entrant back until the budget reaches its
  balance: at most 50 / 33 / 28 epochs (5.3 / 3.5 / 3.0 hours) for 8,192 ETH today merged / at the Hegotá forecast /
  at the plateau, and 22 epochs for a 2,048-ETH entrant with today's credentials. If it leaves instead, the bank goes
  to the next entrants at once, so the total entering is unchanged and stays within the bound of
  [core-entry-and-churn](2026-12-10-core-entry-and-churn.md) (carry below 8,192 ETH, plus churn, plus departures).
- **Keeping others out for longer costs entering stake at the churn rate.** To hold back entrants below some balance
  for a day, a staker must bring 165 / 252 / 299 ETH an epoch (37k / 57k / 67k ETH a day) of validators ranking above
  them, which enter the core in their place. That is the design: the core is ranked by balance. Bringing them in uses
  consolidation churn (twice the core entry churn) or the activation churn, so it is also limited there.
- **Pushing other validators out costs their balance plus one increment, each.** An entrant displaces exactly one
  last-ranked member, whatever its own balance, and is charged its own balance. The cheapest push therefore uses
  entrants just above the bar, and the bar rises as it goes: at the Hegotá forecast the bar moves from 283 to about
  610 ETH after 1,000 entrants (core-entry record), so pushing out the 1,000 smallest members takes about 450k ETH and
  about 1,800 epochs (8 days) of the whole entry budget. Once the bar reaches the staker's own balance, further budget
  only rotates ties, the staker's validators included (the run above). Those pushed out lose no expected income (an
  orbit candidate is paid as a core member in expectation, [rewards-and-issuance](2026-12-10-rewards-and-issuance.md));
  they lose their vote in finality and fork choice and get lumpier pay. The staker's share of core stake grows by the
  stake it brought, not more.
- **Consolidations inside the core** free the source's seat at its exit epoch and refill it from the source's balance,
  while the target grows later. That route is open in
  [accountable-safety-under-rotation](2026-12-10-accountable-safety-under-rotation.md) ("Departed balance funds
  displacements"); nothing here changes it.

### 2. Churn and ties at the cut

**No oscillation beyond the budget.** Every change of core membership is an entry paid from the budget; a member
leaves only by departing (exit or slashing, which adds its balance to the budget) or by displacement by an entrant
that ranks above it. A validator moving its effective balance up and down across the cut (top-ups and partial
withdrawals of a `0x02` validator; each crossing of an effective-balance step needs just over 0.5 ETH of balance movement under the hysteresis) pays its balance from the budget
at each re-entry. In every run, over more than 3,000 updates, the balance entering never exceeded the budget. Natural
drift is slow: at 2.55% a year a 283-ETH validator gains one increment in about 50 days.

**Ties rotate when the tie is wide, and slowly or not at all when it is thin.** `get_core_rank` re-draws the
tie-break every epoch. `get_qualified_core_entrants` pairs the best entrant with the worst incumbent, and
`compute_funded_core_entrants` keeps the unspent budget only when a qualified entrant does not fit. When the best tied
entrant ranks below the worst tied incumbent, no entrant qualifies and the walk ends with the carry at zero, though a
tied entrant is still waiting. With a cut balance b above one epoch's churn c, a tied entrant enters only after
n = ceil(b / c) consecutive epochs in which it wins its pairing, so the pace falls roughly as p^n, where
p = 1 − 1/C(K+M, M) for K tied incumbents and M tied entrants. Spec runs (`ties.py`, 400 updates each, mainnet preset):

| Tied incumbents / entrants | Balance b | Churn | Swaps (spec) | Model, mean ± sd | Pace at churn | Updates with the budget dropped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 / 1 | 283 | 260.5 | 67 | 66.2 ± 6.3 | 368 | 200 |
| 1 / 1 | 600 | 265.5 | 29 | 28.3 ± 4.4 | 177 | 199 |
| 1 / 1 | 1,000 | 272.0 | 9 | 13.1 ± 3.2 | 109 | 212 |
| 2 / 2 | 283 | 260.5 | 162 | 166.4 ± 6.8 | 368 | 65 |
| 8 / 8 | 283 | 260.5 | 367 | 366.8 ± 0.9 | 368 | 0 |
| 64 / 64 | 283 | 260.5 | 368 | 368.0 ± 0.0 | 368 | 0 |

At mainnet (model, `ties_model.py table`, swaps an epoch as a share of the churn pace c / b):

| Population (bar, churn) | 1 / 1 | 2 / 2 | 3 / 3 | 4 / 4 | 8 / 8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hegotá forecast (283, 252) | 19% | 47% | 70% | 87% | 100% |
| Plateau (794, 299) | 19% | 61% | 84% | 94% | 100% |
| Today at the 2,048 cap (1,892, 94) | 0% (0 swaps in 80,000 model epochs) | 8% | 53% | 84% | 100% |
| Today merged (106, 165) | 32% | 55% | 72% | 84% | 99% |

Today merged has b below c: the carry is still dropped when the tied entrant loses, but one epoch's churn funds it,
so nothing is lost; its low shares for thin ties are the ceiling of one or two tied
entrants winning half their pairings, not a lost budget. How thin the cut will be is not known: the core-entry
record's "bar after 1,000 entrants" (283 to 610 ETH at the Hegotá forecast, 794 to 3,201 at the plateau) suggests
about three validators per 1-ETH step near the bar at the Hegotá forecast and fewer than one at the plateau, which is
the thin case. A wide tie appears where owners consolidate to round numbers such as 2,048 or 8,192 ETH.

**How tied validators behave over many epochs.** Each swap replaces the worst-ranked tied incumbent of that epoch,
which is a random one, so a tied validator's spells in and out of the core are geometric with mean about K / (swaps
an epoch). Measured: mean spells of 8.5 epochs in and out with 8 / 8 (8.7 predicted), and 54 with 64 / 64 (70
predicted; the 400-epoch window cuts long spells). With 64 / 64 the share of the 400 epochs each tied validator spent
in the core ranged from 4% to 98%: rotation is fair only over many spells. With a whole core tied at 8,192 ETH and the Hegotá churn
(252 / 8,192, about 1/32.5 of a seat an epoch) a spell lasts about 6,144 × 32.5 ≈ 200,000 epochs, about 2.4 years.

**A proposed fix, run as a variant.** Keep the unspent budget, up to the next entrant's balance, when the walk ends at
an entrant that ties on effective balance with the incumbent it was paired with. On the spec with `update_core`
replaced (`ties.py ... carry_ties`; not the spec): 135 swaps for 1 / 1 at 283 (spec 67), 77 at 1,000 (spec 9), 326 for
2 / 2 (spec 162); the model agrees (133, 80, 326) and puts every thin case at the Hegotá forecast, the plateau and the
2,048 cap at 37–100% of the pace (91% for 1 / 1 at the 2,048 cap). The carry is at most one entrant's balance, so at
most 8,192 ETH, where the core-entry record's bound has it below 8,192 ETH: the bound and the weak subjectivity
accounting change by less than one increment. Details, and the choice for the
owners, are in the finding.

### 3. A proposer's choice of the mix

**The choice is one bit a slot.** `process_randao` checks the reveal against the proposer's committed VRF tree, so the
only choice is to publish the block or withhold it. A proposer holding the last k slots of epoch e can pick among up
to 2^k mixes of epoch e, and that one mix seeds everything of epoch e + 2: proposers (`DOMAIN_BEACON_PROPOSER`), the
core tie-break and the orbit (`DOMAIN_ORBIT`), committees and the PTC (`DOMAIN_PTC_ATTESTER`). The proposer, committee
and PTC parts are inherited from Gloas; the core tie-break and orbit are new. Spec runs (`randao.py`): a state of
46,144 validators (40,000 orbit candidates at 32 ETH), a staker with 25% of the 8,192-ETH validators (24.2% of core
stake) and 25% of the orbit candidates, and 192 alternative mixes of one epoch over two states (128 and 64).

| What the mix moves | Spec run | At mainnet (model) |
| --- | --- | --- |
| The core | Identical for every mix (asserted): with no outsider at the cut's balance the mix changes nothing | With a tie at the cut, only which tied validators swap in that update, at most the entries the budget funds (about one at the Hegotá forecast). With a thin tie the proposer can also pick a mix in which the waiting tied entrant loses, which drops the carry banked over the last n epochs: one bit turns a 1/2 chance of keeping that tied validator out into 3/4 |
| Orbit seats | Staker's seats on the two states: mean 511.9 and 510.1, variance 302 and 421, against the hypergeometric 512.0 and 364; best of 2 mixes +10.6 and +11.9 seats (model +10.8), best of 4 +18.0 and +22.2 (model +19.7) | See the table below: a few to a few dozen seats; withholding for them nets at most about 0.03 ETH per last slot held |
| PTC seats | Seats per slot over 4,096 and 2,048 slots: mean 7.75 and 7.71, variance 5.85 and 5.63; 10 or more seats in 22.5% and 22.0% of slots (walk model 22.6%), 13 or more in 3.1% and 2.3% (model 2.9%); an epoch with a slot of 13 or more in 61% and 53% of mixes, 86% and 69% as the best of 2 | With 25% of core stake in 8,192-ETH validators: an epoch with a 17-of-32 PTC majority in some slot 2.1% of the time with one mix (baseline), 4.1% as the best of 2 mixes; slots where the staker holds 10 or more seats and proposes the next block 2.11 an epoch (baseline), 2.87 as the best of 2 |
| Proposals | Not computed: `get_beacon_proposer_indices` draws from all candidates by balance with its own seed, whatever the core and orbit | As in Gloas |

**Orbit seats bought by withholding** (`randao_model.py mainnet`, Hegotá forecast: 298,223 candidates outside the
core, so a seat pays one epoch of attestation rewards times 145.6). The proposer of an epoch's last slot knows its own
reveal, so it can compute the orbit of e + 2 with and without its block and withhold only when the extra seats pay
more than the block: 0.052 ETH of consensus reward plus the payload's value V. The table gives the net expected value
of that rule per last slot held, and a year of it if the staker held last slots only in proportion to this orbit
stake. Other stake it holds adds last slots but not seats: a holder of 20% of all stake with the 3M-ETH row gets about
16,400 last slots a year, about 500 ETH, or 0.23% of its income, in line with
[orbit-draw-randao-choice](../findings/2026-12-11-orbit-draw-randao-choice.md) (0.13–0.21% for a fifth of stake):

| Staker's orbit candidates | Seats, mean | Best of 2, extra seats | V = 0: withholds, net per last slot | V = 0.05 ETH: withholds, net | A year at V = 0, own share of last slots |
| --- | ---: | ---: | --- | --- | --- |
| 10% of candidates, 32 ETH (954k ETH) | 204.8 | +7.6 | 1.7%, 0.00014 ETH | 0%, 0 | 0.3 ETH, 0.00003% |
| 25% of candidates, 32 ETH (2.39M ETH) | 512.0 | +11.0 | 7.1%, 0.0011 ETH | 0.2%, 0.00002 ETH | 4.9 ETH, 0.0002% |
| A third of candidates, 32 ETH (3.18M ETH) | 682.7 | +12.0 | 8.9%, 0.0015 ETH | 0.4%, 0.00004 ETH | 9.3 ETH, 0.0003% |
| 100k ETH in 281-ETH validators (below the bar) | 2.4 | +0.9 | 2.1%, 0.0002 ETH | 0%, 0 | 0.0 ETH |
| 1M ETH in 281-ETH validators | 24.4 | +2.8 | 25.7%, 0.011 ETH | 8.5%, 0.0033 ETH | 22 ETH, 0.002% |
| 3M ETH in 281-ETH validators | 73.3 | +4.7 | 35.2%, 0.031 ETH | 21.1%, 0.017 ETH | 177 ETH, 0.006% |

The gain grows as the square root of the staker's orbit stake times the balance per validator, so it pays most to
hold stake in validators just below the bar (281 ETH: the last-ranked member holds 282, and a 282-ETH validator would
tie with it and rotate into the core). Even then 3M ETH so placed earns 0.031 ETH per last slot held, taken from
other orbit candidates' draws, and a payload worth 0.05 ETH halves that. The finding above already sets out the
owners' options (state it, draw the orbit as one permutation per cycle, or a larger orbit); this record adds no new
one. The orbit carries no weight in finality or fork
choice ([core-only-finality](2026-12-10-core-only-finality.md)), so a seat buys pay and PTC weight, not votes. With
more tail slots (k ≥ 2) the options grow to 2^k, but holding k consecutive last slots happens with probability about
(stake share)^k.

**PTC seats.** Withholding the last block doubles the number of draws of epoch e + 2's PTCs the staker sees. Most of
what that buys comes from committees and the PTC seed, which Gloas has too; the orbit adds at most its own stake to the
committees, under 0.2% of the attesting set's stake at the Hegotá forecast with 32-ETH orbit validators. The single-mix
figures in the table are the baseline at a PTC of 32, which [ptc-at-32](2026-12-11-ptc-at-32.md) covers in full, and
the best-of-2 figures the uplift. A staker that holds the last slot of a fraction f of epochs, and grinds whenever it
does, adds about f × (best of 2 − mean) events: for f = 0.25, about 0.19 extra drop-eligible slots an epoch on top of
2.11, or 9%. The spec runs agree with ptc-at-32 that a slot's seats follow Bin(32, v) with v the staker's share of
attesting stake: seat variance 5.85 and 5.63 against 5.87 and 5.85 for Bin(32, v) at
the runs' means, and 10 or more seats in 22.5% and 22.0% of slots against 23.0% and 22.5%.

**Another validator's membership.** Only through ties at the cut (above), or by including a slashing, which removes
the validator from the candidates of the next set and adds its balance to the budget, as it would in any block.

### 4. Costs

| Action | Effect on others | Cost |
| --- | --- | --- |
| Bring a large entrant that ranks first | Delays other entrants up to ceil(balance / churn) epochs: 33 at the Hegotá forecast for 8,192 ETH | The stake, which enters the core; no protocol penalty |
| Bank the budget and exit before entering | Same delay, then a burst of up to 8,192 ETH plus churn; no lost entry | Exit of an 8,192-ETH validator through the exit queue |
| Keep entrants below a balance out indefinitely | Starves them while it lasts | Own stake ranking above them entering at the full entry churn: 37k / 57k / 67k ETH a day |
| Push other members out of the core | One seat per entrant, smallest first | Each entrant's balance in budget and stake: about 450k ETH and 8 days for the 1,000 smallest at the Hegotá forecast |
| Hand a seat from an exiting member to an outside one | None | The exit |
| Withhold the last block to steer the orbit | Fewer orbit seats for others in that epoch | The block (0.052 ETH plus its payload), paid only when the seats are worth more: net at most about 0.03 ETH per last slot held with 3M ETH placed at 281 ETH; up to about 0.2% of a large holder's income a year (existing finding) |
| Withhold the last block to steer ties at the cut | Which tied validator swaps; with a thin tie, a dropped carry | The block |
| Withhold the last block for PTC seats | As in Gloas, at a PTC of 32 | The block |

## What it means for the spec

- **Fix or restate the tie note.** At the base SHA the note on `get_core_rank` ("tied validators rotate through the
  core") and the `BeaconState` note ("the entry budget kept for waiting core entrants") hold only for wide ties. The
  owners choose between keeping the code and narrowing the notes, or carrying the budget at a tie (a few lines in
  `update_core`, with a test). Numbers and the proposal are in the finding.
- No other change is suggested. The orbit-draw choice is already filed as
  [orbit-draw-randao-choice](../findings/2026-12-11-orbit-draw-randao-choice.md), and these runs agree with it. The
  other counterexamples are bounded by the entry budget, which the weak subjectivity accounting already counts.
- Short list, no action needed: an entrant above the budget delays all entrants behind it (the core-entry record's
  head-of-line note), up to 33 epochs per 8,192 ETH at the Hegotá forecast, now measured; an exit and a large
  entrant timed together hand over a seat at once, with no effect on others; a staker's own validators at the bar
  rotate among themselves and use the budget, which is the tie rule working.

## Open questions

- How many validators will share the cut's balance after the fork. It decides whether the tie finding bites; it
  needs the post-fork balance distribution near the bar, which the snapshot does not give.
- The execution value of the blocks a proposer would withhold is not measured; the table shows V = 0 and V = 0.05 ETH.
  A larger V makes withholding for orbit seats rarer still.
- The PTC uplift is computed for spread stake and one staker; correlated proposers over several tail slots
  (k ≥ 2) were modelled only as independent draws.
