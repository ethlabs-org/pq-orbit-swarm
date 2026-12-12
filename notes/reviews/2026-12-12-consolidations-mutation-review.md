---
kind: review
title: Mutation review of the pq-orbit-consolidations tests at 50179bbb9 finds that the suites kill 45 of 60 mutants on both presets and 4 more on minimal only; the 10 non-equivalent survivors (threshold bounds, the one-increment slack, the lookup over all entries, the XMSS-only match, target rounding, a stale-entry match, the switch-to-compounding order) and the 4 minimal-only kills die on both presets to 7 proposed fork tests and 4 proposed Heze tests; one mutant is equivalent; at 05eaf56ec the PQ helpers' missing target_index hid all but 3 of 34 fork-side mutants
status: changes-requested
authors: kevaundray:t249
model: Claude Opus 5.5, Anthropic
subject: ethlabs-org/consensus-specs pq-orbit-consolidations@50179bbb971ab0f6ccce2b183d5e5ce2b137d584 (spec as at 05eaf56ecde3e42010e1331a101acd3481f97f50)
task: #249
spec: ethlabs-org/consensus-specs@50179bbb971ab0f6ccce2b183d5e5ce2b137d584
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, pq-orbit-consolidations@05eaf56ecde3e42010e1331a101acd3481f97f50, pq-orbit-consolidations@50179bbb971ab0f6ccce2b183d5e5ce2b137d584, notes/analysis/2026-12-11-consolidations-draft-vs-recommendations.md, notes/analysis/2026-12-11-consolidation-proofs.md, notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/analysis/2026-12-11-registration-consolidations-fork-design.md, notes/findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md
updated: 2026-12-12
---

## Verdict

changes-requested, for the tests only. No spec change is asked for, and no finding is filed.

The pin is `pq-orbit-consolidations` at `50179bbb9`. The lead re-pinned this issue there. Its spec is byte-identical to
`05eaf56ec` (`git diff 05eaf56ec 50179bbb9 -- specs/` is empty); `50179bbb9` only adapts the tests.

- **At 50179bbb9:** the Heze and PQ suites kill 45 of 60 mutants of the draft's new or changed checks on both
  presets, and 4 more (C01–C04) on minimal only. 11 survive on both presets; one of them, H21, is equivalent.
- **The survivors:** ten non-equivalent mutants survive on both presets. Every one dies to a proposed test below, on
  both presets, and every proposed test passes unmutated on both presets.
- **The four Heze consolidation-request mutants:** C01–C04 die only on minimal. The tests that kill them are
  minimal-only, because the mainnet test state has no consolidation churn. The proposed tests kill them on mainnet too.
- **Rating the survivors** against the accepted baseline (SWARM.md): if a client shipped any of them, its state would
  diverge from the others at Heze or at the upgrade, so it would split. Beyond that, only F01 is rated above low. It
  can move a source's balance to a validator the source never named. The others change sweep timing of the owner's own funds by
  at most one increment, or cost a request, or match outcomes the owner can already choose.
- **At 05eaf56ec** (the first pin): 62 PQ tests fail on minimal before any mutation (58 in the mainnet PQ run, 54 of them under `test/pq/`). They are the
  helpers' missing `target_index`, which #248 found, and a stale `PQ_CONSOLIDATION_PREFIX` test. A failure that
  already happens unmutated is not counted as a kill. On that basis, the PQ suite there killed only F02, R04 and B03
  of the 34 fork-side mutants, on both presets. The proposed fork tests, run there too, killed all 34 on minimal.

## Checked

### What changed, and what was mutated

`git diff 81116d48b 05eaf56ec -- specs/` touches three files. Line numbers are at the pin:

- `heze.md` is `specs/heze/beacon-chain.md`;
- `fork.md` is `specs/_features/pq/fork.md`;
- `pq.md` is `specs/_features/pq/beacon-chain.md`.

