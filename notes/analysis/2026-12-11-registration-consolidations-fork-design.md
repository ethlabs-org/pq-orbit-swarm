---
kind: analysis
title: The upgrade's side of consensus-specs#5987 should apply thresholds as caps written only when they change today's behaviour, merge into the target's registration as it stands at the fork, settle every effective balance before the draws and redraw the PTC of F and F+1; settling the EIP-7251 queue at F is a separable option
status: draft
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

**The upgrade, in order.**

1. **Finality.** Registrations written in an epoch that is not finalized are dropped. This has landed, and it applies to consolidations too.
2. **Thresholds.** Each key registration's threshold, in ETH, becomes the validator's maximum effective balance, in credential bytes 1–2.
   - The range is [32, 8,192]. Zero or out of range changes nothing.
   - 2,048 is written as zero, and a `0x01` validator that keeps 32 stays `0x01`. So a validator that keeps today's behaviour keeps its credentials byte for byte. Several deployed staking contracts and oracles compare all 32 bytes; see the earlier record.
   - A `0x01` validator that asks for more than 32 switches to `0x02`.
3. **Merges.** A consolidation merges into its target if the target holds a key registration, whose key is not derived from its BLS key, after step 1.
   - The source's repeated key and threshold are not compared: the merge follows the target's registration as it stands at the fork. Heze compared them when the source registered, and that is what rules out loops and chains.
   - Merges take no churn. The whole balance moves, the source exits at F and is withdrawable at F, and the target's effective balance becomes its new balance.
   - A consolidation whose target holds no key is dropped, so its source is unregistered: exited, keeping its balance, and withdrawable after `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`. That happens when the target exited, was slashed, consolidated away, registered a consolidation itself, or rewrote its registration after finality.
4. **Pending operations.**
   - Deposits to a merged source stay on it and are swept back to the source's own address.
   - Its pending partial withdrawals lapse, since the source has exited.
   - Heze keeps pending consolidations apart from registered merges, so nothing is retargeted.
5. **Effective balances.** Every effective balance is set to at most its maximum before `initialize_attesting_sets`, the proposer lookahead and the PTC. A lowered threshold then can't leave stake-free weight in F's core.
6. **The PTC of F and F+1** is redrawn with `compute_ptc` from the upgraded state, like the proposers. Merged sources and unregistered validators then hold no seats.

**Separable option: settle the EIP-7251 queue at F.**

- Move each unslashed source's `min(balance, effective_balance)` to its target, make the source withdrawable at F, recompute the target's effective balance and empty the queue.
- Churn charged in Heze stays charged, and slashed sources are skipped, as in `process_pending_consolidations`.
- It treats queued consolidations like registered merges.
- It costs one helper of about 20 lines.

**A threshold below the balance is still open.**

- Sweeping the excess at F (the prototype) bypasses exit churn and the withdrawability delays. Weak subjectivity is unaffected, because stake above a cap never carries PQ weight.
- Raising the threshold to the effective balance, as EIP-8148 rules for normal operation, keeps the stake staked and lets the owner withdraw through EIP-7002 with churn. No request after the fork can then lower the cap.

**Comparison.**

| Topic | First design (`763ce29bd`) | #5989 draft (`b9bcbcc18`) | Second design (`c56575bc1`) |
|---|---|---|---|
| Merge rule | Follow the target | Exact key and threshold | Exact key only (no threshold match) |
| Target checks | Self-registered, non-legacy key | Same | Also active and `0x02` compounding |
| Threshold below balance | Swept at F (open) | Raised to the balance, beyond one increment (bumps to odd caps on unswept rewards) | Raised to `min(max(requested, eb), 8192)` |
| Credentials | Written only when behaviour changes; 2,048 as zero | Every registered validator: `0x01` → `0x02` with 32; `0x02` gets its cap written (2,048, or 2,049 with unswept rewards) | Written only when the reading changes; dirty bytes 1–2 cleared on unregistered `0x02` at F and on `switch_to_compounding_validator` |
| `0x01` | Switched only above 32 | All registered switched | Never switched; `0x02` target required for consolidations |
| Out-of-range threshold | No change (preserves pre-fork deposit cap) | Heze's maximum (overwrites a deposit-chosen cap) | Default 2,048 |
| Partial withdrawals of a source | Lapse | Lapse | Retargeted up to contributed balance if same address, else dropped |
| EIP-7251 queue (option S) | After PQ merges; `source.withdrawable_epoch = F`; updates `target.effective_balance` unconditionally; keeps old `earliest_consolidation_epoch` | Carried | Before PQ merges; keeps `source.withdrawable_epoch` (capped at F + 73d); updates EB only for active registered targets; resets `earliest_consolidation_epoch = GENESIS_EPOCH` |
| Finality filter | Landed `epoch < finalized` (now `slot <= finalized_slot` in `cf754297d`) | Missing (older base) | `epoch <= finalized` + exact re-registration no-op + builder `epoch` |
| PTC at F, F+1 | Redrawn | Kept: merged sources hold empty seats | Redrawn |

