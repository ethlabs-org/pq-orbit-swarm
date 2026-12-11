---
kind: analysis
title: A third of the core slashed loses all its stake wherever each validator sits, 4.1M to 13.1M ETH against Heze's 14.2M, but only while the exit queue ahead is under about 5 days; slashings outside the core cost 1.1 to 3.5 times mainnet's, and the slashed balance refills the core in one update
status: final
authors: casparschwa:orbit-9
task: #48
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: notes/analysis/2026-12-10-accountable-safety-under-rotation.md, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-11-leak-core-and-orbit.md, notes/findings/2026-12-11-orbit-leak-shelter-unstated.md, notes/findings/2026-12-11-slashed-exit-queue-escapes-correlation.md, notes/findings/2026-12-11-slashing-total-outside-core.md, notes/findings/2026-12-11-slashed-departures-fund-displacements.md, ethlabs-org/consensus-specs@d309f40edc3ea4cb3b790a67d7c30145ab153698, ethlabs-org/consensus-specs@61686ae9be263700dffaeda97b57967bdd9f0df4
updated: 2026-12-11
---

## Question

Do slashings behave sensibly when only the core decides finality? Five parts: (1) the slashing penalty for a
validator in the core, in the orbit and outside the attesting set, for a correlated slashing of a third of the core,
against today's mainnet; (2) whether it is large enough to back accountable safety, now that a third of the core is
less stake than a third of all stake; (3) whether a mass slashing in the core lets validators into the core faster
than the entry budget otherwise allows, or lets chosen validators refill the slashed seats; (4) payload timeliness
committee (PTC) seats held by slashed members until the set updates; (5) anything that makes being slashed cheaper in
the orbit than in the core, or the other way round. Today's spec is the subject; keeping slashed members seated until
their exit (trial [d309f40ed](https://github.com/ethlabs-org/consensus-specs/commit/d309f40edc3ea4cb3b790a67d7c30145ab153698),
not ruled on) is analysed as one option.

## Method

**Read** at `7122a2a9d`: in
[pq/beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md)
`get_active_validator_indices`, `get_eligible_validator_indices`, `get_attesting_candidates`,
`get_core_entry_budget`, `get_qualified_core_entrants`, `compute_funded_core_entrants`, `update_core`,
`process_attesting_set_update`, `get_flag_index_deltas`, `compute_ptc`, `process_justification_and_finalization`,
`initiate_validator_exit` and `process_epoch`; the inherited `process_slashings` and `slash_validator` (Electra,
Gloas), `get_total_active_balance` (phase0), `get_exit_churn_limit`, `compute_exit_epoch_and_update_churn`, `get_ptc`
and `process_ptc_window` (Gloas), and the payload-attestation checks in Gloas and PQ fork choice and gossip. PQ does
not modify `process_slashings`; its total, `get_total_active_balance`, is the current epoch's attesting set because
PQ redefines `get_active_validator_indices`.

**Ran** (scripts in [2026-12-11-slashing-core-and-orbit/](2026-12-11-slashing-core-and-orbit/)):

- `spec_runs.py` builds a state with the pyspec at `7122a2a9d` (`make build`, uv 0.13.14) and slashes with the spec's
  own `slash_validator` at the first slot of epoch S, then runs the spec's epoch processing (no blocks; every
  unslashed member of each set gets all flags, so the chain finalizes). Core 48 and orbit 8 (config overrides, as the
  PQ tests do), 256 validators: 0–47 at 1,024 ETH (the core), 48–63 at 512 ETH (just below the cut), 64–255 at 32 ETH.
  Six minimal-preset scenarios: `third` (16 core members, a third of core stake, plus one member of S's orbit and one
  validator in neither S's nor S+1's set), `third_queue` (as `third`, with four 512-ETH validators raised to 2,048 ETH
  one epoch earlier, so they outrank the core and wait for budget), `queue_only` (the raise without slashing),
  `third_exitq` (as `third` behind an exit queue already 45 epochs long, written into `earliest_exit_epoch`),
  `outside` (40 validators of 32 ETH in neither set), `over_third` (17 core members) and `displace` (12 core members
  raised to 2,048 ETH and the 512-ETH validators to 1,100 ETH one epoch before the 12 are slashed). Every slashed
  validator's balance and effective balance were checked against `model.py` at every epoch boundary for 65 epochs
  after the slashing (115 in `third_exitq`), past every slashed validator's processing epoch: 9,025 validator-epochs,
  no mismatch; exit and withdrawable epochs and initial penalties also matched. About a minute.
  One mainnet-preset run of `third` (four epochs; 72 validator-epochs, no mismatch) checks refill, PTC seats, orbit
  scaling and exit epochs at mainnet constants; its correlation penalty is checked by calling `process_slashings` on
  a copy with the slashed validators' withdrawable epoch moved to the current epoch + 4,096, as the inherited
  `process_slashings` tests do. Results in `spec_run_minimal.json` and `spec_run_mainnet.json`.