The draft behaviour, check by check (each row's mutants in brackets):

- **Source = target dispatch** (`heze.md:749`): a request whose source and target are the same validator is a plain
  registration, checked for a unique first 36 bytes. The check skips the source's own entry (`:752-753`) and every
  consolidation entry (`:754-756`), and compares 36 bytes (`:757`). [H01–H05, H09, H21]
- **Consolidation request** (source ≠ target, `heze.md:759-773`): it is ignored if the source is the target of a
  pending EIP-7251 consolidation (`:760-763`). It is also ignored unless the target holds a registration *for itself*
  (`:767-768`) with the same 72 bytes of `pq_data` (`:769`) and the same `sweep_threshold` (`:770`). [H06–H08,
  H10–H14]
- **Overwrite and append** (`heze.md:775-792`): the source's single entry is overwritten whole: target, data,
  threshold and slot (`:778-781`). A first request appends one (`:784-792`). Unknown pubkeys are ignored
  (`:729-732`). The source checks read the source (`:735-747`). [H15–H20]
- **Target self-registration check on EIP-7251** (`heze.md:680-687`): Heze's modified `process_consolidation_request`
  ignores a consolidation into a validator that registered a PQ consolidation into another validator. It does this
  after the switch-to-compounding path (`:621-626`). [C01–C05]
- **Merge selection** (`get_consolidation_targets`, `fork.md:88-109`): the lookup holds only self-registrations
  without a legacy-derived key (`:93-96`), and self-registrations are skipped as sources (`:99-100`). It needs the
  target in the lookup (`:101-103`), equal `pq_data` (`:104-105`) and an equal threshold (`:106-107`). It maps source
  to target (`:108`). `get_validator_pq_registrations` keeps only `target_index == validator_index` (`fork.md:255`).
  [F01–F07, G01]
- **Threshold bounds and raise** (`get_upgrade_max_effective_balance`, `fork.md:143-163`): a threshold outside
  `[MIN_ACTIVATION_BALANCE, MAX_EFFECTIVE_BALANCE_PQ]` (`:153-156`) falls back to Heze's maximum for the validator's
  credentials (`:157`). It is raised to `floor(balance)`, capped at 8,192 (`:160-162`), when it is more than one
  increment below the balance (`:158-159`). [M01–M10]
- **Merge, then settle** (`process_validator_pq_registrations`, `fork.md:206-232`): consolidations are applied first
  (`:212-214`), then maxima are computed from post-merge balances (`:221`). `0x01` registrants become `0x02`
  (`:222-225`) and the maximum is written to bytes 1–2 (`:226-227`). Targets (`:217`) take `floor(balance)` as their
  effective balance (`:229-231`), then every registrant is capped at its maximum (`:232`). [P01–P09]
- **Finality filter** (`remove_unfinalized_registrations`, `fork.md:188`): every entry written after the finalized
  slot is dropped, consolidations included. It runs before the merge (`upgrade_to_pq`, `fork.md:521-523`). [R01–R04]
- **Stored maximum range** (`get_max_effective_balance`, `pq.md:1247`): `[32, 8192]` ETH, previously
  `[2048, 8192]`. [B01–B03]

The draft's test changes:

- **At 05eaf56ec:** 36 test functions added and 15 removed, all under `test/heze/` (registration requests, EIP-7251
  consolidation and withdrawal requests, parent payloads, sanity). No PQ test or helper changed.
- **At 50179bbb9:** `target_index` was added to `register_xmss_pubkeys`. `run_fork_test` was taught the credential
  rewrite. `test_pq_fork_merge.py` was rewritten for the new entry format: merges, dropped consolidations, sweep
  thresholds, a deposit to a merged source. `test_max_effective_balance.py` now expects the `[32, 8192]` range.

### Method

- **One mutant at a time.** Each mutant is a single text replacement in the spec markdown under `specs/`. The build
  regenerates pyspec from it. It ran in a consensus-specs worktree detached at the pin, which was reverted with
  `git checkout -- .` after every run. Nothing was committed or pushed to consensus-specs.
- **Heze-side mutants** (H, C) ran with `make test fork=heze`, which also runs the Heze→PQ fork tests.
- **Fork-side mutants** (F, G, M, P, R, B) ran with `make test fork=pq`.
- **Presets:** minimal ran the whole fork suite. Mainnet was narrowed with
  `k="registration or consolidation or execution_payload or withdrawal or fork or transition or upgrade or effective_balance"`.
  That selects every file that calls a changed function: requests, parent payloads, withdrawals, fork, transition,
  fork-choice and FCR upgrade tests, and effective-balance updates.
- **Killed** means at least one test fails that passes unmutated on the same preset. A test that fails unmutated is
  not counted.
- **The proposed tests** were copied into a second worktree at the pin. They ran unmutated, then against every
  survivor, on both presets, with `k=consolidation_registrations` (PQ) or `k=consolidation_kills` (Heze), and were
  removed afterwards.
- **Compute:** a 172-core machine with `pytest -n logical`.
- **Redone runs:** some runs from one parallel workspace fell in a window when that workspace was being cleaned. They
  were rerun: M01–M10 and P01 on minimal. They were not counted from the window. Every full-suite run kept was checked
  to have run the whole suite (3,046 tests per run).

### Baseline (unmutated)

| Run | 05eaf56ec | 50179bbb9 |
|---|---|---|
| `make test fork=pq` minimal | 62 failed, 1,293 passed, 1,690 skipped | 0 failed, 1,356 passed, 1,690 skipped |
| `make test fork=pq preset=mainnet` | 58 failed, 1,170 passed, 1,817 skipped | 5 failed, 1,224 passed, 1,817 skipped |
| `make test fork=heze` minimal | 49 failed, 1,508 passed, 1,488 skipped | 0 failed, 1,558 passed, 1,488 skipped |
| `make test fork=heze preset=mainnet` | 43 failed, 1,373 passed, 1,629 skipped | 0 failed, 1,417 passed, 1,629 skipped |

**At 05eaf56ec**, every failure on minimal is in `test/pq/`: the fork, transition, fork-choice and FCR upgrade tests
and the parent-payload tests. They build registrations without `target_index`, which defaults to 0, so every entry but
validator 0's reads as a consolidation into validator 0. `test_pq_fork_finalized_registrations.py` and
`test_pq_fork_merge.py` also use the removed `PQ_CONSOLIDATION_PREFIX`. One more PQ failure,
`test_max_effective_balance_from_credentials`, still expects the old `[2048, 8192]` range, so B01 makes it pass. This is #248's
row A8, here measured over the whole suite.

**At 50179bbb9**, minimal is clean on both forks. The five mainnet failures of the PQ run fail on
05eaf56ec too, and none touches a changed function: `altair/.../test_validator.py::test_is_sync_committee_aggregator`, `gloas/.../test_churn_limits.py::test_compute_weak_subjectivity_period_weighted_delta`, `phase0/sanity/test_blocks.py::test_full_random_operations_1` and `_3`, and `pq/sanity/test_blocks.py::test_outside_attesting_set_proposes_blocks`.

### Results

Columns: the draft's suites at 50179bbb9 on minimal and mainnet; the same at 05eaf56ec on minimal (where the broken
baseline hides kills); and the proposed tests below on minimal and mainnet, run only for mutants that survive or that
the suites kill on one preset alone. "killed" in a suite column names no test that already failed unmutated.

