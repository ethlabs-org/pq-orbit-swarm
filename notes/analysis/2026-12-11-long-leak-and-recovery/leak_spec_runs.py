"""
Long inactivity leaks and recovery, run through the pyspec's own epoch processing.

Spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667 (pq-orbit), minimal preset.

Setup: clone consensus-specs at that SHA, `make build` (uv >= 0.13.4), then from the clone

    uv run python <path to this file> <scenario> [--out results.csv]

Scenarios are listed at the bottom (SCENARIOS). Each builds a genesis state with the test
helpers' mock validators, overrides CORE_SIZE and ORBIT_SIZE, and then runs one epoch at a time:
the online members of the epoch's attesting set get all three participation flags (a perfectly
timely vote), offline members get none, and `process_epoch` runs at the epoch's last slot.
No blocks are processed: there are no proposals, withdrawals, deposits or attestations other
than these flags. Exits other than ejections are started with `initiate_validator_exit`, as a
voluntary exit would be. Everything else (justification over the core, inactivity scores and
penalties, effective balances, ejections, the exit queue, `update_core` with its entry budget,
the orbit draw) is the spec's code.

Output: one CSV row per epoch in which the core's size or the leak flag changes, plus one every
50 epochs, and those change epochs on stdout.
"""

import argparse
import csv
import sys

from eth_consensus_specs.pq import minimal as base_spec
from eth_consensus_specs.test.context import get_copy_of_spec, spec_with_config_overrides
from eth_consensus_specs.test.helpers.genesis import create_genesis_state

ETH = 10**9
ADDRESS = b"\x22" * 20


def make_spec(overrides):
    spec, _ = spec_with_config_overrides(get_copy_of_spec(base_spec), overrides)
    return spec


