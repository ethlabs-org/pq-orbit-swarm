---
kind: analysis
title: The upgrade's side of consensus-specs#5987, reconciled across two independent designs, should write thresholds as caps only when they change, raise a threshold below the effective balance, clear stale credential bytes of unregistered validators, merge into the target's registration as it stands at F, cap effective balances before the draws and redraw the PTC of F and F+1; #5989 needs eight changes, two of them blocking
status: final
authors: fradamt:pq-5987, fradamt:pq-5987-second
task: -
spec: ethlabs-org/consensus-specs@60cdd0746c5dbd74445d844ad7cb7a36bfa29e7e
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/findings/2026-12-11-low-registration-ptc-at-the-upgrade.md, notes/analysis/2026-12-10-maxeb-8192.md
updated: 2026-12-11
---

## Question

What should the PQ upgrade do with the registrations that consensus-specs#5987 leaves in Heze: key registrations
carrying a sweep threshold, and consolidations naming a target? And how does that compare with the draft upstream
fork side, consensus-specs#5989 (head `b9bcbcc1829e2e674492847542f7e61049f62678`), and with an independent second
design?

## Method

- First prototype: ethlabs-org/consensus-specs `work/pq-5987-fork-design` at
  `763ce29bd1892453c9fecd32ad08e5db612cd9ef`, four commits on `pq-orbit` `585ec6e07`, which carries the
  finalized-registration filter (since updated on `pq-orbit` `cf754297d` to compare `registration.slot <= finalized_slot`):
  1. merge #5987 into Heze, keeping the filter field;
  2. the design;
  3. settling the EIP-7251 queue, as an option;
  4. redrawing the PTC.
- Checks for the first prototype, on the minimal preset:
  - `make lint` is clean.
  - The trial adds no failure to those of `585ec6e07`, whose filter tests are still being fixed.
  - Nine fork tests pass. Each new rule has a test that fails when the rule is removed.