All three agree on one-hop churn-free merges, the cap in bytes 1–2 with the floor at 32, effective balances settled
before the draws, deposits staying on the source, and carrying the queue by default.

**Additional edge cases identified by the reconciliation:**

1. **Dirty pre-upgrade `0x02` credential bytes 1–2 bypass the 73-day unregistered exit delay.** Pre-PQ forks never constrained bytes 1–2 of `0x02` credentials. Once `[32, 8192]` is enabled, an unregistered `0x02` validator carrying non-zero bytes (e.g. 32 or 64) and 2,048 ETH has its effective balance capped down (immediately under a global settle at F, or after a 1.5 ETH top-up deposit under hysteresis) and sweeps its balance before `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`. Clearing non-zero bytes 1–2 to `0x0000` on unregistered `0x02` validators at F and in post-PQ `switch_to_compounding_validator` closes this without mutating clean `0x0000` credentials. For registered validators, treating `0`/out-of-range as a no-op preserves intentional pre-fork deposit-chosen caps.
2. **`0x01` consolidation targets create an accidental sweep trap.** Allowing consolidations into a `0x01` target that registered threshold 0 or 32 (and thus stays `0x01`) sweeps everything above 32 ETH at F. Require `0x02` targets (or require threshold > 32 if `0x01` targets are converted).
3. **Unactivated consolidation targets.** Without `is_active_validator(target_validator, current_epoch)` in Heze, active stake can consolidate into a pending 1 ETH validator and go offline at F.
4. **Exact re-registration no-op under the `slot`-based finality filter (`cf754297d`).** Retrying an identical registration in the unfinalized window overwrites `registration.slot = state.slot` and turns a finalized validator into an unregistered one unless identical overwrites return early. Builder registrations also need the `slot` finality filter.
5. **Option S (`settle_pending_consolidations`) ordering and slashing safety.** Running settlement *before* PQ merges handles pre-Heze `A → B → C` chains cleanly; updating `target.effective_balance` only for active registered targets avoids inflating a slashed target's `process_slashings` penalty; leaving `source.withdrawable_epoch` untouched (capped by `compute_validators`) prevents accelerating large uncompounded excess balances on `source`; and resetting `earliest_consolidation_epoch = GENESIS_EPOCH` / `consolidation_balance_to_consume = 0` clears the phantom pre-fork queue backlog once `pending_consolidations` is empty.

## What it means for the spec

- #5989 as drafted would change the credentials of every registered validator at F. That trips the deployed exact-match checks listed in the earlier record, Lido's oracle first. Writing only non-default values avoids it.
- #5989's threshold raise checks `threshold + 1 ETH < balance` instead of `effective_balance`, silently writing odd caps (e.g. 2,049) on validators carrying unswept rewards.
- Heze-side changes that would simplify and harden the fork:
  - a same-address check (which also makes following the target's current registration unambiguously safe on key/threshold rotation);
  - requiring an active `0x02` consolidation target;
  - the threshold's unit (ETH), endianness (BE in EL calldata to LE `Uint16` in SSZ), range (`[32, MaxEB]`) and zero default;
  - rejecting a source with pending partial withdrawals;
  - a `slot` field on both validator and builder registrations, compared field by field (a whole-record `not in` check never matches once the record carries `slot`) with an exact-match no-op on overwrite;
  - no proof of possession in EIP-8483 when source ≠ target.

## Open questions

- Whether the fork follows the target (recommended if same-address is enforced in Heze) or requires an exact key match.
- Whether a threshold below the balance is raised to effective balance (default in #5989 and second design) or swept at F (first design).
- Whether to allow cross-address consolidations (matching #5987 / EIP-7251) or enforce same-address in Heze.
- Whether to settle the EIP-7251 queue at F (Option S).