| ID | Function, line at the pin | Mutation | 50179bbb9 minimal | 50179bbb9 mainnet | 05eaf56ec minimal | Proposed tests, minimal | Proposed tests, mainnet |
|---|---|---|---|---|---|---|---|
| H01 | `process_validator_pq_registration_request`, `heze.md:749` | dispatch inverted: source = target takes the consolidation branch and vice versa | killed | killed | killed | not needed | not needed |
| H02 | `process_validator_pq_registration_request`, `heze.md:749` | dispatch dropped: every request takes the plain-registration branch | killed | killed | killed | not needed | not needed |
| H03 | `process_validator_pq_registration_request`, `heze.md:754-756` | uniqueness check no longer skips consolidation entries | killed | killed | killed | not needed | not needed |
| H04 | `process_validator_pq_registration_request`, `heze.md:752-753` | uniqueness check no longer skips the source's own entry | killed | killed | killed | not needed | not needed |
| H05 | `process_validator_pq_registration_request`, `heze.md:757` | uniqueness compares all 72 bytes instead of the first 36 | killed | killed | killed | not needed | not needed |
| H06 | `process_validator_pq_registration_request`, `heze.md:762` | pending-consolidation check reads source_index of the pending entry | killed | killed | killed | not needed | not needed |
| H07 | `process_validator_pq_registration_request`, `heze.md:762` | pending-consolidation check compares against the request's target | killed | killed | killed | not needed | not needed |
| H08 | `process_validator_pq_registration_request`, `heze.md:760-763` | pending-consolidation check dropped | killed | killed | killed | not needed | not needed |
| H09 | `process_validator_pq_registration_request`, `heze.md:749, 760-763` | pending-consolidation check also applied to plain registrations | killed | killed | killed | not needed | not needed |
| H10 | `process_validator_pq_registration_request`, `heze.md:768` | target match no longer requires the target's entry to be a self-registration | killed | killed | killed | not needed | not needed |
| H11 | `process_validator_pq_registration_request`, `heze.md:769` | target match ignores PQ data | killed | killed | killed | not needed | not needed |
| H12 | `process_validator_pq_registration_request`, `heze.md:769` | target match compares only the first 36 bytes of PQ data | killed | killed | killed | not needed | not needed |
| H13 | `process_validator_pq_registration_request`, `heze.md:770` | target match ignores the sweep threshold | killed | killed | killed | not needed | not needed |
| H14 | `process_validator_pq_registration_request`, `heze.md:767-768` | target match accepts any entry naming the target (e.g. another consolidation into it) | survived | survived | survived | killed | killed |
| H15 | `process_validator_pq_registration_request`, `heze.md:778` | overwrite keeps the old target_index | killed | killed | killed | not needed | not needed |
| H16 | `process_validator_pq_registration_request`, `heze.md:780` | overwrite keeps the old sweep_threshold | killed | killed | killed | not needed | not needed |
| H17 | `process_validator_pq_registration_request`, `heze.md:787` | new entry stores target_index = source_index | killed | killed | killed | not needed | not needed |
| H18 | `process_validator_pq_registration_request`, `heze.md:781` | overwrite keeps the old slot | killed | killed | killed | not needed | not needed |
| H19 | `process_validator_pq_registration_request`, `heze.md:735` | source checks (exit, credentials, address) read the target validator | killed | killed | killed | not needed | not needed |
| H20 | `process_validator_pq_registration_request`, `heze.md:731-734` | unknown target falls back to source (plain registration) instead of ignoring | killed | killed | killed | not needed | not needed |
| H21 | `process_validator_pq_registration_request`, `heze.md:749` | adds a target-not-exited check (stricter; expected equivalent) | survived | survived | survived | survived (equivalent) | survived (equivalent) |
| C01 | `process_consolidation_request`, `heze.md:680-687` | EL consolidation: target-registered-consolidation check dropped | killed | survived | killed | killed | killed |
| C02 | `process_consolidation_request`, `heze.md:684-685` | EL consolidation: check reads the source's registration | killed | survived | killed | killed | killed |
| C03 | `process_consolidation_request`, `heze.md:684-685` | EL consolidation: ignored if target has any registration | killed | survived | killed | killed | killed |
| C04 | `process_consolidation_request`, `heze.md:684-685` | EL consolidation: ignored if someone registered a consolidation into the target | killed | survived | killed | killed | killed |
| C05 | `process_consolidation_request`, `heze.md:621-626, 680-687` | EL consolidation: check moved before the switch-to-compounding path | survived | survived | survived | killed | killed |
| F01 | `get_consolidation_targets`, `fork.md:93-96` | target lookup over all entries (consolidations and legacy-key entries count as targets) | survived | survived | survived | killed | killed |
| F02 | `get_consolidation_targets`, `fork.md:99-100` | self-registrations not skipped (source = target treated as consolidation) | killed | killed | killed | not needed | not needed |
| F03 | `get_consolidation_targets`, `fork.md:104-105` | merge ignores PQ data | killed | killed | survived | not needed | not needed |
| F04 | `get_consolidation_targets`, `fork.md:106-107` | merge ignores sweep threshold | killed | killed | survived | not needed | not needed |
| F05 | `get_consolidation_targets`, `fork.md:104` | merge compares only the XMSS key bytes | survived | survived | survived | killed | killed |
| F06 | `get_consolidation_targets`, `fork.md:108` | source and target swapped | killed | killed | survived | not needed | not needed |
| F07 | `get_consolidation_targets`, `fork.md:101-103` | target lookup keyed by the source index | killed | killed | survived | not needed | not needed |
| G01 | `get_validator_pq_registrations`, `fork.md:255` | consolidation entries counted as registrations for themselves | killed | killed | survived | not needed | not needed |
| M01 | `get_upgrade_max_effective_balance`, `fork.md:154` | threshold lower bound exclusive (32 ETH treated as out of range) | survived | survived | survived | killed | killed |
| M02 | `get_upgrade_max_effective_balance`, `fork.md:155` | threshold upper bound exclusive (8192 ETH treated as out of range) | survived | survived | survived | killed | killed |
| M03 | `get_upgrade_max_effective_balance`, `fork.md:154` | threshold lower bound at 2048 (pre-draft range) | survived | survived | survived | killed | killed |
| M04 | `get_upgrade_max_effective_balance`, `fork.md:157` | out-of-range threshold falls back to 2048 regardless of credentials | killed | killed | survived | not needed | not needed |
| M05 | `get_upgrade_max_effective_balance`, `fork.md:157` | out-of-range threshold falls back to 32 regardless of credentials | killed | killed | survived | not needed | not needed |
| M06 | `get_upgrade_max_effective_balance`, `fork.md:159` | raise whenever balance exceeds the threshold (no one-increment slack) | survived | survived | survived | killed | killed |
| M07 | `get_upgrade_max_effective_balance`, `fork.md:159` | raise at exactly one increment of slack | survived | survived | survived | killed | killed |
| M08 | `get_upgrade_max_effective_balance`, `fork.md:160-162` | raised threshold not capped at MAX_EFFECTIVE_BALANCE_PQ | killed | killed | survived | killed | killed |
| M09 | `get_upgrade_max_effective_balance`, `fork.md:158` | raise reads effective balance instead of balance | killed | killed | survived | not needed | not needed |
| M10 | `get_upgrade_max_effective_balance`, `fork.md:159-162` | no raise to the balance | killed | killed | survived | not needed | not needed |
| P01 | `process_validator_pq_registrations`, `fork.md:212-221` | maximum effective balances computed before the merge | killed | killed | survived | not needed | not needed |
| P02 | `process_validator_pq_registrations`, `fork.md:222-225` | 0x01 registrants not switched to compounding | killed | killed | survived | not needed | not needed |
| P03 | `process_validator_pq_registrations`, `fork.md:221-225` | credential switch before the maximum is computed (0x01 fallback becomes 2048) | killed | killed | survived | not needed | not needed |
| P04 | `process_validator_pq_registrations`, `fork.md:229-231` | targets keep their pre-merge effective balance | killed | killed | survived | not needed | not needed |
| P05 | `process_validator_pq_registrations`, `fork.md:231` | target effective balance not rounded down to an increment | survived | survived | survived | killed | killed |
| P06 | `process_validator_pq_registrations`, `fork.md:232` | effective balance not capped at the new maximum | killed | killed | survived | not needed | not needed |
| P07 | `process_validator_pq_registrations`, `fork.md:217` | sources instead of targets get the effective-balance raise | killed | killed | survived | not needed | not needed |
| P08 | `process_validator_pq_registrations`, `fork.md:226-227` | maximum not written into the credentials | killed | killed | survived | not needed | not needed |
| P09 | `process_validator_pq_registrations`, `fork.md:232` | effective balance set to the maximum instead of capped by it | killed | killed | survived | not needed | not needed |
| R01 | `remove_unfinalized_registrations`, `fork.md:188` | finality filter skips consolidation entries | killed | killed | survived | not needed | not needed |
| R02 | `remove_unfinalized_registrations`, `fork.md:188` | finality filter applies only to consolidation entries | killed | killed | survived | not needed | not needed |
| R03 | `upgrade_to_pq`, `fork.md:521-523` | finality filter applied after the merge | killed | killed | survived | not needed | not needed |
| R04 | `remove_unfinalized_registrations`, `fork.md:188` | finality filter strict (an entry at the finalized slot dropped) | killed | killed | killed | not needed | not needed |
| B01 | `get_max_effective_balance`, `pq.md:1247` | stored maximum range back to [2048, 8192] | killed | killed | survived | not needed | not needed |
| B02 | `get_max_effective_balance`, `pq.md:1247` | stored maximum lower bound exclusive | killed | killed | survived | not needed | not needed |
| B03 | `get_max_effective_balance`, `pq.md:1247` | stored maximum upper bound exclusive | killed | killed | killed | not needed | not needed |