- The same nine tests were run against #5989: 2 pass, and 7 fail on real differences, listed below.
- Second independent prototype (completed before reading the first prototype or #5989): ethlabs-org/consensus-specs
  `work/pq-5987-neon-design` at `c56575bc1d546c91851f843a3cdf99eb23fca4ff`, three commits on `pq-orbit` `55b1cd6c3`:
  1. `fab0295f6`: Heze #5987 fields + finality epoch + hardened target/source checks (`0x02` active target, zero pending partial withdrawals, no `sweep_threshold` match on consolidations, exact re-registration no-op);
  2. `32d355682`: PQ fork core (threshold raising, `[32, 8192]` range, dirty pre-upgrade credential sanitization on unregistered `0x02` validators and `switch_to_compounding_validator`, PTC redraw);
  3. `c56575bc1`: separable `settle_pending_consolidations` before PQ merges, with queue reset.
- Checks for the second prototype, on the minimal preset: `make lint` clean; 79 passed (16 skipped) in Heze tests; 224 passed (0 failed) in PQ tests.

## Result

**Reconciled upgrade, in order.** Both designs agree on all of it.

1. **Finality.** Drop registrations written after the finalized slot: `registration.slot <= compute_start_slot_at_epoch(finalized_checkpoint.epoch)`, as on `pq-orbit`. The filter covers consolidations too.
2. **Thresholds.** Each key registration's threshold, in ETH, becomes the cap in credential bytes 1–2. The range is [32, 8,192].
   - Bytes are written only when the cap changes, and 2,048 is stored as zero, so validators keeping today's behaviour keep their credentials byte for byte. Several deployed staking contracts and oracles compare all 32 bytes.
   - A threshold below the effective balance is raised to it. Merged targets use `floor(balance)`, up to 8,192.
   - Zero or out of range keeps the stored cap, which is raised the same way if it is below the effective balance.
   - A `0x01` validator switches to `0x02` only when its own registration asks for more than 32.
   - Bytes 1–2 of unregistered `0x02` validators are cleared, and so are those of any `0x01` → `0x02` switch after F.
3. **Merges.** A consolidation merges, in one hop and without churn, into the target's registration as it stands at F, key and threshold included.
   - Its target must hold a finalized key registration whose key is not derived from its BLS key. Otherwise the source is unregistered: exited, keeping its balance, withdrawable after `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`.
   - The result does not depend on order, and no chain or loop can reach F.
4. **Pending operations.** Deposits to a merged source stay on it and are swept to the source's address. A merged source's partial withdrawals lapse. The EIP-7251 queue is carried.
5. **Effective balances.** Every effective balance is capped before `initialize_attesting_sets`, the proposer lookahead and the PTC.
6. **PTC.** The window for F and F+1 is redrawn with `compute_ptc` from the upgraded state.

**Separable option: settle the EIP-7251 queue at F, using the second design's version.** It runs before the merges and moves each unslashed source's `min(balance, effective_balance)`. The source keeps its scheduled withdrawable epoch, the target's effective balance is updated only if the target is active and registered, and the queue and its churn counters reset.

**Why raise rather than sweep.**

- Sweeping a threshold's excess at F would send 1,952 ETH out of a default-threshold (2,048) target that received 4,000 ETH. It would also let registered stake leave faster than unregistered stake.
- Weak subjectivity is not the reason: stake above a cap never carries PQ weight.
- The cost of raising is that no request after F can lower a cap it raised.

**Stale bytes bypass the unregistered delay unless cleared.** On the first prototype, an unregistered `0x02` validator with bytes 1–2 = 64 and 2,048 ETH became partially withdrawable at F, so 1,984 ETH would leave despite its delay. No mainnet validator has non-zero bytes 1–11 today (2,422,229 records, finalized state of 2026-12-11), but a deposit before F could create one.

**#5989 (draft, head `b9bcbcc18`).** It agrees on one-hop churn-free merges, the floor at 32, effective balances capped before the draws, deposits staying on the source, and the carried queue. Of the first prototype's nine fork tests, 2 pass on it. It needs eight changes:

1. **(blocking) It rewrites every registered validator's credentials.** `0x01` becomes `02 20 00…`, and `0x02` gets `02 00 08…` (or `02 01 08…` with unswept rewards).
2. **(blocking) It keeps Heze's PTC for F and F+1.** Merged and unregistered validators' seats then go unused: 36 of 64 slots lose the majority when every owner merges.
3. It predates the finality filter. The record needs `slot`, a field-by-field target match, and no-op re-registrations.
4. It raises against `balance`, which gives caps like 2,049. Zero overwrites a stored cap.
5. It leaves stale bytes 1–2 on unregistered validators.
6. It requires an exact key and threshold match, which strands sources when the target changes either.
7. Its case table misses:
   - target changes;
   - a slashed target;
   - registrations written after finality;
   - a target with a key derived from its BLS key;
   - a pending target;
   - partial withdrawals;
   - pending EIP-7251 consolidations into unregistered targets;
   - stale bytes;
   - cross-address merges.
8. It has no tests.

## What it means for the spec

**Heze (#5987):**

- the same withdrawal address for source and target;
- a `0x02`, active target;
- no pending partial withdrawals on the source;
- no threshold match on consolidations;
- identical re-registrations as no-ops;
- a field-by-field target match, and a finality field if Heze adopts the filter;
- a defined threshold unit, range and zero meaning.

**EIP-8483:**

- the 190-byte layout, with the threshold big-endian in calldata and logs and little-endian `Uint16` in SSZ (a missed byte swap turns 32 into 8,192);
- no proof of possession when source ≠ target (a distinct calldata length);
- a log of source, target and threshold.

**EIP-8148:** store its default threshold as zero.

**Disagreements, resolved:**

| Issue | First design | Second design | Resolution |
|---|---|---|---|
| Merge rule | Follow the target as of F | Exact key match | Follow the target; the second design agrees once Heze checks addresses, and the stake sits under the target's address either way |
| Threshold below balance | Sweep at F | Raise | Raise |
| `0x01` | Opt-in switch | Never switch; `0x02` targets | Opt-in switch on self-registration; consolidation targets must be `0x02` |
| Same address | Required in Heze | Cross-address allowed | Ask for it in Heze. If declined, the fork accepts cross-address merges, so Heze and the fork agree |
| Zero threshold | Keep the stored cap | Default 2,048 | Keep the stored cap, raised to the effective balance |
| Partial withdrawals of a source | Lapse | Move to a same-address target | Lapse |
| Settling the queue (option) | After the merges, source withdrawable at F | Before the merges, scheduled epoch kept, counters reset | The second design's version |

## Open questions

- Whether builder registrations also take the finality filter (the second design adds it; `pq-orbit` leaves builders out).
- Whether to settle the EIP-7251 queue at F.
- Confirming the raise, which closes the choice between raising and sweeping.
