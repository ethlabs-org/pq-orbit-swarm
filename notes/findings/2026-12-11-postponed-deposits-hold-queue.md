---
kind: finding
title: Deposits for validators exited at the upgrade stay postponed for 2^14 epochs and each 16 of them delays every later deposit by one epoch, so anyone can stall the deposit queue for weeks with capital that is returned
status: open
severity: medium
authors: casparschwa:orbit-8
task: #26
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/reviews/2026-12-11-open-review-claude.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-spec-rationale-fork.md
updated: 2026-12-11
---

## Summary

`process_pending_deposits` handles at most `MAX_PENDING_DEPOSITS_PER_EPOCH` (16) queue entries per epoch, and a
deposit for a validator that has exited but is not yet withdrawable counts as one of them while it is moved
to the back of the queue. The upgrade exits every validator that did not register and makes an unslashed one
withdrawable at most `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY` (2^14 epochs, about 73 days) later. A
deposit naming such a validator by its BLS public key is therefore postponed, epoch after epoch, for up to 73
days. Each 16 such deposits ahead of a deposit delay it by one epoch, so 3,600 one-ETH deposits delay every
later deposit by about a day, and 50,400 by about two weeks. The ETH is credited to the named validator once it
is withdrawable, so a depositor that names its own unregistered validator with execution credentials gets it
back. The deposits held up include the new deposits of stakers who missed registration and are re-entering
after the upgrade. A shorter form of the same delay stays open for good after the upgrade: a deposit naming a
fresh BLS key creates a validator that is exited at once and withdrawable 256 epochs later, and further
deposits naming that key are postponed for those 256 epochs.

## Where

At `2aef45d3d`:

- [`process_pending_deposits`, beacon-chain.md L2147–L2194](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2147-L2194):
  `next_deposit_index` counts postponed deposits toward `MAX_PENDING_DEPOSITS_PER_EPOCH`, and postponed
  deposits are appended after the rest of the queue.
- [`compute_validators`, fork.md L270](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork.md#L270-L314):
  an unregistered validator gets `exit_epoch` at most F and `withdrawable_epoch` at most F + 2^14
  (L298).
- [`process_deposit_request`, beacon-chain.md L2667](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2667-L2690)
  queues any deposit, and
  [`compute_deposit_pubkey`, L1166](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1166-L1173)
  maps a BLS-named deposit to the legacy key that the unregistered validator holds, so the deposit finds it.
- [`apply_pending_deposit`, beacon-chain.md L2107–L2139](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2107-L2139):
  a BLS-named deposit for a new key creates a validator exited at once, withdrawable after
  `MIN_VALIDATOR_WITHDRAWABILITY_DELAY` (L2130–L2134).
- Inherited from Electra
  ([`process_pending_deposits`, electra/beacon-chain.md L1161–L1225](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/electra/beacon-chain.md#L1161-L1225)),
  where postponement starts when an exit is initiated and lasts through the exit queue plus 256 epochs
  (about 27 hours), or plus 8,192 epochs for a slashed validator. There the depositor needs a validator of
  32 ETH that is exiting, or one that was slashed; after the upgrade it needs only a BLS public key.

## Evidence

A pyspec run at `2aef45d3d`, minimal preset (`test_item_b_*` in
`notes/reviews/2026-12-11-open-review-claude/test_review_26_stress.py`; copy it into
`tests/core/pyspec/eth_consensus_specs/test/pq/unittests/` and run `make test fork=pq k=test_item_b`). One
validator is set up as the upgrade leaves an unregistered one: legacy key, exited this epoch, withdrawable
2^14 epochs later. K one-ETH deposits naming it by its BLS public key go into the queue, then a one-ETH top-up
for an active validator. Full epoch transitions are run until the top-up leaves the queue:

| K postponed deposits ahead | Epochs until the top-up is applied |
| ---: | ---: |
| 0 | 1 |
| 160 | 11 |
| 480 | 31 |

That is K/16 + 1, and all K deposits are still queued afterwards. The run calls the state transition with
no blocks; nothing else in it touches the queue.

On mainnet the delay is K/16 epochs for every deposit that enters the queue behind them, for as long as the
named validator is not withdrawable: up to F + 2^14 for one exited at the upgrade. It needs one deposit
transaction per ETH and the capital stays locked until that epoch; on a validator with `0x00` credentials
it stays locked for good, since `BLSToExecutionChange` is removed. Honest flows can cause it too, for
example pending top-ups at the fork for validators that did not register, or a pool's automation that keeps
topping up validators that missed the fork. Nothing is lost and safety is not affected; the cost is the
delay of entry, top-ups and the excess balance queued by switches to compounding. Confidence in the
mechanism: high (run). The dollar cost of the delay to the depositor is an estimate.

## Proposed fix

Credit a deposit at once, without churn, when its validator is unslashed, no longer active
(`exit_epoch <= current epoch`) and not the `source_index` of any pending consolidation; postpone it otherwise,
as today. Such a validator can never be active again and the sweep withdraws its balance at
`withdrawable_epoch`. The consolidation condition is needed: without it, a top-up credited to an exited
consolidation source raises its effective balance, and `process_pending_consolidations` then moves it into the
active target without churn (a run of the narrower rule on minimal moved about 2,047 ETH into the target where the
spec moves about 32, against an activation churn of 128 ETH an epoch). This removes the window for every unslashed
validator exited at the upgrade, in a few lines of `process_pending_deposits`, and keeps Electra's behaviour
for exiting, slashed and consolidating validators. It covers validators created by BLS-named deposits too,
since they are exited when created. The
alternative of not counting postponed deposits toward `MAX_PENDING_DEPOSITS_PER_EPOCH` lets one epoch scan
the whole queue, so it would need its own bound.

## Resolution

Open.