**Which draft tests kill what at 50179bbb9.**

- The Heze request mutants H01–H20 die to `test_process_validator_pq_registration_request.py` and the parent-payload
  and EIP-7251 request tests, on both presets. Exceptions: H14 and H21.
- C01–C04 die on minimal to `test_process_consolidation_request__target_registered_pq_consolidation`,
  `__removes_source_pq_consolidation` and `__removes_source_pq_registration`. All three are minimal-only
  (`test_process_consolidation_request.py:93,138,184`, and `:32`).
- Fork-side mutants die mainly to `test_pq_fork_merge.py` (rewritten in 50179bbb9), `run_fork_test`'s credential
  check, and the transition and fork-choice upgrade tests. F02 and R04 are also killed by the transition, fork-choice
  and FCR upgrade tests.

### Survivors and their killing tests

Each survivor below with a proposed test was run against that test on both presets: killed on both. All proposed tests
pass unmutated on both presets (PQ: 7 passed; Heze: 4 passed).

- **H14** (`heze.md:767-768`, a target match that accepts any entry naming the target): a stale consolidation into
  the target can stand in for the target's own registration. Killed by
  `test_process_validator_pq_registration_request__consolidation_matches_stale_consolidation`.
- **H21** (adds "target not exited" to the consolidation branch): **equivalent**. Every exit at Heze goes through
  `initiate_validator_exit` or `initiate_validator_consolidation`, and both remove the exiting validator's
  registration (`heze.md:342-359`, `:365-384`). So a target with `exit_epoch != FAR_FUTURE_EPOCH` has no
  self-registration, and `:767-768` already rejects it. No test can kill it.
- **C05** (the EIP-7251 target check moved before the switch-to-compounding path): blocks a switch for a validator
  that registered a PQ consolidation. Killed by
  `test_process_consolidation_request__switch_to_compounding_with_pq_consolidation`.
- **C01–C04 on mainnet** (the target self-registration check on EIP-7251 requests): their killing tests are
  minimal-only. Killed on both presets by `test_process_consolidation_request__target_pq_consolidation_any_preset`
  (C01, C02, C04) and `__target_with_pq_consolidations_into_it` (C03, C04). Both raise the consolidation churn above
  the minimum before the request.
- **F01** (`fork.md:93-96`, the lookup built over every entry): a consolidation into a validator that has itself
  registered a consolidation, with the same PQ data, is applied: two hops. Killed by
  `test_fork_consolidation_into_consolidating_validator_not_applied`.
- **F05** (`fork.md:104`, only the XMSS key compared): a consolidation whose target changed only its VRF root is
  applied. Killed by `test_fork_consolidation_needs_matching_pq_data_and_threshold`.
- **M01, M02, M03** (`fork.md:154-155`, the threshold bounds): 32 or 8,192 treated as out of range, or the lower bound
  at 2,048. Killed by `test_fork_registration_sweep_thresholds`. M01 and M03 are also killed by
  `test_fork_consolidation_raises_target_threshold_to_merged_balance`.
- **M06, M07** (`fork.md:159`, the one-increment slack): the raise fires at no slack, or at exactly one increment.
  Killed by `test_fork_registration_sweep_thresholds`, case "33 ETH against a threshold of 32 is not raised".
