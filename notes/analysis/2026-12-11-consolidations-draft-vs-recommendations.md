---
kind: analysis
title: The pq-orbit-consolidations draft at 05eaf56ec adopts neither of #230's two blocking changes (it rewrites every registered validator's credentials and keeps Heze's PTC for F and F+1) and fully adopts none of the other six; of the #5987 port record it already has the cap in bytes 1–2 at a floor of 32 and no fork-side address or 0x02 checks, but it lacks an active-survivor gate on merges and a clamp of every effective balance
status: final
authors: kevaundray:t248
task: #248
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
model: Claude Opus 5.5, Anthropic
links: ethlabs-org/pq-orbit-swarm#230, ethlabs-org/pq-orbit-swarm#247, notes/analysis/2026-12-11-registration-consolidations-fork-design.md, notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/analysis/2026-12-11-consolidation-proofs.md, ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, pq-orbit-consolidations@05eaf56ecde3e42010e1331a101acd3481f97f50
updated: 2026-12-11
---

## Question

For each change that [#230](https://github.com/ethlabs-org/pq-orbit-swarm/pull/230)
([fork design record](2026-12-11-registration-consolidations-fork-design.md)) recommends for consensus-specs#5989, and
for each recommendation in the [#5987 port record](2026-12-11-registration-consolidations-5987.md): what does the
draft branch `pq-orbit-consolidations` do at `05eaf56ecde3e42010e1331a101acd3481f97f50`, does it already match, and
what is the smallest diff that would adopt it?

## Method

- The pin is `pq-orbit` `81116d48b8ff0fa50ff4d19b22045c64d5df71d3` plus consensus-specs#5987 (draft `f787d1dd0`) and
  #5989 (draft `b9bcbcc18`), merged with no recommendation applied. Read `git diff 81116d48b 05eaf56ec` and the
  files at the pin.
- Line numbers are at the pin:
  - `fork.md` is `specs/_features/pq/fork.md`;
  - `pq.md` is `specs/_features/pq/beacon-chain.md`;
  - `heze.md` is `specs/heze/beacon-chain.md`;
  - `helpers` is `tests/core/pyspec/eth_consensus_specs/test/helpers/pq/fork.py`.
- Claims about the draft that are not plain from reading were checked with temporary fork tests, minimal preset,
  64 validators, upgrade at epoch 0. The tests built Heze states by hand and called `upgrade_to_pq`.
  - **Draft run:** the tests ran on the pin.
  - **Trial run:** the same tests ran on the pin with diffs R1, R2, R4, R5 and R6 below applied.
  - Both runs were reverted afterwards and nothing was committed. The tests pass when the draft rows below hold.
- Ran the pin's own PQ fork tests: `make test fork=pq k=pq_fork`.
- Not redone: graph reachability (chains, loops, stale entries) and balance accounting of consolidation entries. They
  are in the [consolidation proofs record](2026-12-11-consolidation-proofs.md) and in the port record's "Draft
  behaviour" section, which this record cites.
- Following the lead's scope note on #248, the follow-target rule of #230 appears only in the recommendation
  column. The draft applies a consolidation only on an exact match against the target's surviving self-registration.

## Result

**Count.** Of #230's eight changes, the draft adopts none in full. It adopts the finality part of the third. It
adopts neither blocking change: credentials (A1) and the PTC (A2). Of the port record's fourteen recommendations, it
already matches four: B3, B4, B8 and B13. It partly matches four: B6, B7, B9 and B11. B2 is tooling, outside the
spec. The draft lacks two recommendations: a gate that applies a merge only into an active survivor (B1, R9), and a
clamp of every effective balance (B7, R16). It also delays the stale-byte sweep rather than doing it at F (A5).

**Checks run (temporary tests, minimal preset).**

| Check | Draft at the pin | With R1, R2, R4, R5, R6 |
|---|---|---|
| Registered validators whose credentials change | 63 of 63 | 0 of 63 |
| `0x01`, threshold 0, 32 ETH: bytes 0–2 | `02 20 00` | `01 00 00` |
| `0x02`, threshold 0, 2,048 ETH | `02 00 08` | `02 00 00` |
| `0x02`, threshold 0, 2,049.5 ETH (effective 2,048): cap | 2,049 (`02 01 08`) | 2,048 (unchanged) |
| `0x02` with stored cap 4,096, threshold 0, 1,000 ETH: cap | 2,048 (overwritten) | 4,096 (kept) |
| Unregistered `0x02` with stale cap 64, 2,048 ETH | Keeps cap 64. Not partially withdrawable at F. With 2 ETH more, one effective-balance update brings it to 64 and 1,986 ETH become partially withdrawable, while it is withdrawable only at F + 16,384 | Cap cleared to 2,048. 2 ETH are partially withdrawable |
| PTC of F and F+1, every odd validator merged into its even neighbour | 65 of 128 seats held by validators exited at F. In 10 of 16 committees, at least half the seats are exited | 0 of 128 |
| Target with 2,000 ETH changes its threshold from 0 to 100 after a source with 2,000 ETH registered into it | The source exits unregistered with 2,000 ETH. The target keeps 2,000 ETH with its cap raised to 2,000 | The source merges. The target has 4,000 ETH, effective balance 4,000, cap 4,000 |
| `0x01` target with 32 ETH, `0x01` source with 32 ETH | Target `02 40 00`, cap 64 | The same: the merge takes it above 32 |
| `make test fork=pq k=pq_fork` at the pin (no trial) | 38 failed, 1 skipped, 0 passed | not run |

### Draft behaviour against #230's eight changes for #5989

The "Draft at the pin" column describes the draft. The "Smallest diff" column refers to the recommendations below.

| # | #230 recommends | Draft at the pin | Matches? | Smallest diff | Blocking |
|---|---|---|---|---|---|
| A1 | Write a cap in bytes 1–2 only when it changes, store 2,048 as zero, and switch `0x01` to `0x02` only for a cap above 32 | `fork.md:222-225` switches every registered `0x01` to `0x02`. `fork.md:226-227` writes bytes 1–2 of every registered `0x02`. Both are unconditional (test: 63 of 63 credentials change). The inherited helper still asserts unchanged credentials (`helpers:260`) | No | R1 (`fork.md:222-227`) | **Yes** |
| A2 | Redraw the PTC of F and F+1 from the upgraded state | `fork.md:583-585` keeps Heze's window, cut to `PTC_SIZE_PQ`. `fork.md:52-53` and `specs/_features/pq/validator.md:212-213` say so (test: 65 of 128 seats held by validators exited at F) | No | R2 (after `fork.md:607`) | **Yes** |
| A3 | Finality filter: a `slot` field, a field-by-field target match, identical re-registrations as no-ops | `slot` is at `heze.md:171`. The filter is at `fork.md:178-190`, called at `fork.md:521`, and also drops consolidation rows. All are carried from `pq-orbit`. The target is matched on `pq_data` and `sweep_threshold` at `heze.md:766-772` and `fork.md:104-107`. An identical request rewrites `slot` (`heze.md:776-782`), so a retry after the finalized slot drops the row (port record, item 4) | Partly: no no-op | R3 (`heze.md:777`) | No |
| A4 | Raise a threshold below the **effective** balance to it. Merged targets use `floor(balance)`, up to 8,192. Zero or out of range keeps the stored cap | `fork.md:158-162` raises to `floor(balance)` when the threshold is more than one increment below the balance (test: cap 2,049). `fork.md:157` replaces zero or out-of-range thresholds with `heze.get_max_effective_balance`, which ignores bytes 1–2 (test: stored 4,096 becomes 2,048). Targets get `floor(balance)` at `fork.md:229-231`, then the minimum with the cap at `fork.md:232` | No | R4 (`fork.md:157-163`, `fork.md:228-231`) | No |
| A5 | Clear bytes 1–2 of unregistered `0x02` validators, and on any `0x01` → `0x02` switch after F | `fork.md:218` touches only registered validators. `compute_validators` copies credentials (`fork.md:325`). PQ inherits Electra's `switch_to_compounding_validator` (`specs/electra/beacon-chain.md:888-893`), which keeps bytes 1–11. **The draft delays the sweep rather than doing it at F.** `fork.md:232` clamps only validators registered for themselves, so an unregistered validator with effective balance 2,048 and stale cap 64 is not partially withdrawable at F. A later effective-balance update brings the two together (test: 2 ETH more, then 1,986 ETH become partially withdrawable before F + 16,384). #230's example, swept at F, assumes a clamp of every effective balance that the draft lacks (B7) | No | R5 (after `fork.md:232`; new `switch_to_compounding_validator` in `pq.md`) | No |
| A6 | Merge into the target's registration as it stands at F, key and threshold included | The draft applies an edge only on an exact match against the target's surviving self-registration: `fork.md:101-107` requires the same `pq_data` and `sweep_threshold`. A target that changed either after the source registered strands the source (test: source exits unregistered with 2,000 ETH). See also B3 | No | R6 (delete `fork.md:103-107`) | No |
| A7 | Add nine cases to #5989's case table | The table is in #5989's description, outside the branch. Its behaviour in each missing case is listed after this table | No | R7 (description only; no spec diff) | No |
| A8 | Tests | The drafts change no PQ test. The inherited helpers build `ValidatorPQRegistration` without `target_index` (`helpers:73`, and 5 more under `test/pq`), so it defaults to 0. Every row but validator 0's then reads as a consolidation into validator 0. `test_pq_fork_finalized_registrations.py:50` uses the removed `PQ_CONSOLIDATION_PREFIX` (test: 38 failed, 1 skipped, 0 passed) | No | R8 (`helpers:73-77` and the five other constructors; the prototype's fork tests) | No |

**The draft in A7's nine cases,** by reading the pin, with test checks where noted:

- **The target changes its key or threshold:** the source is unregistered (`fork.md:104-107`; tested).
- **A slashed target:** `slash_validator` calls `initiate_validator_exit`, which removes the target's own row
  (`heze.md:359`). The source is then unregistered (`fork.md:101-102`).
- **Written after finality:** dropped (`fork.md:188`), whether source or target. A dropped target strands its sources.
- **A target whose key is derived from its BLS key:** excluded from `registered` (`fork.md:95`, `fork.md:256`). The
  source is unregistered.
- **A pending target:** the merge is accepted, and the target's effective balance becomes `floor(balance)`
  (`fork.md:229-231`). The target stays pending. The port record shows a case with no active candidate left.
- **Partial withdrawals:** a merged source's pending partial withdrawals stay queued and lapse, since it has exited
  with zero balance (note, `fork.md:202-203`).
- **A pending EIP-7251 consolidation into an unregistered target:** the queue is carried as it is (`fork.md:569`).
  The target exits at F (`fork.md:313`).
- **Stale bytes:** kept (A5).
- **Cross-address merges:** accepted. Heze checks only the source's address (`heze.md:745-747`), and
  `get_consolidation_targets` (`fork.md:88-109`) checks none.

### Draft behaviour against the #5987 port record

| # | Port record recommends | Draft at the pin | Matches? | Smallest diff | Blocking |
|---|---|---|---|---|---|
| B1 | Check that active validators survive after filtering and merging | `fork.md:48-49` requires only "at least one validator whose registration is finalized". The draft applies a merge into any target registered for itself (`fork.md:101-108`), active or not, and nothing checks after the merges. Merging into inactive targets can leave no active candidate (port record; ethlabs-org/pq-orbit-swarm#247). The draft has no active-survivor gate | No | R9 (`fork.md:101-102`, `fork.md:48-49`) | No |
| B2 | Distinguish stale from cancelled requests in operator tools | Heze keeps consolidation rows into a changed target and does not act on them (`heze.md:717-722`). No field marks a row as stale | Not applicable (tooling) | None in the spec | No |
| B3 | Following a changed target relaxes the source's exact authorization, especially across withdrawal addresses | The draft keeps the exact authorization (`fork.md:104-107`) and does not follow the target | Yes | If R6 is adopted, adopt R10 with it | No |
| B4 | The cap stays in credential bytes 1–2 (decided) | `fork.md:71-80` writes them; `pq.md:1239-1251` reads them | Yes | None | No |
| B5 | Write only non-default values, with zero meaning the default. Keep credentials byte-identical at today's maximum or out of range. Switch `0x01` only for a cap above 32 | Same as A1 | No | R1 | **Yes** (as A1) |
| B6 | The threshold is the stored cap, with the floor at `MIN_ACTIVATION_BALANCE`. It replaces the merge's raise to 8,192. The deposit-chosen cap stays | Floor 32 at `pq.md:1235` and `pq.md:1247`. Threshold becomes the cap at `fork.md:152-156`. `settle_consolidation_target` is removed. A deposit-chosen cap is overwritten when the threshold is 0 or out of range (A4) | Partly | R4 | No |
| B7 | Settle every effective balance to its cap before `initialize_attesting_sets` and the proposer lookahead | `fork.md:232` caps every validator registered for itself, before `fork.md:601` and `fork.md:604-607`. Merged sources and unregistered validators exit at F (`fork.md:129`, `fork.md:313`), so every validator active at F is capped. Unregistered validators are not clamped, which is why A5's stale cap is swept later rather than at F | Partly: every validator active at F, not every validator | R16 (after R5) | No |
| B8 | Remove the fork's same-address and `0x02`-target checks | `fork.md:88-109` has neither; the checks of `81116d48b` are removed | Yes | None | No |
| B9 | Open choice: sweep the excess at F, or raise the cap to the effective balance | The draft raises (`fork.md:137-140`, `fork.md:158-162`), but against the balance. #230 resolved this as a raise to the effective balance (A4) | Partly | R4 | No |
| B10 | Heze: the source's address must match the target's | `heze.md:745-747` checks the source's address against the request only | No | R10 (after `heze.md:759`) | No |
| B11 | State the threshold's unit, range and the meaning of 0 | `heze.md:145-147`: "stores without validating". Only the fork defines them: ETH, [32, 8,192], and out of range, 0 included, keeps the current maximum (`fork.md:147-157`) | Partly | R11 (`heze.md:145-147`) | No |
| B12 | EIP-8483: no proof of possession when source ≠ target | `heze.md:703-707` says the contract checks one over the first 36 bytes, with no exception. #5987 removed `81116d48b`'s sentence exempting consolidations | No | R12 (`heze.md:707`), plus EIP-8483 (outside the branch) | No |
| B13 | Write the fork-time rules down in Heze | `heze.md:720-722` states the exact-match rule the draft applies | Yes, for the draft's rule; changes with R6 | With R6, reword `heze.md:720-722` | No |
| B14 | Redraw the PTC: more merge sources leave more empty seats | Same as A2 | No | R2 | **Yes** (as A2) |

### Draft behaviour against #230's other recommendations

| # | #230 recommends | Draft at the pin | Matches? | Smallest diff | Blocking |
|---|---|---|---|---|---|
| C1 | Heze: the target is `0x02` and active | `heze.md:765-772` checks only the target's own row | No | R13 (after `heze.md:759`) | No |
| C2 | Heze: no pending partial withdrawals on the source | `heze.md:760-763` checks pending consolidations only | No | R14 (after `heze.md:763`) | No |
| C3 | Heze: no threshold match on consolidations | Required at `heze.md:770` and `fork.md:106` | No | R15 (delete `heze.md:770`; the fork side is in R6) | No |
| C4 | EIP-8483 byte order and log; EIP-8148 stores its default as zero | The EIPs are outside the branch. `heze.md:155` has the threshold as SSZ `Uint16`. `pq.md:1233-1236` reads zero as 2,048; writing zero is R1 | Not applicable here | EIP text | No |
| C5 | The finality filter covers consolidations | `fork.md:183-189` filters every row | Yes | None | No |
| C6 | The target holds a finalized self-registration with a key not derived from its BLS key; merges take one hop | `fork.md:93-102`, `fork.md:251-257` | Yes | None | No |
| C7 | Deposits stay on the source, the source's partial withdrawals lapse, and the EIP-7251 queue is carried | Note at `fork.md:201-203`; `fork.md:569` | Yes | None | No |
| C8 | Option: settle the EIP-7251 queue at F | Not adopted; the queue is carried (`fork.md:569`) | Not applicable (option) | `settle_pending_consolidations` from the second design | No |

## What it means for the spec

**Recommendations, not in the draft.** Each diff is against the pin and names the draft lines it changes. The trial
run tested R1, R2, R4, R5 (without the `switch_to_compounding_validator` part) and R6, together, with the temporary
tests above. The others are not run.

**R1 (A1, B5; blocking): write a cap only when it changes.** Change `fork.md:222-227`. `get_max_effective_balance`
here is PQ's (`pq.md:1239`), which reads bytes 1–2. Reword the intro at `fork.md:41-44` to match.

```diff
-        if heze.has_eth1_withdrawal_credential(validator):
+        if (
+            heze.has_eth1_withdrawal_credential(validator)
+            and max_effective_balance > MIN_ACTIVATION_BALANCE
+        ):
             validator.withdrawal_credentials = Bytes32(
                 COMPOUNDING_WITHDRAWAL_PREFIX + validator.withdrawal_credentials[1:]
             )
-        if heze.has_compounding_withdrawal_credential(validator):
-            set_max_effective_balance(validator, max_effective_balance)
+        if (
+            heze.has_compounding_withdrawal_credential(validator)
+            and get_max_effective_balance(validator) != max_effective_balance
+        ):
+            if max_effective_balance == MAX_EFFECTIVE_BALANCE_ELECTRA:
+                set_max_effective_balance(validator, Gwei(0))
+            else:
+                set_max_effective_balance(validator, max_effective_balance)
```

**R2 (A2, B14; blocking): redraw the PTC of F and F+1.** Insert after `fork.md:607`. This is the first design's
`763ce29bd`. Reword `fork.md:52-53` and `specs/_features/pq/validator.md:212-213`: the window keeps the epoch before
the upgrade and redraws the upgrade epoch and the next.

```diff
     post.proposer_lookahead = ProposerLookahead(data=lookahead)
+
+    # [New in PQ]
+    # Redraw the PTC of the upgrade epoch and the next from the upgraded state
+    for offset in range(SLOTS_PER_EPOCH, len(post.ptc_window)):
+        slot = Slot(compute_start_slot_at_epoch(epoch) + offset - SLOTS_PER_EPOCH)
+        post.ptc_window[offset] = compute_ptc(post, slot)
```

**R3 (A3): make an identical re-registration a no-op.** Change `heze.md:777`.

```diff
         if registration.validator_index == source_index:
+            if (
+                registration.target_index == target_index
+                and registration.pq_data == request.pq_data
+                and registration.sweep_threshold == request.sweep_threshold
+            ):
+                return
             registration.target_index = target_index
```

**R4 (A4, B6, B9): raise to the effective balance, and keep the stored cap for zero.** Change `fork.md:157-163`.
Move `fork.md:228-231` above `fork.md:221`, capped at `MAX_EFFECTIVE_BALANCE_PQ`. Reword `fork.md:137-140` and
`fork.md:147-149`.

```diff
-        max_effective_balance = heze.get_max_effective_balance(pre.validators[index])
-    balance = pre.balances[index]
-    if max_effective_balance + EFFECTIVE_BALANCE_INCREMENT < balance:
-        max_effective_balance = min(
-            balance - balance % EFFECTIVE_BALANCE_INCREMENT, MAX_EFFECTIVE_BALANCE_PQ
-        )
-    return max_effective_balance
+        max_effective_balance = get_max_effective_balance(pre.validators[index])
+    return max(max_effective_balance, pre.validators[index].effective_balance)
```

```diff
         validator = pre.validators[index]
+        # A target counts its consolidated balance at once
+        if index in targets:
+            balance = pre.balances[index]
+            validator.effective_balance = min(
+                balance - balance % EFFECTIVE_BALANCE_INCREMENT, MAX_EFFECTIVE_BALANCE_PQ
+            )
         max_effective_balance = get_upgrade_max_effective_balance(pre, registration)
 ...
-        # A target counts its consolidated balance at once
-        if index in targets:
-            balance = pre.balances[index]
-            validator.effective_balance = balance - balance % EFFECTIVE_BALANCE_INCREMENT
         validator.effective_balance = min(validator.effective_balance, max_effective_balance)
```

**R5 (A5): clear stale bytes 1–2.** Append after `fork.md:232`, and add a `[Modified in PQ]`
`switch_to_compounding_validator` to `pq.md`.

```diff
         validator.effective_balance = min(validator.effective_balance, max_effective_balance)
+
+    registered = {registration.validator_index for registration in get_validator_pq_registrations(pre)}
+    for index, validator in enumerate(pre.validators):
+        if ValidatorIndex(index) in registered:
+            continue
+        if heze.has_compounding_withdrawal_credential(validator):
+            set_max_effective_balance(validator, Gwei(0))
```

```python
def switch_to_compounding_validator(state: BeaconState, index: ValidatorIndex) -> None:
    validator = state.validators[index]
    validator.withdrawal_credentials = Bytes32(
        # [Modified in PQ]
        COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00\x00" + validator.withdrawal_credentials[3:]
    )
    queue_excess_active_balance(state, index)
```

**R6 (A6): follow the target as it stands at F.** Delete `fork.md:103-107`. `registered` can then be a set. Reword
`fork.md:89-91`, `fork.md:197-199` and `heze.md:720-722` (B13). Adopt R10 with it (B3).

```diff
         if registration.target_index not in registered:
             continue
-        target_registration = registered[registration.target_index]
-        if target_registration.pq_data != registration.pq_data:
-            continue
-        if target_registration.sweep_threshold != registration.sweep_threshold:
-            continue
         target_of[registration.validator_index] = registration.target_index
```

**R7 (A7): extend #5989's case table.** Add the nine cases above to its description. No spec diff.

**R8 (A8): make the inherited tests work, then add fork tests.**

- In `register_xmss_pubkeys` (`helpers:73-77`), pass `target_index=index`. Do the same in the five other
  `ValidatorPQRegistration` constructors under `test/pq`.
- Replace the `PQ_CONSOLIDATION_PREFIX` tests with the first design's fork tests (`work/pq-5987-fork-design` at
  `763ce29bd`, `test_pq_fork_merge.py`), adapted to `slot`.
- Not run here.

**R9 (B1): apply a merge only into an active survivor.** Insert after `fork.md:102`. An inactive target's sources
are then unregistered, as for any other target that does not qualify. Change `fork.md:48-49` to: "The upgrade needs at
least one validator that is active at the upgrade epoch and registered for itself after the finality filter and the
consolidations." Add a fork test that merges into an inactive target.

```diff
        if registration.target_index not in registered:
            continue
+        target_validator = pre.validators[registration.target_index]
+        if not heze.is_active_validator(target_validator, heze.get_current_epoch(pre)):
+            continue
```

**R10 (B3, B10): same withdrawal address in Heze.** Insert after `heze.md:759`.

```diff
     else:
+        # Verify the target has the source's withdrawal address
+        if state.validators[target_index].withdrawal_credentials[12:] != request.source_address:
+            return
```

**R11 (B11): define the threshold in Heze.** Change `heze.md:145-147` to: "`sweep_threshold` is a custom sweep
threshold in ETH, which this specification stores without validating. The fork that migrates to post-quantum
signatures applies a value in [32, 8,192]. A value outside it, zero included, keeps the validator's maximum effective
balance."

**R12 (B12): no proof of possession for a consolidation.** After `heze.md:707`, add: "A consolidation repeats the PQ
data of its target, so the predeploy contract does not check a proof of possession for it." Make the same change in
EIP-8483.

**R13 (C1): a `0x02`, active target.** Insert after `heze.md:759`.

```diff
+        target_validator = state.validators[target_index]
+        if not has_compounding_withdrawal_credential(target_validator):
+            return
+        if not is_active_validator(target_validator, get_current_epoch(state)):
+            return
```

**R14 (C2): no pending partial withdrawals on the source.** Insert after `heze.md:763`.

```diff
+        if get_pending_balance_to_withdraw(state, source_index) > 0:
+            return
```

**R15 (C3): no threshold match on consolidations.** Delete `heze.md:770`
(`and registration.sweep_threshold == request.sweep_threshold`). The fork side is R6.

**R16 (B7, A5): clamp every effective balance to its cap.** Append after R5's loop, at the end of
`process_validator_pq_registrations` (after `fork.md:232`). It must follow R5. Without R5, it turns the draft's
delayed stale-byte sweep into #230's immediate one: an unregistered validator with a stale cap of 64 would be clamped
to 64 at F.

```diff
+    for validator in pre.validators:
+        validator.effective_balance = min(
+            validator.effective_balance, get_max_effective_balance(validator)
+        )
```

## Open questions

- **The inherited PQ tests.** The default `target_index` of 0 in the inherited helpers (A8) affects every PQ test
  that registers through `register_xmss_pubkeys`, in eight files. Only the fork tests (`k=pq_fork`) were run here.
  Whether the lead wants that in a finding of its own, or fixed with the draft's tests, is open.
- **Untested recommendations.** R3, R7 to R16, and the `switch_to_compounding_validator` part of R5 were not run.
  `make lint` was not run on any of them.
- **Mainnet scale.** The PTC and stranding numbers above are from a 64-validator minimal state. #230's "36 of 64 slots
  lose the majority" was not re-derived.