- On minimal, two config values are overridden so that the slashings window relates to the exit queue as on mainnet.
  With minimal's own values (`MIN_VALIDATOR_WITHDRAWABILITY_DELAY` 256, `EPOCHS_PER_SLASHINGS_VECTOR` 64),
  `process_slashings` always runs after the vector has dropped the slashing, so no full-path minimal run can show a
  correlation penalty. The runs use a delay of 2 (mainnet's 256/8,192 ratio) and `CHURN_LIMIT_QUOTIENT_GLOAS` 256, so
  a third of the attesting set exits in about 85 epochs against a window of 93 (mainnet: about 10,900 against
  12,031).
- `model.py` restates each rule in integer Gwei; `mainnet.py` applies it at 42.58M ETH of active stake S and four
  populations from earlier records (core stake C, attesting-set stake T, the core's cut, candidates outside the core):
  today's credentials (12.25M, 12.34M, 1,892 ETH, 714,399), today merged (21.63M, 21.70M, 106 ETH, 662,821), the
  Hegotá forecast (33.08M, 33.14M, 283 ETH, 298,223) and the plateau (39.21M, 39.30M, 794 ETH, 91,540). "A third of
  the core" is C/3 ETH in 2,048 seats, refilled by the next 2,048 candidates at no more than the cut. Mainnet
  comparisons use today's rules (Electra exit churn, capped at 256 ETH an epoch) and Heze's (Gloas, S / 32,768), both
  with all active stake as the total. Output in `mainnet_output.txt`, under a second.

To rerun: in a consensus-specs clone at `7122a2a9d` after `make build`,
`.venv/bin/python <folder>/spec_runs.py` and `.venv/bin/python <folder>/spec_runs.py --preset mainnet`; anywhere,
`python3 <folder>/mainnet.py`.

**Reasoned**, not run: today's mainnet and Heze figures (the same model with their churn and total; their pyspecs
were not run), the PTC binomials (the PTC record's walk, Bin(32, v)), who can steer a refill, the liveness claim
beyond the slashing sizes run, and the keep-seated option beyond the numbers it shares with the runs.

## Result

### 1. Every slashed validator loses all its stake, in the core, the orbit or outside

A third of the core slashed in one epoch makes the correlation penalty take a slashed validator's whole effective
balance, whatever its position: the rate is per ETH, and position enters only through flag penalties. On the minimal
run, core members lost 99.90% of their effective balance to the correlation penalty (1,023 of 1,024 ETH, the effective
balance left after 32 epochs of flag penalties) and 99.94% in all; the orbit and outside victims lost 99.93% to it and
everything by withdrawability. The mainnet-preset check gave 99.90%, 99.96% and 99.97%.

The penalty is full, not C/(C+R) as [core-only finality](2026-12-10-core-only-finality.md) and
[accountable safety under rotation](2026-12-10-accountable-safety-under-rotation.md) state, because `process_slashings`
reads T 4,096 epochs after the slashing, when the slashed have left the set and their seats hold smaller validators.
On the run, T at processing was 40,964 + orbit ETH against 16,448 ETH slashed (3 × 16,448 > T). At mainnet sizes T
falls to 12.13M, 14.71M, 22.69M and 27.86M in the four populations, each below C. Only a T that grows by more than
C/3 minus the refill before processing would cut it; growing it at full core-entry and activation churn for 4,096
epochs leaves it at 99.89%, except with today's credentials (90.2%), whose refill at the 1,892-ETH cut is large.

Over a slashed validator's life (8,192 epochs to withdrawable), mainnet sizes:

| Position | Initial | Flag penalties | Orbit scaling | Correlation | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Core (8,192 ETH) | 0.0244% | 0.0833% | – | 99.890% | 99.998% |
| Orbit (32 ETH, drawn in the slashing epoch) | 0.0244% | 0.0833% | +0.001% (plateau) to +0.007% (today's credentials) | 99.885–99.891% | 100% |
| Outside the attesting set (32 ETH) | 0.0244% | 0.0833% | – | 99.892% | 100% |

The same C/3 ETH slashed costs less elsewhere, because their total is all active stake:

| Population | PQ, burned | Heze: correlation, burned | Today's mainnet: correlation, share still in the window, burned |
| --- | ---: | ---: | ---: |
| Today's credentials (C/3 = 4.08M) | 100%, 4.08M | 31.8%, 1.30M | 29.5%, 75%, 0.91M |
| Today merged (7.21M) | 100%, 7.21M | 58.0%, 4.18M | 52.0%, 43%, 1.60M |
| Hegotá forecast (11.03M) | 100%, 11.03M | 88.7%, 9.78M | 79.6%, 28%, 2.45M |
| Plateau (13.07M) | 100%, 13.07M | 99.9%, 13.06M | 94.3%, 24%, 2.90M |
| A third of all stake (14.19M) | – | 100%, 14.19M | 100%, 22%, 3.08M |

"Still in the window" is part 2's mechanism: today's mainnet exits a slashed validator at 256 ETH an epoch, so most of
a large slashing exits too late for its correlation penalty. Heze and PQ exit at T / 32,768 an epoch.

### 2. The deterrent is a third of the core in full, but only while the exit queue ahead is under about 5 days

**The fraction is enough; the amount is a third of the core.** A safety fault slashes at least C/3 and burns it all:
4.08M, 7.21M, 11.03M and 13.07M ETH, against Heze's 14.19M. That is the accepted cost of core-only finality, not a
weakness of the penalty. Weighing slashings against all active stake instead would cut the fraction to C over all active
stake at processing, by when 4,091 epochs of the slashed third's exits have left it: 29.8%, 54.2%, 86.0% and 100%.
The attesting-set total is what keeps it full in every population.

**A slashed validator whose exit lands more than 12,031 epochs after its slashing pays no correlation penalty.**
`slash_validator` queues the exit at exit churn, and `process_slashings` runs at the withdrawable epoch less 4,096.
The withdrawable epoch follows the exit once the exit lands beyond the slashing + 7,936, and once it lands beyond the
slashing + 12,031 the vector no longer holds the slashing when `process_slashings` runs, so the penalty sees nothing. This is inherited unchanged from Electra; on PQ the slashed already left the
core two epochs after the slashing, so queueing their exit protects nothing in finality. The run showed it: behind a
45-epoch queue, the first 8 core victims kept 99.90% correlation, and the other 8, the orbit victim and the outside
victim exited 98 to 136 epochs after the slashing and lost 0.058–0.096% in all.

At mainnet sizes a third of the core exits over about 10,900 epochs at T / 32,768, inside the window with a margin of
1,120 to 1,168 epochs (5.0 to 5.2 days; 0.44M to 1.35M ETH of exits queued ahead). Beyond that the tail escapes:

| Exit queue ahead of the slashing | 0 days | 10 days | 20 days | 30 days | 53 days |
| --- | ---: | ---: | ---: | ---: | ---: |
| Share of the slashed third still charged (all populations) | 100% | 90% | 69% | 48–49% | 1% |
| ETH burned, Hegotá forecast | 11.03M (11.02M at 5 days) | 9.88M | 7.61M | 5.33M | 0.10M |

Behind 2.5M ETH of queued exits, 2.06M (today's credentials, a 29.5-day queue), 1.75M (today merged), 1.37M (Hegotá)
and 1.16M ETH (plateau) of the slashed third escape. Queues are measured in days of churn on T, which on PQ is smaller
than S, so the same ETH queued lasts 1.08 to 3.45 times longer than on Heze. Who escapes follows the order the
slashings are included, which the including proposer chooses. Filed as
[a finding](../findings/2026-12-11-slashed-exit-queue-escapes-correlation.md).

**Liveness.** Exactly a third slashed (16 of 48) kept justification going: the rest is exactly two thirds. With 17,
epochs S and S+1 (whose sets were fixed before the slashing and still count the slashed in their total) were never
justified, S+2 was, and the finalized checkpoint went from S−2 straight to S+2, at the same epoch as in the run with
16; the `displace` run, 40% of core stake slashed, lost the same two epochs. Reasoned from these: for slashings
included in one epoch with the rest of the core attesting, the interruption lasts two epochs whatever their size.

### 3. The slashed balance refills the core in one update, and what the freed seats leave pays for displacements

`update_core` drops slashed members from the set fixed at the end of the slashing epoch (S+2) and adds their effective
balance to the entry budget. On the run, all 16 seats were refilled at S+2 by validators 48–63, the next 16 by rank;
the budget of about 17,150 ETH paid 8,192 ETH for them, and the rest, about 8,960 ETH, was dropped: a walk that funds
every qualified entrant carries nothing. With four validators raised to 2,048 ETH one epoch earlier (`third_queue`),
all four entered at S+2 with twelve 512-ETH validators. Without the slashing (`queue_only`) they entered one at a time
at S+3, S+6, … and the last at S+11, and the 512-ETH validators never entered. In both runs every entrant took a
freed seat. In `displace`, 12 slashed members of 2,048 ETH freed 12 seats and 24,576 ETH; all sixteen 1,100-ETH
validators entered at S+2, twelve into the freed seats and four in place of 1,024-ETH members (validators 14, 15, 21
and 38), paid from the slashed balance. At core-entry churn each needs about 1.4 epochs, the sixteen about 23.

At mainnet sizes a third of the core frees C/3 of budget in one update: 43,400 to 43,700 epochs (193–194 days) of
core-entry churn in every population, since both scale with T. The 2,048 free seats take at most 2,048 times the cut
(3.87M, 0.22M, 0.58M, 1.63M); the remaining 0.21M, 6.99M, 10.45M and 11.44M can pay for validators that outrank the
last members, each displacing one, until the walk stops. A voluntary exit of the same stake frees it over about 10,900
epochs, at exit churn. So slashing is the one way stake leaves the core without exit churn, and the budget passes that
speed on. The refilled free seats are the spec's design: the core-entry record accepts them because the slashed
validator is slashable already. The displacements funded by the remainder are the open route
"departed balance funds displacements" of [accountable safety under rotation](2026-12-10-accountable-safety-under-rotation.md),
here at its largest; filed as [a finding](../findings/2026-12-11-slashed-departures-fund-displacements.md).

**Nobody chooses the refill; whoever holds the next ranks gets it.** Entrants go by effective balance, then a hash of
the orbit seed of S+2 and the index. A party that expects the slashing, the offender above all, can hold validators
just below the cut or queued above it, and regain that many seats two epochs after losing a third. Reasoned, not run:
evidence includable in any block lets its holder pick the epoch of the refill and so its seed, which matters only
among validators tied at the last funded rank. Seed bias by withholding the epoch's last blocks is the same as at
every set update (core-entry record).

**Self-slashing as a fast exit costs about 0.23–0.30%.** One 8,192-ETH core member slashed alone loses 20.8–24.9 ETH
(initial 2 ETH, correlation 5.1–9.3 ETH, flag penalties about 13.6 ETH), or 18.8–22.9 ETH if its owner proposes the
block that includes the slashing and takes the 2-ETH whistleblower reward, and leaves the core two epochs later instead
of at the end of the exit queue. Its seat goes to the next rank, not to a party it chooses.

### 4. Slashed members keep their PTC seats for the rest of the slashing epoch and the next, and their votes count

`process_ptc_window` fixes each epoch's PTC two epochs ahead from that epoch's attesting set, so a validator slashed in
epoch S keeps every seat it holds in S and S+1 and has none from S+2. On the minimal run the slashed held 18 of 64
seats in S and 26 of 64 in S+1; on the mainnet preset 334 and 348 of 1,024; in S+2 none. Nothing rejects a slashed
member's payload attestation: `on_payload_attestation_message` and the gossip check test PTC membership and the
signature only (PQ blocks carry no payload attestations).

For a slashed third (v ≈ 0.33 of attesting stake per seat), each slot gives it at least 8 seats (griefing) with
probability 0.88, at least 10 (theft) with 0.65–0.66 and a majority of 17 with 0.015–0.016 ([PTC at 32](2026-12-11-ptc-at-32.md)
thresholds). Over the at most 63 slots left, that is about 55–56, 41 and 1 slots. These members held the same seats
before they were caught; the spec takes the seats away within two epochs. Heze keeps a slashed validator in the PTC
until its exit epoch.

### 5. No position makes being slashed cheaper; the differences are elsewhere

| Difference | Core | Orbit | Outside | Size |
| --- | --- | --- | --- | --- |
| Flag penalties in an epoch whose set already holds it | unscaled | × candidates / orbit size | – | +0.001–0.007% of stake for the orbit (run: matched to the Gwei) |
| Frees entry budget | yes | no | no | part 3 |
| Removes PTC seats | yes | yes | holds none | part 4 |
| Leak exposure after slashing | full, as before | full, unsheltered | full, unsheltered | outside the core an unslashed validator is sheltered from the leak ([leak record](2026-12-11-leak-core-and-orbit.md)); a slashed one is eligible and leaks every epoch |
| Escape from the correlation penalty behind an exit queue | by inclusion order | by inclusion order | by inclusion order | part 2 |

**Slashings outside the core are weighed against the attesting set's stake.** An incident that slashes stake with no
finality weight, such as a client bug among validators outside the core, is charged S/T times mainnet's rate:
3.45 (today's credentials), 1.96 (today merged), 1.28 (Hegotá forecast) and 1.08 (plateau). 5% of all stake slashed
costs 51.8%, 29.4%, 19.3% and 16.3% of it, against 15.0% on mainnet; full loss starts at 9.7%, 17.0%, 25.9% and 30.8%
of all stake, against 33.3%. On the minimal run, 1,280 ETH slashed outside both sets cost 7.62% against 6.17% with all
active stake as the total. The spec does not say so: `process_slashings` is not listed as modified, and the change
comes through `get_active_validator_indices`. Filed as [a finding](../findings/2026-12-11-slashing-total-outside-core.md).

### Keeping slashed members seated until their exit (the trial option)

| | Today's spec | Seated until exit |
| --- | --- | --- |
| Correlation penalty, a third of the core | 100% (T after refill < C) | C/(C+R) or more, 99.3–99.8% |
| Exit-queue escape (part 2) | margin about 5 days | the same: exits use the same churn |
| Budget after a mass slashing | C/3 at once, remainder funds displacements | seats free as the slashed exit, over about 48 days |
| Justification, over a third slashed | two epochs lost (run) | none until the leak drains them (about 4.4 days at 34% of the core, leak record) or they exit; exactly a third needs every other member |
| PTC, slots with the slashed third holding at least 8 / 10 / 17 seats | about 55–56 / 41 / 1 | 98,000–100,000 / 50,000–52,000 / 440–470 over 48 days |
| Weak subjectivity under the stricter readings | 25–38% below normal at 2,048 ETH slashed an epoch, at 33.7M ETH ([accountable safety](2026-12-10-accountable-safety-under-rotation.md)) | normal |

## What it means for the spec

- **Keeping slashed members seated** buys the normal weak subjectivity period under the stricter readings and a
  budget that frees over weeks, and costs days without finality after a slashing of over a third and a slashed third
  in the PTC for about 48 days. It changes neither the correlation penalty nor the exit-queue escape. The budget part
  is also available alone, through the trial that funds only freed seats from departed balance
  ([61686ae9b](https://github.com/ethlabs-org/consensus-specs/commit/61686ae9be263700dffaeda97b57967bdd9f0df4) with
  [ea076ae65](https://github.com/ethlabs-org/consensus-specs/commit/ea076ae65068a1ec14d4a2dd9c7043ef6cf1e3e8)).
- **The exit-queue escape** (medium): the owners choose between closing it and stating the margin in the spec. The
  smallest PQ-local fix exits a slashed validator
  without churn in a modified `slash_validator` (its exit epoch the earlier of its own and the slashing epoch + 5, so
  an exited validator is not reactivated): its withdrawable epoch is then
  always the slashing + 8,192, so the penalty always sees its slashing. A slashed validator is out of the core already
  and cannot withdraw for 8,192 epochs, so it gains nothing from leaving the queue; honest exits no longer wait behind
  it.
- **The slashing total** (low): the owners choose between the attesting set (today: a third of the core in full,
  outside incidents at S/T times mainnet), all active stake (outside incidents as mainnet, a third of the core at
  29.8–100%), the core (as today, at S/C), or core slashings against the core and the rest against S (both as
  wanted, but it needs a second slashings vector). On these numbers keep the attesting set and state its effect; the
  finding gives the wording.
- **Departed balance funding displacements** (low): the open trial
  [61686ae9b](https://github.com/ethlabs-org/consensus-specs/commit/61686ae9be263700dffaeda97b57967bdd9f0df4) with
  [ea076ae65](https://github.com/ethlabs-org/consensus-specs/commit/ea076ae65068a1ec14d4a2dd9c7043ef6cf1e3e8), on an
  earlier base, caps a displacement at the carry and the churn, which closes the slashing case too.
- **Records to correct when next touched** (no spec action): core-only-finality and accountable-safety-under-rotation
  give a third of the core's penalty as C/(C+R); with the refill it is the full effective balance.
- **Tests:** on the minimal preset with its own config, no slashing that runs through epoch processing reaches a
  correlation penalty (withdrawability delay 256 against a 64-epoch vector). A PQ test of the penalty must set the
  withdrawable epoch, as the inherited tests do, or override the delay.

## Open questions

- Slashing during an inactivity leak: entry is frozen and the budget banks at most 8,192 ETH, so slashed seats stay
  empty until the leak ends; not run.
- How long exit queues on a pq-orbit chain will be. On PQ a given queue in ETH lasts 1.08 to 3.45 times longer than
  on Heze, so the 5-day margin is closer than it looks.
- Whether a party that expects to be slashed would prepare validators just below the cut to regain seats at once; it
  costs nothing beyond the stake it holds there, which is limited to 2,048 seats at the cut plus any queue above it.
