---
kind: analysis
title: The upgrade's side of consensus-specs#5987 should apply thresholds as caps written only when they change today's behaviour, merge into the target's registration as it stands at the fork, settle every effective balance before the draws and redraw the PTC of F and F+1; settling the EIP-7251 queue at F is a separable option
status: draft
authors: fradamt:pq-5987
task: -
spec: ethlabs-org/consensus-specs@585ec6e07896fe0b1b9401cf8679db860221685a
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/findings/2026-12-11-low-registration-ptc-at-the-upgrade.md, notes/analysis/2026-12-10-maxeb-8192.md
updated: 2026-12-11
---

## Question

What should the PQ upgrade do with the registrations that consensus-specs#5987 leaves in Heze: key registrations
carrying a sweep threshold, and consolidations naming a target? And how does that compare with the draft upstream
fork side, consensus-specs#5989 (head `b9bcbcc1829e2e674492847542f7e61049f62678`), and with an independent design by
a second model?

## Method

- Prototype: ethlabs-org/consensus-specs `work/pq-5987-fork-design` at
  `763ce29bd1892453c9fecd32ad08e5db612cd9ef`, four commits on `pq-orbit` `585ec6e07`, which carries the
  finalized-registration filter:
  1. merge #5987 into Heze, keeping the filter's `epoch`;
  2. the design;
  3. settling the EIP-7251 queue, as an option;
  4. redrawing the PTC.
- Checks, on the minimal preset:
  - `make lint` is clean.
  - The trial adds no failure to those of `585ec6e07`, whose filter tests are still being fixed.
  - Nine fork tests pass. Each new rule has a test that fails when the rule is removed.
- The same nine tests were run against #5989: 2 pass, and 7 fail on real differences, listed below.
- The comparison with the second design uses its working tree, which is not yet committed.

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

| Topic | This design | #5989 draft | Second design (work in progress) |
|---|---|---|---|
| Merge rule | Follow the target | Exact key and threshold | Exact key only |
| Threshold below balance | Swept at F (open) | Raised to the balance, beyond one increment | Raised to the effective balance |
| Credentials | Written only when behaviour changes; 2,048 as zero | Every registered validator: `0x01` → `0x02` with 32; `0x02` gets its cap written (2,048, or 2,049 with unswept rewards) | Written only when the reading changes |
| `0x01` | Switched only above 32 | All registered switched | Never switched |
| Out-of-range threshold | No change | Heze's maximum, overwriting a deposit-chosen cap | Default |
| Partial withdrawals of a source | Lapse | Lapse | Moved to the target at the same address, else dropped |
| EIP-7251 queue | Carried; settling at F is an option | Carried | Carried; settling at F is an option |
| Finality filter | Strict `<` (landed) | Not yet (older base) | `<=` |
| PTC at F, F+1 | Redrawn | Kept: merged sources hold empty seats | Redrawn |

All three agree on one-hop churn-free merges, the cap in bytes 1–2 with the floor at 32, effective balances settled
before the draws, deposits staying on the source, and carrying the queue by default.

## What it means for the spec

- #5989 as drafted would change the credentials of every registered validator at F. That trips the deployed exact-match checks listed in the earlier record, Lido's oracle first. Writing only non-default values avoids it.
- Heze-side changes that would simplify the fork:
  - a same-address check;
  - the threshold's unit, range and zero default;
  - rejecting a source with pending partial withdrawals;
  - an `epoch` on the record, compared field by field (a whole-record `not in` check never matches once the record carries an epoch);
  - no proof of possession when source ≠ target.

## Open questions

- Whether the fork follows the target or requires an exact match.
- Whether a threshold below the balance is swept or raised.
- Whether to settle the EIP-7251 queue at F.
- The reconciliation with the second design once it is committed.
