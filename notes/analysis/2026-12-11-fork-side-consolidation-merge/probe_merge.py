"""
Targeted probe of upgrade_to_pq on the pq-orbit-consolidations draft (05eaf56ec).

Registrations are written with Heze's one-row-per-validator semantics (a later
request replaces the row of its source), validators carry 0x02 credentials.

Scenario A: every active validator consolidates into one pending (not yet
active) target. Does the upgrade fail, and where?

Scenario B: a target resubmits its identical self-registration after the
finalized slot; the whole star is dropped.

Scenario C: one active target, everyone else merges into it; balances and the
draws.

Scenario D: threshold and raise edges around the balance.
"""

import sys
import traceback

sys.path.insert(0, "tests/core/pyspec")

ETH1 = 10**9

from eth_consensus_specs.heze import minimal as heze_spec  # noqa: E402
from eth_consensus_specs.pq import minimal as pq_spec  # noqa: E402
from eth_consensus_specs.test.helpers.genesis import create_genesis_state  # noqa: E402
from eth_consensus_specs.test.helpers.keys import get_vrf_root, xmss_pubkeys  # noqa: E402
from eth_consensus_specs.test.helpers.state import next_epoch  # noqa: E402

ADDRESS = b"\x22" * 20


def pq_data(index):
    return xmss_pubkeys[index] + get_vrf_root(index)


def set_compounding(spec, state, index):
    state.validators[index].withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + ADDRESS
    )


def set_registration(spec, state, index, target, slot, threshold=2048):
    """Write the registration of ``index`` as Heze would: replace its row."""
    row = spec.ValidatorPQRegistration(
        validator_index=index,
        target_index=target,
        pq_data=pq_data(target),
        sweep_threshold=spec.Uint16(threshold),
        slot=spec.Slot(slot),
    )
    for i, existing in enumerate(state.validator_pq_registrations):
        if existing.validator_index == index:
            state.validator_pq_registrations[i] = row
            return
    state.validator_pq_registrations.append(row)


def build_state(n=64):
    """A Heze state on the minimal preset with n validators and a finalized epoch."""
    state = create_genesis_state(
        spec=heze_spec,
        validator_balances=[32 * ETH1] * n,
        activation_threshold=heze_spec.MIN_ACTIVATION_BALANCE,
    )
    for i in range(len(state.validators)):
        set_compounding(heze_spec, state, i)
    for _ in range(2):
        next_epoch(heze_spec, state)
    state.finalized_checkpoint = heze_spec.Checkpoint(
        epoch=heze_spec.get_current_epoch(state) - 2,
        root=heze_spec.get_block_root(state, heze_spec.get_current_epoch(state) - 2),
    )
    finalized_slot = heze_spec.compute_start_slot_at_epoch(state.finalized_checkpoint.epoch)
    print(
        f"state at slot {state.slot}, epoch {heze_spec.get_current_epoch(state)}, "
        f"finalized epoch {state.finalized_checkpoint.epoch}, finalized slot {finalized_slot}"
    )
    return state, finalized_slot


def scenario_a():
    print("=== Scenario A: every active validator consolidates into a pending target ===")
    state, finalized_slot = build_state()
    n = len(state.validators)
    state.validators[0].activation_epoch = heze_spec.FAR_FUTURE_EPOCH
    set_registration(heze_spec, state, 0, 0, finalized_slot)
    for source in range(1, n):
        set_registration(heze_spec, state, source, 0, finalized_slot)
    kept = [r for r in state.validator_pq_registrations if r.slot <= finalized_slot]
    print(f"registrations kept by the filter: {len(kept)} of {len(state.validator_pq_registrations)}")
    try:
        post = pq_spec.upgrade_to_pq(state.copy())
        core = post.attesting_sets[post.fork.epoch % pq_spec.ATTESTING_SET_EPOCHS].core
        print(f"upgrade returned; core size {len(core.data)}")
    except Exception:
        traceback.print_exc(limit=5)