def set_validator(spec, state, index, eth):
    """Give validator ``index`` a 0x02 credential whose stored cap is MAX_EFFECTIVE_BALANCE_PQ."""
    v = state.validators[index]
    cap = (spec.MAX_EFFECTIVE_BALANCE_PQ // ETH).to_bytes(2, "little")
    v.withdrawal_credentials = spec.COMPOUNDING_WITHDRAWAL_PREFIX + cap + b"\x00" * 9 + ADDRESS
    v.effective_balance = eth * ETH
    state.balances[index] = eth * ETH
    assert spec.get_max_effective_balance(v) == spec.MAX_EFFECTIVE_BALANCE_PQ


def build_state(spec, balances_eth, core):
    """
    Genesis with ``balances_eth`` (all active), the core of epochs 0 and 1 set to ``core``
    and each epoch's orbit drawn by the spec from the other candidates.
    """
    state = create_genesis_state(spec, [32 * ETH] * len(balances_eth), spec.MIN_ACTIVATION_BALANCE)
    for i, eth in enumerate(balances_eth):
        set_validator(spec, state, i, eth)
    for epoch in (0, 1):
        candidates = spec.get_attesting_candidates(state, epoch)
        state.attesting_sets[epoch % spec.ATTESTING_SET_EPOCHS] = spec.compute_attesting_set(
            state, spec.Epoch(epoch), sorted(core), candidates
        )
    return state


ALL_FLAGS = None


def all_flags(spec):
    global ALL_FLAGS
    if ALL_FLAGS is None:
        flags = spec.ParticipationFlags(0)
        for flag_index in range(len(spec.PARTICIPATION_FLAG_WEIGHTS)):
            flags = spec.add_flag(flags, flag_index)
        ALL_FLAGS = flags
    return ALL_FLAGS


def run_epoch(spec, state, online):
    """Flags for the online members of this epoch's attesting set, then epoch processing."""
    epoch = spec.get_current_epoch(state)
    attesting_set = spec.get_attesting_set(state, epoch)
    flags = all_flags(spec)
    for index in list(attesting_set.core) + list(attesting_set.orbit):
        if index in online:
            state.current_epoch_participation[index] = flags
    state.slot = spec.Slot((int(epoch) + 1) * int(spec.SLOTS_PER_EPOCH) - 1)
    spec.process_epoch(state)
    state.slot += 1


def snapshot(spec, state, online):
    epoch = spec.get_current_epoch(state)
    core = list(spec.get_attesting_set(state, epoch).core)
    core_stake = sum(int(state.validators[i].effective_balance) for i in core)
    online_stake = sum(int(state.validators[i].effective_balance) for i in core if i in online)
    return {
        "epoch": int(epoch),
        "finalized": int(state.finalized_checkpoint.epoch),
        "justified": int(state.current_justified_checkpoint.epoch),
        "leak": int(spec.is_in_inactivity_leak(state)),
        "core_size": len(core),
        "core_stake_eth": core_stake / ETH,
        "core_online_stake_eth": online_stake / ETH,
        "core_entry_balance_eth": int(state.core_entry_balance) / ETH,
        "core_entry_churn_eth": int(spec.get_core_entry_churn_limit(state)) / ETH,
        "attesting_stake_eth": int(spec.get_total_active_balance(state)) / ETH,
        "ws_period_epochs": int(spec.compute_weak_subjectivity_period(state)),
        "core": " ".join(str(i) for i in core),
    }


def simulate(spec, state, schedule, epochs, out_rows, stop=None):
    """
    ``schedule(epoch, state)`` returns the online set for the epoch and may start exits.
    ``stop(row, history)`` ends the run early.
    """
    last = None
    events = []
    history = []
    for _ in range(epochs):
        epoch = int(spec.get_current_epoch(state))
        online = schedule(epoch, state)
        run_epoch(spec, state, online)
        row = snapshot(spec, state, online)
        history.append(row)
        key = (row["core_size"], row["leak"])
        if last is None or key != last or row["epoch"] % 50 == 0:
            out_rows.append(row)
            if last is not None and key != last:
                events.append(row)
        last = key
        if stop is not None and stop(row, history):
            break
    return events, history


# ---------------------------------------------------------------- scenarios
#
# CORE_SIZE 16 and ORBIT_SIZE 8 on the minimal preset (one orbit member per slot: with fewer
# attesting validators than slots, a slot committee is empty and `compute_ptc` fails its
# assertion `total > 0`, which a first attempt with ORBIT_SIZE 4 hit once the core was nearly
# empty; on mainnet the orbit alone puts 64 validators in every slot). Validators 0..15 form the core at
# genesis. Minimal churn quotients are much smaller than mainnet's (CHURN_LIMIT_QUOTIENT_GLOAS
# 16, CONSOLIDATION_CHURN_LIMIT_QUOTIENT 32); leak_model.py takes the same constants to check
# itself against these runs.

OVERRIDES = {"CORE_SIZE": 16, "ORBIT_SIZE": 8}


def partial(offline_core, core_balances, outside_balances, epochs, back_online_after=None):
    """
    The validators in ``offline_core`` go offline from epoch 0. If ``back_online_after``
    is set, they come back that many epochs after finality returns.
    """

    def run(out_rows):
        spec = make_spec(OVERRIDES)
        balances = core_balances + outside_balances
        state = build_state(spec, balances, range(len(core_balances)))
        everyone = set(range(len(balances)))
        offline = set(offline_core)
        returned = {"epoch": None}

        def schedule(epoch, state):
            if back_online_after is not None and returned["epoch"] is None:
                if state.finalized_checkpoint.epoch > 0 and epoch > 10:
                    returned["epoch"] = epoch + back_online_after
            if returned["epoch"] is not None and epoch >= returned["epoch"]:
                return everyone
            return everyone - offline

        events, history = simulate(spec, state, schedule, epochs, out_rows)
        return spec, state, events, history

    return run


def core_empties(core_balances, outside_balances, offline_outside, epochs, exits=None):
    """
    The whole core is offline from epoch 0, as are the outside validators in
    ``offline_outside``; everyone else outside the core is online throughout.
    ``exits`` maps an epoch to core indices whose exit starts then, as a full-exit
    withdrawal request from the execution layer would start it.
    """

    def run(out_rows):
        spec = make_spec(OVERRIDES)
        balances = core_balances + outside_balances
        n_core = len(core_balances)
        state = build_state(spec, balances, range(n_core))
        offline = set(range(n_core)) | {n_core + i for i in offline_outside}
        online = set(range(len(balances))) - offline

        def schedule(epoch, state):
            for index in (exits or {}).get(epoch, []):
                spec.initiate_validator_exit(state, spec.ValidatorIndex(index))
            return online

        events, history = simulate(spec, state, schedule, epochs, out_rows)
        return spec, state, events, history

    return run


SCENARIOS = {
    # 1. Half the core's stake offline; no one comes back. Finality should return when the
    #    offline half is drained to half its stake (no ejection by then).
    "half_offline": partial(
        offline_core=range(0, 16, 2),
        core_balances=[2048] * 16,
        outside_balances=[64] * 16,
        epochs=6000,
    ),
    # 2. Two thirds of the core's stake offline, small members included; the 40 ETH members
    #    are ejected mid-leak and their seats bank the entry balance; finality returns with a
    #    shrunken core. Two 8,192 ETH validators wait outside the core (the budget carried
    #    from before the leak is too small for either). The offline validators come back 50
    #    epochs after finality, and the freed seats refill from the carry and the churn.
    "two_thirds_offline": partial(
        offline_core=list(range(0, 12)),
        core_balances=[2048] * 8 + [40] * 4 + [2048] * 4,
        outside_balances=[8192] * 2 + [33] * 14,
        epochs=9000,
        back_online_after=50,
    ),
    # 3. The whole core (32 ETH each) is offline. One 8192 ETH validator outside the core is
    #    online. The core empties by ejection, restarts from the entry budget, and the
    #    restarted core alone justifies.
    "core_empties": core_empties(
        core_balances=[32] * 16,
        outside_balances=[8192] + [33] * 15,
        offline_outside=[],
        epochs=7000,
    ),
    # 4. The mainnet path to an empty core with too small a budget. The whole core is offline:
    #    fifteen 32 ETH members and one 8,192 ETH member whose exit starts at epoch 10, so its
    #    departure banks a full MAX_EFFECTIVE_BALANCE_PQ while entry is frozen. Outside the core,
    #    an offline 8,192 ETH validator ranks first, an online 7,000 ETH validator second, and
    #    62 online 33 ETH validators follow. When the core empties, the banked budget funds the
    #    offline 8,192 ETH validator alone; it drains and is ejected, departing with 16 ETH,
    #    and the budget left cannot fund the 7,000 ETH validator: the core is empty.
    "core_empties_twice": core_empties(
        core_balances=[32] * 15 + [8192],
        outside_balances=[8192, 7000] + [33] * 62,
        offline_outside=[0],
        epochs=21000,
        exits={10: [15]},
    ),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=sorted(SCENARIOS))
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    rows = []
    spec, state, events, history = SCENARIOS[args.scenario](rows)
    print(f"scenario {args.scenario}: {len(history)} epochs")
    for row in events:
        print(
            f"  epoch {row['epoch']:>6}  fin {row['finalized']:>6}  leak {row['leak']}  "
            f"core {row['core_size']:>2} ({row['core_stake_eth']:.0f} ETH, online "
            f"{row['core_online_stake_eth']:.0f})  carry {row['core_entry_balance_eth']:.0f}  "
            f"churn {row['core_entry_churn_eth']:.1f}  ws {row['ws_period_epochs']}  [{row['core']}]"
        )
    if args.out:
        with open(args.out, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    sys.exit(main())