- **P05** (`fork.md:231`, a target's effective balance not rounded down): killed by
  `test_fork_consolidation_merges_into_matching_target`, a 64.5 ETH merge.

**Proposed PQ fork tests** (`tests/core/pyspec/eth_consensus_specs/test/pq/fork/test_pq_fork_consolidation_registrations.py`;
not pushed to consensus-specs):

```python
from eth_consensus_specs.test.context import (
    spec_test,
    with_phases,
    with_state,
)
from eth_consensus_specs.test.helpers.constants import HEZE, PQ
from eth_consensus_specs.test.helpers.keys import get_vrf_root, xmss_pubkeys
from eth_consensus_specs.test.helpers.pq.fork import (
    get_registration_pq_data,
    PQ_FORK_TEST_META_TAGS,
)
from eth_consensus_specs.test.helpers.state import next_epoch
from eth_consensus_specs.test.utils import with_meta_tags

ADDRESS = b"\x22" * 20
ETH = 10**9


def pq_data_of(index):
    return get_registration_pq_data(xmss_pubkeys[index], get_vrf_root(index))


def set_compounding(spec, state, index):
    state.validators[index].withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + ADDRESS
    )


def set_eth1(spec, state, index):
    state.validators[index].withdrawal_credentials = (
        spec.ETH1_ADDRESS_WITHDRAWAL_PREFIX + b"\x00" * 11 + ADDRESS
    )


def set_balance(state, index, gwei, effective_gwei=None):
    state.balances[index] = gwei
    state.validators[index].effective_balance = gwei if effective_gwei is None else effective_gwei


def register(spec, state, index, target=None, sweep_threshold=0, pq_data=None, slot=0):
    """
    Write the registration of ``index``: for itself, or a consolidation into
    ``target`` that repeats the PQ data of ``target`` unless ``pq_data`` is given.
    """
    if target is None:
        target = index
    if pq_data is None:
        pq_data = pq_data_of(target)
    state.validator_pq_registrations.append(
        spec.ValidatorPQRegistration(
            validator_index=index,
            target_index=target,
            pq_data=pq_data,
            sweep_threshold=sweep_threshold,
            slot=slot,
        )
    )


def prepare(spec, state, skip=()):
    """
    Give every validator compounding credentials and register every validator
    not in ``skip`` for itself.
    """
    for index in range(len(state.validators)):
        set_compounding(spec, state, index)
    for index in range(len(state.validators)):
        if index not in skip:
            register(spec, state, index)


def stored_cap(validator):
    return int.from_bytes(bytes(validator.withdrawal_credentials[1:3]), "little")


def run_upgrade(post_spec, state):
    yield "pre", state
    post_state = post_spec.upgrade_to_pq(state.copy())
    yield "post", post_state
    return post_state


def assert_merged(post_spec, pre_state, post_state, source):
    epoch = post_state.fork.epoch
    validator = post_state.validators[source]
    assert post_state.balances[source] == 0
    assert validator.effective_balance == 0
    assert validator.exit_epoch == validator.withdrawable_epoch == epoch
    assert validator.pubkey == post_spec.compute_legacy_xmss_pubkey(
        pre_state.validators[source].pubkey
    )


def assert_not_merged(post_spec, pre_state, post_state, source):
    """``source`` keeps its balance and is exited as unregistered."""
    epoch = post_state.fork.epoch
    validator = post_state.validators[source]
    assert post_state.balances[source] == pre_state.balances[source]
    assert validator.exit_epoch == epoch
    assert validator.pubkey == post_spec.compute_legacy_xmss_pubkey(
        pre_state.validators[source].pubkey
    )


@with_phases(phases=[HEZE], other_phases=[PQ])
@spec_test
@with_state
@with_meta_tags(PQ_FORK_TEST_META_TAGS)
def test_fork_consolidation_merges_into_matching_target(spec, phases, state):
    # 1 consolidates into 0 with 0's PQ data and threshold, 128 ETH
    prepare(spec, state, skip=(0, 1))
    register(spec, state, 0, sweep_threshold=128)
    register(spec, state, 1, target=0, sweep_threshold=128)
    set_balance(state, 0, 32 * ETH)
    set_balance(state, 1, 32 * ETH + ETH // 2)
    total = sum(state.balances)

    post_spec = phases[PQ]
    post_state = yield from run_upgrade(post_spec, state)

    assert sum(post_state.balances) == total
    assert post_state.balances[0] == 64 * ETH + ETH // 2
    # The target counts its merged balance at once, rounded down to an increment
    assert post_state.validators[0].effective_balance == 64 * ETH
    assert stored_cap(post_state.validators[0]) == 128
    assert post_spec.get_max_effective_balance(post_state.validators[0]) == 128 * ETH
    assert post_state.validators[0].exit_epoch == post_spec.FAR_FUTURE_EPOCH
    assert post_state.validators[0].pubkey == xmss_pubkeys[0]
    assert_merged(post_spec, state, post_state, 1)
    # The source does not sign with its target's key
    pubkeys = [validator.pubkey for validator in post_state.validators]
    assert pubkeys.count(xmss_pubkeys[0]) == 1
    # Validators registered for themselves are untouched
    assert post_state.balances[2] == state.balances[2]
    assert post_state.validators[2].exit_epoch == post_spec.FAR_FUTURE_EPOCH


@with_phases(phases=[HEZE], other_phases=[PQ])
@spec_test
@with_state
@with_meta_tags(PQ_FORK_TEST_META_TAGS)
def test_fork_consolidation_raises_target_threshold_to_merged_balance(spec, phases, state):
    # Both at the 32 ETH threshold; the merged 72 ETH raise it
    prepare(spec, state, skip=(0, 1))
    register(spec, state, 0, sweep_threshold=32)
    register(spec, state, 1, target=0, sweep_threshold=32)
    set_balance(state, 0, 32 * ETH)
    set_balance(state, 1, 40 * ETH)

    post_spec = phases[PQ]
    post_state = yield from run_upgrade(post_spec, state)

    assert post_state.balances[0] == 72 * ETH
    assert stored_cap(post_state.validators[0]) == 72
    assert post_state.validators[0].effective_balance == 72 * ETH
    assert_merged(post_spec, state, post_state, 1)


@with_phases(phases=[HEZE], other_phases=[PQ])
@spec_test
@with_state
@with_meta_tags(PQ_FORK_TEST_META_TAGS)
def test_fork_consolidation_needs_matching_pq_data_and_threshold(spec, phases, state):
    prepare(spec, state, skip=(0, 1, 2, 3))
    # 1 names 0 with the same XMSS key but another VRF root
    register(spec, state, 0, sweep_threshold=64)
    register(
        spec,
        state,
        1,
        target=0,
        sweep_threshold=64,
        pq_data=xmss_pubkeys[0] + b"\x99" * 36,
    )
    # 3 names 2 with the same PQ data but another threshold
    register(spec, state, 2, sweep_threshold=64)
    register(spec, state, 3, target=2, sweep_threshold=128)

    post_spec = phases[PQ]
    post_state = yield from run_upgrade(post_spec, state)

    for target, source in ((0, 1), (2, 3)):
        assert post_state.balances[target] == state.balances[target]
        assert_not_merged(post_spec, state, post_state, source)


@with_phases(phases=[HEZE], other_phases=[PQ])
@spec_test
@with_state
@with_meta_tags(PQ_FORK_TEST_META_TAGS)
def test_fork_consolidation_into_consolidating_validator_not_applied(spec, phases, state):
    # 1 consolidates into 0, and 2 names 1 with 0's PQ data: only one hop
    prepare(spec, state, skip=(0, 1, 2))
    register(spec, state, 0)
    register(spec, state, 1, target=0)
    register(spec, state, 2, target=1, pq_data=pq_data_of(0))

    post_spec = phases[PQ]
    post_state = yield from run_upgrade(post_spec, state)

    assert post_state.balances[0] == state.balances[0] + state.balances[1]
    assert_merged(post_spec, state, post_state, 1)
    assert_not_merged(post_spec, state, post_state, 2)


@with_phases(phases=[HEZE], other_phases=[PQ])
@spec_test
@with_state
@with_meta_tags(PQ_FORK_TEST_META_TAGS)
def test_fork_consolidation_above_max_effective_balance_pq(spec, phases, state):
    prepare(spec, state, skip=(0, 1))
    register(spec, state, 0)
    register(spec, state, 1, target=0)
    set_balance(state, 0, 6000 * ETH, 2048 * ETH)
    set_balance(state, 1, 6000 * ETH, 2048 * ETH)

    post_spec = phases[PQ]
    post_state = yield from run_upgrade(post_spec, state)

    # The balance above MAX_EFFECTIVE_BALANCE_PQ is left to the sweep
    assert post_state.balances[0] == 12000 * ETH
    assert post_state.validators[0].effective_balance == post_spec.MAX_EFFECTIVE_BALANCE_PQ
    assert stored_cap(post_state.validators[0]) == 8192
    assert_merged(post_spec, state, post_state, 1)


@with_phases(phases=[HEZE], other_phases=[PQ])
@spec_test
@with_state
@with_meta_tags(PQ_FORK_TEST_META_TAGS)
def test_fork_registration_sweep_thresholds(spec, phases, state):
    prepare(spec, state, skip=range(8))
    # (credentials, threshold, balance, effective balance, expected stored cap)
    cases = [
        # A 0x01 validator out of range keeps the 32 ETH maximum it had
        ("eth1", 0, 32 * ETH, 32 * ETH, 32),
        # A 0x02 validator out of range keeps 2048 ETH
        ("compounding", 0, 32 * ETH, 32 * ETH, 2048),
        # The bounds of the range
        ("compounding", 32, 32 * ETH, 32 * ETH, 32),
        ("compounding", 8192, 32 * ETH, 32 * ETH, 8192),
        ("compounding", 8193, 32 * ETH, 32 * ETH, 2048),
        # One increment above the threshold is not raised
        ("compounding", 32, 33 * ETH, 32 * ETH, 32),
        # More is raised to the balance, read from the balance
        ("compounding", 32, 40 * ETH + 7, 32 * ETH, 40),
        # and capped at MAX_EFFECTIVE_BALANCE_PQ
        ("compounding", 0, 9000 * ETH, 2048 * ETH, 8192),
    ]
    for index, (credentials, threshold, balance, effective, _) in enumerate(cases):
        if credentials == "eth1":
            set_eth1(spec, state, index)
        register(spec, state, index, sweep_threshold=threshold)
        set_balance(state, index, balance, effective)

    post_spec = phases[PQ]
    post_state = yield from run_upgrade(post_spec, state)

    for index, (_, _, _, effective, cap) in enumerate(cases):
        validator = post_state.validators[index]
        assert validator.withdrawal_credentials[:1] == post_spec.COMPOUNDING_WITHDRAWAL_PREFIX
        assert validator.withdrawal_credentials[12:] == ADDRESS
        assert stored_cap(validator) == cap
        assert post_spec.get_max_effective_balance(validator) == cap * ETH
        assert validator.effective_balance == min(effective, cap * ETH)
        assert validator.exit_epoch == post_spec.FAR_FUTURE_EPOCH


@with_phases(phases=[HEZE], other_phases=[PQ])
@spec_test
@with_state
@with_meta_tags(PQ_FORK_TEST_META_TAGS)
def test_fork_unfinalized_consolidation_and_registration(spec, phases, state):
    # Finalize epoch 2 and write some entries after its start slot
    for _ in range(4):
        next_epoch(spec, state)
    state.finalized_checkpoint = spec.Checkpoint(epoch=2, root=spec.get_block_root(state, 2))
    finalized_slot = spec.compute_start_slot_at_epoch(2)
    prepare(spec, state, skip=(0, 1, 2, 3, 4))
    # 1 into 0 at the finalized slot: applied
    register(spec, state, 0, slot=finalized_slot)
    register(spec, state, 1, target=0, slot=finalized_slot)
    # 3 into 2 one slot later: not applied
    register(spec, state, 2, slot=finalized_slot)
    register(spec, state, 3, target=2, slot=finalized_slot + 1)
    # 4 registers for itself one slot later: unregistered
    register(spec, state, 4, slot=finalized_slot + 1)

    post_spec = phases[PQ]
    post_state = yield from run_upgrade(post_spec, state)

    assert post_state.balances[0] == state.balances[0] + state.balances[1]
    assert_merged(post_spec, state, post_state, 1)
    assert post_state.balances[2] == state.balances[2]
    assert_not_merged(post_spec, state, post_state, 3)
    assert_not_merged(post_spec, state, post_state, 4)
```

**Proposed Heze tests** (`tests/core/pyspec/eth_consensus_specs/test/heze/block_processing/test_heze_consolidation_kills.py`;
not pushed to consensus-specs):

```python
from eth_consensus_specs.test.context import (
    spec_state_test,
    with_all_phases_from_except,
)
from eth_consensus_specs.test.electra.block_processing.test_process_consolidation_request import (
    run_consolidation_processing,
    run_switch_to_compounding_processing,
)
from eth_consensus_specs.test.helpers.constants import HEZE, PQ
from eth_consensus_specs.test.helpers.withdrawals import set_eth1_withdrawal_credential_with_balance
from eth_consensus_specs.test.heze.block_processing.test_process_validator_pq_registration_request import (
    get_validator_pq_registrations,
    prepare_validator_pq_registration_request,
    run_validator_pq_registration_request_processing,
    set_compounding_withdrawal_address,
)


@with_all_phases_from_except(HEZE, [PQ])
@spec_state_test
def test_process_consolidation_request__switch_to_compounding_with_pq_consolidation(spec, state):
    """
    A switch to compounding credentials is not a consolidation into another
    validator: it is applied to a validator that has registered a PQ
    consolidation, and the registration is kept.
    """
    address = b"\x22" * 20
    set_eth1_withdrawal_credential_with_balance(spec, state, 0, address=address)
    set_eth1_withdrawal_credential_with_balance(spec, state, 1, address=address)
    spec.process_validator_pq_registration_request(
        state, prepare_validator_pq_registration_request(spec, state, 1, b"\x33" * 72)
    )
    spec.process_validator_pq_registration_request(
        state,
        prepare_validator_pq_registration_request(spec, state, 0, b"\x33" * 72, target_index=1),
    )
    pubkey = state.validators[0].pubkey
    consolidation = spec.ConsolidationRequest(
        source_address=address,
        source_pubkey=pubkey,
        target_pubkey=pubkey,
    )

    yield from run_switch_to_compounding_processing(spec, state, consolidation)

    assert get_validator_pq_registrations(state) == [
        (1, 1, b"\x33" * 72, 32),
        (0, 1, b"\x33" * 72, 32),
    ]


@with_all_phases_from_except(HEZE, [PQ])
@spec_state_test
def test_process_validator_pq_registration_request__consolidation_matches_stale_consolidation(
    spec, state
):
    """
    A consolidation is checked against the target's own registration, not
    against another consolidation into the target that repeats its former
    PQ data.
    """
    for validator_index in (0, 1, 2):
        set_compounding_withdrawal_address(spec, state, validator_index, b"\x11" * 20)
    spec.process_validator_pq_registration_request(
        state, prepare_validator_pq_registration_request(spec, state, 2, b"\x22" * 72)
    )
    spec.process_validator_pq_registration_request(
        state,
        prepare_validator_pq_registration_request(spec, state, 0, b"\x22" * 72, target_index=2),
    )
    # The target changes its PQ data; the consolidation of 0 still repeats the old one
    spec.process_validator_pq_registration_request(
        state, prepare_validator_pq_registration_request(spec, state, 2, b"\x33" * 72)
    )
    request = prepare_validator_pq_registration_request(
        spec, state, 1, b"\x22" * 72, target_index=2
    )

    yield from run_validator_pq_registration_request_processing(spec, state, request, valid=False)


def prepare_consolidation_churn(spec, state):
    """
    Let the sources of the test consolidate on either preset: move past
    SHARD_COMMITTEE_PERIOD and give the last validator enough effective
    balance for a consolidation churn above MIN_ACTIVATION_BALANCE.
    """
    state.slot += spec.Uint64(spec.config.SHARD_COMMITTEE_PERIOD) * spec.SLOTS_PER_EPOCH
    while spec.get_consolidation_churn_limit(state) <= 2 * spec.MIN_ACTIVATION_BALANCE:
        state.validators[len(state.validators) - 1].effective_balance += (
            spec.config.CONSOLIDATION_CHURN_LIMIT_QUOTIENT * spec.MIN_ACTIVATION_BALANCE
        )


@with_all_phases_from_except(HEZE, [PQ])
@spec_state_test
def test_process_consolidation_request__target_pq_consolidation_any_preset(spec, state):
    """
    A consolidation request into a validator that has registered a PQ
    consolidation into another validator is ignored, on both presets. The
    source is registered for itself.
    """
    prepare_consolidation_churn(spec, state)
    source_index, target_index, pq_target_index = 0, 1, 2
    address = b"\x22" * 20
    set_eth1_withdrawal_credential_with_balance(spec, state, source_index, address=address)
    set_compounding_withdrawal_address(spec, state, target_index, b"\x11" * 20)
    set_compounding_withdrawal_address(spec, state, pq_target_index, b"\x11" * 20)
    for index, pq_data in ((source_index, b"\x44" * 72), (pq_target_index, b"\x33" * 72)):
        spec.process_validator_pq_registration_request(
            state, prepare_validator_pq_registration_request(spec, state, index, pq_data)
        )
    spec.process_validator_pq_registration_request(
        state,
        prepare_validator_pq_registration_request(
            spec, state, target_index, b"\x33" * 72, target_index=pq_target_index
        ),
    )
    consolidation = spec.ConsolidationRequest(
        source_address=address,
        source_pubkey=state.validators[source_index].pubkey,
        target_pubkey=state.validators[target_index].pubkey,
    )

    yield from run_consolidation_processing(spec, state, consolidation, success=False)


@with_all_phases_from_except(HEZE, [PQ])
@spec_state_test
def test_process_consolidation_request__target_with_pq_consolidations_into_it(spec, state):
    """
    A consolidation request into a validator that is registered for itself,
    and that other validators have registered PQ consolidations into, is
    applied, on both presets.
    """
    prepare_consolidation_churn(spec, state)
    source_index, target_index, pq_source_index = 0, 1, 2
    address = b"\x22" * 20
    set_eth1_withdrawal_credential_with_balance(spec, state, source_index, address=address)
    set_compounding_withdrawal_address(spec, state, target_index, b"\x11" * 20)
    set_compounding_withdrawal_address(spec, state, pq_source_index, b"\x11" * 20)
    spec.process_validator_pq_registration_request(
        state, prepare_validator_pq_registration_request(spec, state, target_index, b"\x33" * 72)
    )
    spec.process_validator_pq_registration_request(
        state,
        prepare_validator_pq_registration_request(
            spec, state, pq_source_index, b"\x33" * 72, target_index=target_index
        ),
    )
    consolidation = spec.ConsolidationRequest(
        source_address=address,
        source_pubkey=state.validators[source_index].pubkey,
        target_pubkey=state.validators[target_index].pubkey,
    )

    yield from run_consolidation_processing(spec, state, consolidation)

    assert get_validator_pq_registrations(state) == [
        (target_index, target_index, b"\x33" * 72, 32),
        (pq_source_index, target_index, b"\x33" * 72, 32),
    ]
```

### Rating the survivors against the accepted baseline

Common to all: a client that shipped any mutant would reach a different Heze state or post-upgrade state from the
others, and would split from them at the first request or at the upgrade. That dimension is the same for every
mutant. The ranking below is by the harm each adds beyond it, compared with what the same actor can already do under
the draft.

| Mutant | Actor and outcome | Closest accepted alternative | Dimensions compared | Added harm |
|---|---|---|---|---|
| F01 | A source's owner names B. B later registers a consolidation into C, and C registers B's old data (Heze allows each step: `heze.md:749-758`, test `__pq_data_registered_by_consolidation`). The source's balance reaches C, two hops, or lands on B after B has exited | The draft drops the source's entry, and the source exits at F with its own balance | **Fund destination differs:** C, never named by the source, or an exited B. Withdrawal timing and scale: one source per chain. Reversibility: none after F | **Medium.** It redirects funds to a party the owner did not choose |
| F05 | The source's owner named the target. The target changes only its VRF root, and the merge still applies | The draft drops it. #230 (A6) recommends merging into the target's registration as it stands at F, which would also apply it | **Fund destination:** the target the source named, as the owner chose. Timing: merged at F instead of withdrawable later | **Low.** It matches the owner's choice and an existing recommendation |
| H14 | The source's owner registers a consolidation that matches only a stale consolidation into the target | The fork drops such an entry (`fork.md:104-107`), so the source exits at F with its own balance. The owner can already leave a validator unregistered | Funds stay with the source, and it exits at F. Outcome as when not registering | **None** beyond divergence |
| M01, M03 | The owner asks for 32 (M01) or 32–2,047 (M03) and gets the fallback (2,048 for `0x02`) | The owner picks another threshold. The draft's raise already overrides low thresholds | Own funds only; skimming delayed | **Low.** It affects the owner's own funds |
| M02 | The owner asks for 8,192 and gets 2,048, raised to `floor(balance)` | The owner picks 8,191 | Own funds; rewards above the balance are swept instead of compounding | **Low** |
| M06, M07 | A balance up to one increment over the threshold raises the cap. The draft would sweep that excess of at most 1 ETH | The draft's own slack: `fork.md:159` sweeps up to one increment without churn, which its note at `fork.md:137-140` ("only a balance above `MAX_EFFECTIVE_BALANCE_PQ` leaves an excess") does not mention | At most 1 ETH per validator, the owner's own, and still swept at once without churn | **Low** |
| P05 | A merged target's effective balance is not a multiple of the increment | None: every other path rounds | Attesting weight off by under 1 ETH per target. It breaks an invariant clients may assert on | **Low.** It is a consistency invariant |
| C05 | A validator that registered a PQ consolidation cannot switch `0x01` to `0x02` with an EIP-7251 request | The owner re-registers for itself first, then switches | One more request; no funds | **Low** (usability) |
| C01–C04 (mainnet coverage only) | Killed on minimal; the gap is coverage, not behaviour | – | – | None |
| H21 | Equivalent | – | – | None |

## Issues

These are test gaps only. Each is a recommendation, kept apart from the draft behaviour above.

1. **Recommendation:** add the seven proposed fork tests to `test/pq/fork/`, next to `test_pq_fork_merge.py` (after
   its last test, line 315 at 50179bbb9). They kill F01, F05, M01–M03, M06, M07 and P05 on both presets. They need no
   spec change. Smallest form: the file above, as is.
2. **Recommendation:** add the four proposed Heze tests to `test/heze/block_processing/`. Three of them cover EIP-7251
   requests on both presets: the minimal-only tests are `test_process_consolidation_request.py:32,93,138,184` and
   `test_process_parent_execution_payload.py:81,290,427,477`. `prepare_consolidation_churn` raises the consolidation
   churn above `MIN_ACTIVATION_BALANCE` on mainnet. The other kills H14.
3. **Recommendation (no test change):** record that H21 is equivalent. A target-not-exited check in the consolidation
   branch of `heze.md:759-773` would change nothing, because exits remove registrations (`heze.md:359`, `:384`).

## Not checked

- Graph reachability of consolidation entries (loops, chains, stale entries) and balance accounting across the merge
  are outside this task. They are in [the consolidation proofs record](../analysis/2026-12-11-consolidation-proofs.md)
  and [the #5987 port record](../analysis/2026-12-11-registration-consolidations-5987.md). F01's two-hop outcome is
  described here only as the mutant's effect, not as draft behaviour. The draft stops at one hop, and
  `test_fork_consolidations_dropped` checks that.
- Mutants of code the draft did not change, and higher-order mutants, were not run.
- Mainnet was run on the `k=` selection above, not the whole fork suite. The whole suite ran unmutated once per preset
  and fork.
- `pq-orbit-consolidations-recommended` (7095b239b) was not run, as the lead asked.
- Whether the old-pin column's survivors would be killed by 05eaf56ec's tests with only the helper fixed was not run.
  50179bbb9 is that fix and more.