def scenario_b():
    print("=== Scenario B: target resubmits its identical self-registration late ===")
    state, finalized_slot = build_state()
    n = len(state.validators)
    star = 6
    for i in range(n):
        set_registration(heze_spec, state, i, i, finalized_slot)
    # The target resubmits identical bytes after the finalized slot (restamp)
    for r in state.validator_pq_registrations:
        if r.validator_index == star:
            assert r.pq_data == pq_data(star) and r.sweep_threshold == 2048
            r.slot = heze_spec.Slot(finalized_slot + 1)
    # The sources then consolidate into it, each replacing its self-registration
    for source in range(1, star):
        set_registration(heze_spec, state, source, star, finalized_slot)
    before = sum(int(b) for b in state.balances)
    try:
        post = pq_spec.upgrade_to_pq(state.copy())
        after = sum(int(b) for b in post.balances)
        epoch = post.fork.epoch
        t = post.validators[star]
        s = post.validators[1]
        delay = pq_spec.config.UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY
        print(
            f"target {star}: real key kept? {t.pubkey == pq_spec.XMSSPubkey(pq_data(star)[:36])}, "
            f"exit_epoch {t.exit_epoch} (fork epoch {epoch}), balance {post.balances[star] / ETH1:.3f} ETH"
        )
        print(
            f"source 1: balance {post.balances[1] / ETH1:.3f} ETH, exit_epoch {s.exit_epoch}, "
            f"withdrawable {s.withdrawable_epoch} (fork epoch {epoch} + delay {delay} = {epoch + delay})"
        )
        print(f"balances conserved: {before} -> {after} Gwei")
        core = post.attesting_sets[epoch % pq_spec.ATTESTING_SET_EPOCHS].core
        print(f"core: {sorted(core.data)[:10]}{'...' if len(core.data) > 10 else ''} (size {len(core.data)})")
    except Exception:
        traceback.print_exc(limit=5)


def scenario_c():
    print("=== Scenario C: one active target, everyone else merges into it ===")
    state, finalized_slot = build_state()
    n = len(state.validators)
    for i in range(n):
        set_registration(heze_spec, state, i, i, finalized_slot)
    for source in range(1, n):
        set_registration(heze_spec, state, source, 0, finalized_slot)
    before = sum(int(b) for b in state.balances)
    try:
        post = pq_spec.upgrade_to_pq(state.copy())
        after = sum(int(b) for b in post.balances)
        epoch = post.fork.epoch
        print(f"target balance {post.balances[0] / ETH1:.3f} ETH, effective balance {post.validators[0].effective_balance / ETH1:.3f} ETH")
        print(f"target credentials bytes 1-2: {post.validators[0].withdrawal_credentials[1:3].hex()} (little-endian increments; 2048 = 0800)")
        print(f"balances conserved: {before} -> {after} Gwei")
        core = post.attesting_sets[epoch % pq_spec.ATTESTING_SET_EPOCHS].core
        print(f"core: {sorted(core.data)[:10]}{'...' if len(core.data) > 10 else ''} (size {len(core.data)})")
        print(f"proposer lookahead distinct: {sorted(set(post.proposer_lookahead.data))[:10]}")
    except Exception:
        traceback.print_exc(limit=5)


def scenario_d():
    print("=== Scenario D: threshold and raise edges ===")
    # One validator, 32 ETH balance and effective balance, 0x02 credentials.
    state, finalized_slot = build_state()
    index = 40
    heze_spec.increase_balance(state, index, 2016 * ETH1)  # balance 2048 ETH
    state.validators[index].effective_balance = 2048 * ETH1
    for threshold, balance_eth in ((2047, 2048), (2048, 2048), (0, 2048), (2048, 8100), (9000, 2048)):
        state.balances[index] = balance_eth * ETH1
        state.validators[index].effective_balance = min(balance_eth, 2048) * ETH1
        probe = state.copy()
        # Only this validator registers, with the threshold under test
        probe.validator_pq_registrations = heze_spec.ValidatorPQRegistrations(
            data=[
                heze_spec.ValidatorPQRegistration(
                    validator_index=index,
                    target_index=index,
                    pq_data=pq_data(index),
                    sweep_threshold=heze_spec.Uint16(threshold),
                    slot=heze_spec.Slot(finalized_slot),
                )
            ]
        )
        try:
            post = pq_spec.upgrade_to_pq(probe)
            v = post.validators[index]
            print(
                f"threshold {threshold:>5}, balance {balance_eth:>5} ETH -> "
                f"cap bytes {v.withdrawal_credentials[1:3].hex()} "
                f"({int.from_bytes(v.withdrawal_credentials[1:3], 'little')} increments), "
                f"get_max_effective_balance {pq_spec.get_max_effective_balance(v) / ETH1:.0f} ETH, "
                f"effective {v.effective_balance / ETH1:.3f} ETH"
            )
        except Exception as e:
            print(f"threshold {threshold}, balance {balance_eth}: raised {type(e).__name__}")


if __name__ == "__main__":
    scenario_a()
    scenario_b()
    scenario_c()
    scenario_d()
