---
kind: finding
title: A slashed validator whose exit lands more than 12,031 epochs after its slashing pays no correlation penalty, so an exit queue of more than about 5 days ahead of a slashed third lets part of it escape (10% at 10 days, half at 30)
status: open
severity: medium
authors: casparschwa:orbit-9
task: #48
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: notes/analysis/2026-12-11-slashing-core-and-orbit.md, notes/analysis/2026-12-10-accountable-safety-under-rotation.md
updated: 2026-12-11
---

## Summary

`slash_validator` queues a slashed validator's exit at exit churn, and `process_slashings` charges it at its
withdrawable epoch less 4,096. Once the exit lands more than 7,936 epochs after the slashing, the withdrawable epoch
follows the exit, and from 12,032 epochs on, `process_slashings` runs after the slashings vector has dropped the
slashing: the correlation penalty is zero. A third of the core exits over about 10,900 epochs at the attesting set's
exit churn, so an exit queue already longer than 1,120 to 1,168 epochs (5.0 to 5.2 days) when the slashing lands lets its tail
escape: 10% of it at 10 days, half at 30 days. Accountable safety rests on that penalty. The behaviour is inherited
from Electra, but on pq-orbit a slashed member leaves the core two epochs after its slashing whatever its exit epoch,
so queueing its exit no longer protects finality.

## Where

At `7122a2a9d`, all inherited:

- `slash_validator` (Gloas, [beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/gloas/beacon-chain.md)):
  `initiate_validator_exit`, then `withdrawable_epoch = max(withdrawable_epoch, epoch + EPOCHS_PER_SLASHINGS_VECTOR)`.
- `initiate_validator_exit` (PQ) and `compute_exit_epoch_and_update_churn` with `get_exit_churn_limit` (Gloas): the
  attesting set's stake / 32,768 an epoch.
- `process_slashings` (Electra): charges validators with `epoch + EPOCHS_PER_SLASHINGS_VECTOR // 2 == withdrawable_epoch`,
  reading `sum(state.slashings)`, which `process_slashings_reset` clears epoch by epoch.

## Evidence

A pyspec run at `7122a2a9d` (minimal preset, core 48, orbit 8, the withdrawability delay and exit churn quotient set
so that the window relates to the exit queue as on mainnet;
[spec_runs.py](../analysis/2026-12-11-slashing-core-and-orbit/spec_runs.py), scenario `third_exitq`): 16 core members,
an orbit member and an outside validator slashed in one epoch behind a 45-epoch exit queue. The 8 whose exits landed
within 93 epochs lost 99.90% of their effective balance to the correlation penalty; the other 10, exiting 98 to 136
epochs after the slashing, lost 0.058–0.096% in all. Without the queue (`third`) all 18 lost everything.

At mainnet sizes ([mainnet.py](../analysis/2026-12-11-slashing-core-and-orbit/mainnet.py)), share of a slashed third
of the core still charged, all four populations (today's credentials, today merged, Hegotá forecast, plateau):

| Exit queue ahead | 0 days | 10 days | 20 days | 30 days | 53 days |
| --- | ---: | ---: | ---: | ---: | ---: |
| Share charged | 100% | 90% | 69% | 48–49% | 1% |
| ETH burned, Hegotá forecast (C/3 = 11.03M) | 11.03M (11.02M at 5 days) | 9.88M | 7.61M | 5.33M | 0.10M |

Behind 2.5M ETH of queued exits, 2.06M, 1.75M, 1.37M and 1.16M ETH of the slashed third escape. On pq-orbit the exit
churn counts the attesting set, not all stake, so a queue of the same ETH lasts 1.08 to 3.45 times longer than on
Heze. Who escapes follows the order the slashings are included, which the including proposer chooses. For comparison,
today's mainnet rules (exit churn capped at 256 ETH) charge only 22% of a slashed third of all stake even with no
queue; Heze, whose exit churn is uncapped, has the same 5-day margin as pq-orbit.

## Proposed fix

The owners choose between:

1. **Exit slashed validators without churn** (PQ-local, about 5 lines, estimate): a modified `slash_validator` sets
   `exit_epoch = min(exit_epoch, compute_activation_exit_epoch(epoch))` (so a validator slashed after its exit, which
   is slashable until withdrawable, is not made active again) and `withdrawable_epoch = epoch + EPOCHS_PER_SLASHINGS_VECTOR`
   instead of calling `initiate_validator_exit`. `process_slashings` then always runs 4,096 epochs after the slashing,
   inside the window. The slashed validator has left the core already and cannot withdraw for 8,192 epochs, so it gains
   nothing; honest exits stop waiting behind a mass slashing, and the slashed leave all active stake (the base reward's
   total) sooner. It departs from upstream, which keeps the queue.
2. **State it**: a note on `slash_validator` or in the weak subjectivity guide that the correlation penalty applies in
   full only to slashed validators whose exit is at most 12,031 epochs after their slashing, which an exit queue of
   more than about 5 days ahead of a slashed third breaks.

## Resolution

Open.
