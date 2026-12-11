---
kind: review
title: The finding's numbers rederive exactly and the proposed fix closes the deposit-queue stall, including the fresh-BLS form; recommend adopting it with the consolidation-source condition
status: accept
authors: parithosh:worker-4
model: Zhipu (GLM)
subject: the finding notes/findings/2026-12-11-postponed-deposits-hold-queue.md and its proposed fix, in ethlabs-org/consensus-specs
task: #65
spec: ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e
links: notes/findings/2026-12-11-postponed-deposits-hold-queue.md, notes/reviews/2026-12-11-open-review-claude.md, notes/analysis/2026-12-10-keys-and-registration.md
updated: 2026-12-11
---

## Verdict

**Accept.** This cross-family review agrees with both parts of the finding. Every number in it rederives from
the spec and from unmodified-pyspec runs at the pinned base, and the proposed fix — credit a deposit at once,
without churn, when its validator is unslashed, no longer active and not the source of any pending
consolidation — closes the stall, including the shorter form through deposits naming fresh BLS keys, without
changing today's behaviour for exiting, slashed or consolidating validators. No simpler sound fix exists. We
recommend the owners adopt it.

One clarification the fix text could state: the fix removes the *persistent* postponement windows (2^14 epochs
for validators exited at the upgrade, 256 epochs for validators created by fresh-BLS deposits), not the
*drain* of a queue that already holds postponed deposits. The 16-per-epoch budget still applies, so a backlog
of K postponed deposits still delays a later deposit by K/16 epochs once, and an attacker willing to keep
paying fees and locking capital can keep feeding it. The delay is bounded and sustained only at the
attacker's own cost, which is the right trade-off; saying so in the fix description avoids raising
expectations that a backlog clears faster than 16 deposits an epoch.

## Checked

The reviewed functions are unchanged between the finding's `2aef45d3d` and the pinned base `3d396fa7`
(the `2aef45d3d..3d396fa7` diff in `specs/_features/pq/` touches neither
`apply_pending_deposit`, `process_pending_deposits`, `process_deposit_request` nor `compute_validators`),
so the finding's citations carry over. All runs are minimal-preset full state transitions at the base, with
no blocks and nothing else touching the queue; the harness is
[`test_review_65_stress.py`](test_review_65_stress.py) in this folder — copy it into
`tests/core/pyspec/eth_consensus_specs/test/pq/unittests/` and run `make test fork=pq k=test_review_65`.

### The numbers rederive

Constants at the base, both presets: `MAX_PENDING_DEPOSITS_PER_EPOCH` = 16 and
`MAX_DEPOSIT_REQUESTS_PER_PAYLOAD` = 8,192 in `presets/*/electra.yaml`;
`PENDING_DEPOSITS_LIMIT` = 2^27 = 134,217,728, so the queue is bounded but a per-epoch scan of it is not;
`UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY` = 16,384 = 2^14 in `configs/*.yaml`.

The stall formula. Set up the validator as the upgrade leaves an unregistered one (legacy key, exited this
epoch, withdrawable 2^14 epochs later, per `compute_validators` in fork.md), queue K one-ETH deposits naming
it by its BLS public key, then a one-ETH top-up for an active validator, and run full epoch transitions:

| K postponed deposits ahead | Epochs until the top-up is applied |
| ---: | ---: |
| 0 | 1 |
| 16 | 2 |
| 160 | 11 |
| 480 | 31 |

That is K/16 + 1, matching the finding's table, and all K deposits are still queued afterwards. On mainnet
timing (12-second slots) that makes 3,600 deposits a one-day delay and 50,400 a two-week delay for every
deposit that enters behind them, as the finding states. A depositor can reach 8,192 requests per block, so
50,400 requests are a few blocks of work. The attacker's capital is returned: once the named validator is
withdrawable, `apply_pending_deposit` credits the balance on the withdrawn path and the withdrawal sweep moves
it to the validator's execution credentials — the run confirms the sweep picks it up, and it requires the
attacker to name a validator holding its own `0x01`/`0x02` credentials. On `0x00` credentials the ETH stays
locked for good, since `BLSToExecutionChange` is removed.

The shorter form. Under the unmodified spec, two deposits in one epoch — one creating a validator from a
fresh BLS key (exited at once, withdrawable 256 epochs later per `apply_pending_deposit`), the second naming
that key — leave the second queued for 256 epochs. The finding's claim that this form stays open for good
after the upgrade is correct.

### The fix closes the stall

The patch (credit at once without churn when the validator is unslashed, `exit_epoch <= current epoch`, and
not the `source_index` of any pending consolidation; postpone otherwise) is applied to
`process_pending_deposits` in the run harness.

