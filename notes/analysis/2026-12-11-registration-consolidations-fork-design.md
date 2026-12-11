---
kind: analysis
title: The upgrade's side of consensus-specs#5987, reconciled across two independent designs, should write thresholds as caps only when they change today's behaviour, raise a threshold below the effective balance, clear stale credential bytes of unregistered validators, merge in one hop without comparing thresholds, cap effective balances before the draws and redraw the PTC of F and F+1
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
a second model (ethlabs-org/consensus-specs `work/pq-5987-neon-design` at
`c56575bc1d546c91851f843a3cdf99eb23fca4ff`, on `pq-orbit` `55b1cd6c3`)?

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
- The second design was done without reading this one or #5989, and was then compared and reconciled.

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

**A threshold below the balance: raise it to the effective balance.**

- This prototype swept the excess at F. Weak subjectivity is unaffected either way, because the swept stake carries no PQ weight.
- The second design, #5989 and EIP-8148 all raise.
- The decisive case is the default: a target registered with threshold 0 (2,048) that receives 4,000 ETH would have 1,952 ETH swept by accident.
- Sweeping would also let registered stake leave faster than unregistered stake, which waits `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`.
- Raise to the effective balance rather than the balance, so caps stay whole ETH.

**Stale credential bytes bypass the unregistered delay (found by the second design, confirmed on this prototype).**

- Lowering the floor to 32 makes values in [32, 2,047] in bytes 1–2 live, and deposits never had to keep those bytes zero.
- On this prototype, an unregistered `0x02` validator with bytes 1–2 = 64 and 2,048 ETH has its effective balance capped at F. It is then partially withdrawable at once, so 1,984 ETH leave despite its withdrawable delay.
- Fix: clear bytes 1–2 of unregistered `0x02` validators at F, let a registration's threshold decide for registered ones (0 meaning 2,048), and clear the bytes on an EIP-7251 switch after F.
- No mainnet validator has non-zero bytes 1–11 today (finalized state of 2026-12-11, 2,422,229 records), but a deposit before F could create one.

**Comparison.**

| Topic | This design | #5989 draft | Second design |
|---|---|---|---|
| Merge rule | Follow the target | Exact key and threshold | Exact key only |
| Threshold below balance | Swept at F (now: raise) | Raised to the balance, beyond one increment | Raised to the effective balance |
| Credentials | Written only when behaviour changes; 2,048 as zero | Every registered validator: `0x01` → `0x02` with 32; `0x02` gets its cap written (2,048, or 2,049 with unswept rewards) | Written only when the reading changes |
| `0x01` | Switched only above 32 | All registered switched | Never switched |
| Out-of-range threshold, stale bytes | No change: stale bytes stay live (bypass) | Heze's maximum for registered validators; unregistered ones keep stale bytes | Default 2,048; stale bytes of unregistered validators cleared |
| Partial withdrawals of a source | Lapse | Lapse | Moved to the target at the same address, else dropped |
| EIP-7251 queue | Carried; settling at F is an option | Carried | Carried; settling at F is an option, with the source's excess kept until its scheduled withdrawable epoch |
| Finality filter | Strict `<` (landed) | Not yet (older base) | `<=`; identical re-registration is a no-op |
| PTC at F, F+1 | Redrawn | Kept: merged sources hold empty seats | Redrawn |

All three agree on:

- one-hop churn-free merges;
- the cap in bytes 1–2 with the floor at 32;
- effective balances set before the draws;
- deposits staying on the source;
- carrying the queue by default.

The two independent designs also agree on:

- no threshold comparison at the fork;
- writing credentials only when the reading changes;
- never paying a source's partial withdrawal from a target to another address;
- redrawing the PTC.

**Reconciled design:**

1. Drop unfinalized registrations (strict `<`, as landed).
2. Apply thresholds only where they change the reading. Raise a threshold below the effective balance to it. Clear stale bytes of unregistered `0x02` validators.
3. Merge in one hop without comparing thresholds. Follow the target's key if Heze checks that source and target share a withdrawal address, and require the repeated key to match if it does not.
4. Cap every effective balance before the draws.
5. Redraw the PTC of F and F+1.

**Still open:**

- following or pinning the target's key;
- switching a `0x01` validator that asks for more than 32 at F, or leaving that to an EIP-7251 switch after F;
- a source's partial withdrawals: lapse, or move to a target at the same address;
- settling the EIP-7251 queue at F, and whether its churn counters then reset.

## What it means for the spec

- #5989 as drafted would change the credentials of every registered validator at F. That trips the deployed exact-match checks listed in the earlier record, Lido's oracle first. Writing only non-default values avoids it.
- Heze-side changes that would simplify the fork:
  - a same-address check;
  - a `0x02`, active target;
  - rejecting a source with pending partial withdrawals;
  - the threshold's unit, its big-endian-to-little-endian encoding, its range and zero default;
  - an `epoch` on the record, compared field by field (a whole-record `not in` check never matches once the record carries an epoch);
  - identical re-registrations as no-ops, so a retried transaction near F does not lose finality;
  - no proof of possession when source ≠ target.

## Open questions

- The four choices listed under "Still open".
- Whether a landing builds on the second design's branch (which has most of the reconciled rules) or on this one, rebased on `pq-orbit` with the landed filter.