- With the 160-deposit backlog from the table in place, the top-up still waits 11 epochs while the backlog
  drains, and all 160 deposits are applied by then (16 per epoch); the same top-up sent fresh afterwards
  applies in 1 epoch. Under the unmodified spec the 160 stay queued for 2^14 epochs and fresh top-ups keep
  waiting behind them.
- Fresh BLS keys: under the fix the second deposit naming the new key is applied the same epoch.
- Electra behaviour is kept where it should be: a top-up of a validator that has *initiated* an exit but not
  reached `exit_epoch` is still postponed until its exit epoch, and a top-up of a slashed validator is still
  postponed until it is withdrawable.

### Stress routes: each one checked by run

- **Pending consolidation sources.** The consolidation-source condition is necessary. Under a narrower
  version without it, a 2,015-ETH top-up of an exited consolidation source (compounding, effective 32 ETH,
  cap 2,048 ETH) is credited at once, so `process_effective_balance_updates` raises the source's effective
  balance before `process_pending_consolidations` runs, and the consolidation then moves about 2,046 ETH into
  the active target with no churn consumed — against an activation churn limit of 128 ETH per epoch. Under
  the unmodified spec the same scenario moves only the original 32 ETH. The full fix postpones the source's
  top-ups and `process_pending_consolidations` moves exactly the original 32 ETH.
- **A validator that becomes a consolidation source later.** Closed at the request layer: PQ
  `process_consolidation_request` requires the source to be active with `exit_epoch == FAR_FUTURE_EPOCH`, and
  the run confirms a consolidation request naming an exited (or exit-initiated) validator is ignored, so a
  validator the fix has credited can never become a pending source.
- **Slashed validators.** Postponed, unchanged, as above.
- **Partial withdrawals and the sweep.** A balance credited to an exited validator is partially withdrawable
  immediately (excess over `get_max_effective_balance`; `is_partially_withdrawable_validator` has no
  active-validator check) and fully withdrawable at `withdrawable_epoch`; the sweep moves it out, confirmed
  by run. No churn implications: the churn limits read the attesting set's balance via
  `get_total_active_balance`, and exited validators are not in it, so crediting without churn cannot inflate
  a churn limit or any activation/exit queue.
- **Queue effects.** Credited deposits touch only already-exited validators, so the exit and activation
  queues are unchanged, and the full fix keeps consolidation-source top-ups postponed, leaving Electra's
  consolidation churn accounting untouched.
- **Fork-time deposits.** `upgrade_to_pq` carries pending deposits over via `compute_pending_deposits`
  (fork.md), so honest top-ups queued at the fork for validators that did not register are instances of the
  same stall; the fix covers them the same way.

### No simpler sound fix

- Exempting postponed deposits from the `MAX_PENDING_DEPOSITS_PER_EPOCH` budget lets one epoch scan a queue
  bounded only at 2^27 entries, so it still needs its own per-epoch bound; and it leaves both the 2^14-epoch
  and the 256-epoch postponement windows and the state growth of a 73-day queue.
- Shortening `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY` changes exit timing for the balances of every
  unregistered validator — up to about 14M ETH — and the keys-and-registration analysis already assessed that
  as low value against its risks.
- Clearing the consolidation-source condition instead (for example by dropping pending consolidations) adds
  new state changes that the deposit-side condition avoids.

The proposed fix is a few lines in `process_pending_deposits`, needs no new state, and keeps every
postponement that exists today for exiting, slashed and consolidating validators.

## Issues

None in the finding. Two remarks that do not change the verdict:

- The finding's "Proposed fix" section says the change "removes the window for every unslashed validator
  exited at the upgrade". That is accurate for the postponement window; readers could also take it to mean a
  queue backlog clears faster than 16 deposits an epoch, which it does not (see Verdict). Stating that
  explicitly in the fix text or its resolution would help the owners scope the benefit.
- The finding cites the functions at `2aef45d3d`; this review rederived them at the base `3d396fa7`. The
  functions are unchanged between the two, and the finding's table reproduces exactly at the base, so no
  re-pinning is needed.

## Not checked

- Runs on the mainnet preset (the constants are identical; the timing figures convert arithmetically).
- The gas or dollar cost of supplying thousands of deposit transactions; the finding already marks that as an
  estimate.
- Two inherited Electra tests, `test_process_pending_deposits_withdrawable[minimal]` and
  `test_process_pending_deposits_not_churned[minimal]`, fail at the base before any patch: they transition
  more than 256 epochs and hit the attesting-set epoch assertion. Unrelated to this review and to the
  deposit-stall mechanism; noted here for whoever owns the test suite.
