"""
Slash a third of the core on the pq-orbit pyspec and follow what happens, with
the spec's own slash_validator and epoch processing, checking model.py at every
epoch boundary for every slashed validator.

Run from a clone of ethlabs-org/consensus-specs at
7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2 after `make build`:

    .venv/bin/python <this folder>/spec_runs.py [--preset minimal|mainnet] [--scenario NAME ...]

Layout (both presets): CORE_SIZE 48 and ORBIT_SIZE 8 (config overrides, as the
PQ tests do), 256 validators: 0-47 at 1,024 ETH (the core), 48-63 at 512 ETH
(just below the cut), 64-255 at 32 ETH. Every unslashed member of each epoch's
attesting set gets all three flags (written to current_epoch_participation, no
blocks), so the chain finalizes and no leak runs.

On minimal, two config values are overridden so that the window of the
slashings vector relates to the exit queue as on mainnet: with minimal's own
MIN_VALIDATOR_WITHDRAWABILITY_DELAY of 256 against EPOCHS_PER_SLASHINGS_VECTOR
64, process_slashings would always run after the vector dropped the slashing.
MIN_VALIDATOR_WITHDRAWABILITY_DELAY 2 (mainnet: 256 of 8,192, the same 1/32)
and CHURN_LIMIT_QUOTIENT_GLOAS 256 (a third of the attesting set exits in about
85 epochs against a window of 93; mainnet: 10,923 against 12,031).

Scenarios (slashing at the first slot of epoch S, with spec.slash_validator):
  third        16 of the 48 core members (a third of core stake), one member of
               epoch S's orbit and one validator in neither S's nor S+1's set.
  third_queue  as third, and four of the 512-ETH validators raised to 2,048 ETH
               at the start of S-1, so they outrank the core and wait for budget.
  queue_only   the same raise and no slashing: how fast the budget admits them.
  third_exitq  as third, with an exit queue already 45 epochs long at S
               (state.earliest_exit_epoch set as earlier exits would leave it).
  outside      40 validators of 32 ETH that are in neither S's nor S+1's set.
  over_third   as third with 17 core members: justification of S and S+1.
  displace     12 core members raised to 2,048 ETH and the sixteen 512-ETH
               validators raised to 1,100 ETH at the start of S-1; the 12 are
               slashed at S: the budget left after the 12 freed seats pays
               for 1,100-ETH entrants that displace 1,024-ETH members.
On mainnet only `third` runs, for 4 epochs (refill, PTC seats, orbit scaling,
exit and withdrawable epochs); its correlation penalty is then checked by
calling process_slashings on a copy with the slashed validators' withdrawable
epoch set to current + 4096, as the inherited process_slashings tests do.
"""

import argparse
import copy
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--preset", default="minimal")
parser.add_argument("--scenario", nargs="*", default=None)
args = parser.parse_args()

if args.preset == "minimal":
    from eth_consensus_specs.pq import minimal as base
    OVR = {"CORE_SIZE": 48, "ORBIT_SIZE": 8, "GLOAS_FORK_EPOCH": 0, "MIN_VALIDATOR_WITHDRAWABILITY_DELAY": 2,
           "CHURN_LIMIT_QUOTIENT_GLOAS": 256}
    SCENARIOS = args.scenario or ["third", "third_queue", "queue_only", "third_exitq", "outside", "over_third", "displace"]
else:
    from eth_consensus_specs.pq import mainnet as base
    OVR = {"CORE_SIZE": 48, "ORBIT_SIZE": 8, "GLOAS_FORK_EPOCH": 0}
    SCENARIOS = ["third"]
from eth_consensus_specs.test.context import get_copy_of_spec, spec_with_config_overrides  # noqa: E402
from eth_consensus_specs.test.helpers.genesis import create_genesis_state  # noqa: E402

ETH = model.ETH
CORE, N = 48, 256
spec, _ = spec_with_config_overrides(get_copy_of_spec(base), OVR)
SLOTS = int(spec.SLOTS_PER_EPOCH)
V = int(spec.EPOCHS_PER_SLASHINGS_VECTOR)
D = int(spec.config.MIN_VALIDATOR_WITHDRAWABILITY_DELAY)
S_EPOCH = 6 if args.preset == "minimal" else 3
ALL_FLAGS = spec.ParticipationFlags(0)
for f in range(len(spec.PARTICIPATION_FLAG_WEIGHTS)):
    ALL_FLAGS = spec.add_flag(ALL_FLAGS, f)
assert list(spec.PARTICIPATION_FLAG_WEIGHTS)[:2] == [model.SOURCE_WEIGHT, model.TARGET_WEIGHT]
assert int(spec.MIN_SLASHING_PENALTY_QUOTIENT_ELECTRA) == model.MIN_SLASHING_PENALTY_QUOTIENT
assert int(spec.PROPORTIONAL_SLASHING_MULTIPLIER_BELLATRIX) == model.MULTIPLIER


def genesis():
    balances = [1024 * ETH] * CORE + [512 * ETH] * 16 + [32 * ETH] * (N - CORE - 16)
    state = create_genesis_state(spec=spec, validator_balances=balances,
                                 activation_threshold=spec.MIN_ACTIVATION_BALANCE)
    for epoch in (spec.Epoch(0), spec.Epoch(1)):
        cands = spec.get_attesting_candidates(state, epoch)
        ranked = sorted(cands, key=lambda i: spec.get_core_rank(state, epoch, i))
        state.attesting_sets[epoch % spec.ATTESTING_SET_EPOCHS] = spec.compute_attesting_set(
            state, epoch, sorted(ranked[:CORE]), cands)
    return state


GENESIS = genesis()


def members(state, epoch):
    s = spec.get_attesting_set(state, epoch)
    return set(int(i) for i in s.core), set(int(i) for i in s.orbit), int(s.orbit_candidate_count)


def attest(state, epoch):
    core, orbit, _ = members(state, epoch)
    for i in core | orbit:
        if not state.validators[i].slashed:
            state.current_epoch_participation[i] = ALL_FLAGS


def ptc_slashed_seats(state, epoch, slashed, from_slot=0):
    seats, slots = 0, 0
    for slot in range(epoch * SLOTS, (epoch + 1) * SLOTS):
        if slot < from_slot:
            continue
        ptc = [int(i) for i in spec.get_ptc(state, spec.Slot(slot))]
        seats += sum(1 for i in ptc if i in slashed)
        slots += 1
    return seats, slots, len(ptc)


def total_eb(state, idx):
    return sum(int(state.validators[i].effective_balance) for i in idx)


def run(name, epochs_after):
    state = copy.deepcopy(GENESIS)
    out = {"scenario": name, "preset": args.preset}
    queued = list(range(60, 64)) if name in ("third_queue", "queue_only") else []
    tracked, slashed_sum, slash_eb, mism, checks = [], 0, {}, 0, 0
    E = 0
    t0 = time.time()
    while True:
        E = int(spec.get_current_epoch(state))
        if E == S_EPOCH - 1:
            for i in queued:
                state.balances[i] = 2048 * ETH
            if name == "displace":
                for i in sorted(members(state, E + 1)[0])[:12]:
                    state.balances[i] = 2048 * ETH
                for i in range(48, 64):
                    state.balances[i] = 1100 * ETH
        if E == S_EPOCH and name != "queue_only":
            core_s, orbit_s, _ = members(state, E)
            core_n, orbit_n, _ = members(state, E + 1)
            outside = [i for i in range(64, N) if i not in orbit_s | orbit_n]
            if name == "outside":
                victims = outside[:40]
                roles = {i: "outside" for i in victims}
            else:
                core_victims = sorted(core_s)[:{"over_third": 17, "displace": 12}.get(name, 16)]
                victims = list(core_victims)
                roles = {i: "core" for i in core_victims}
                if name != "displace":
                    orbit_victim = min(i for i in orbit_s if i >= 64)
                    outside_victim = outside[0]
                    victims += [orbit_victim, outside_victim]
                    roles[orbit_victim], roles[outside_victim] = "orbit", "outside"
                    out["orbit_victim_in_next_orbit"] = orbit_victim in orbit_n
            if name == "third_exitq":
                state.earliest_exit_epoch = spec.compute_activation_exit_epoch(E) + 45
                state.exit_balance_to_consume = 0
            T_now = total_eb(state, core_s | orbit_s)
            churn = model.exit_churn(T_now, int(spec.config.CHURN_LIMIT_QUOTIENT_GLOAS),
                                     int(spec.config.MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA))
            pre_eb = [int(state.validators[i].effective_balance) for i in victims]
            pred_exit, _, _ = model.exit_epochs(pre_eb, E, churn, int(state.earliest_exit_epoch),
                                                int(state.exit_balance_to_consume),
                                                int(spec.MAX_SEED_LOOKAHEAD))
            pre_bal = {i: int(state.balances[i]) for i in victims}
            for i in victims:
                spec.slash_validator(state, spec.ValidatorIndex(i))
            exit_ok = True
            initial_ok = True
            for k, i in enumerate(victims):
                v = state.validators[i]
                w = model.withdrawable(pred_exit[k], E, D, V)
                exit_ok &= (int(v.exit_epoch), int(v.withdrawable_epoch)) == (pred_exit[k], w)
                slash_eb[i] = int(v.effective_balance)
                initial_ok &= int(state.balances[i]) == pre_bal[i] - model.initial_penalty(slash_eb[i])
            out["initial_penalties_match_model"] = initial_ok
            slashed_sum = sum(slash_eb.values())
            tracked = victims
            sl = set(victims)
            out.update(
                slashed=len(victims), slashed_eth=slashed_sum // ETH, roles={str(i): r for i, r in roles.items()},
                exit_churn_eth=churn // ETH, exits_match_model=exit_ok,
                exit_epochs={str(i): int(state.validators[i].exit_epoch) - E for i in victims},
                processing_epochs={str(i): int(state.validators[i].withdrawable_epoch) - V // 2 - E for i in victims},
                ptc_seats_rest_of_S=ptc_slashed_seats(state, E, sl, int(state.slot)),
                ptc_seats_S1=ptc_slashed_seats(state, E + 1, sl),
                core_seats_S=len(core_s & sl), core_seats_S1=len(core_n & sl),
                justified_at_S=int(state.current_justified_checkpoint.epoch),
            )
        attest(state, E)
        spec.process_slots(state, (E + 1) * SLOTS - 1)
        # Inputs of the boundary at the end of E
        pred, pre_corr_bal = {}, {}
        if tracked:
            eligible = set(int(i) for i in spec.get_eligible_validator_indices(state))
            _, orbit_prev, count_prev = members(state, E - 1)
            active = [i for i, v in enumerate(state.validators) if spec.is_active_validator(v, E)]
            brpi = model.base_reward_per_increment(total_eb(state, active))
            core_E, orbit_E, _ = members(state, E)
            T = total_eb(state, core_E | orbit_E)
            S_all = total_eb(state, active)
            for i in tracked:
                v = state.validators[i]
                eb, bal = int(v.effective_balance), int(state.balances[i])
                if i in eligible:
                    if i in orbit_prev:
                        bal -= model.flag_penalty(eb, brpi, count_prev, len(orbit_prev))
                    else:
                        bal -= model.flag_penalty(eb, brpi)
                p = int(v.withdrawable_epoch) - V // 2
                corr_S = None
                pre_corr_bal[i] = bal
                if E == p:
                    s = slashed_sum if model.in_window(S_EPOCH, p, V) else 0
                    corr = model.correlation(eb, s, T)
                    corr_S = model.correlation(eb, s, S_all)
                    bal = max(bal - corr, 0)
                pred[i] = (bal, eb, corr_S, E == p)
        if E == S_EPOCH + 1 and name != "queue_only":
            sl = set(tracked)
            out["ptc_seats_S2"] = ptc_slashed_seats(state, E + 1, sl)
        spec.process_slots(state, (E + 1) * SLOTS)
        for i, (bal, eb, corr_S, processed) in pred.items():
            max_eb = int(spec.get_max_effective_balance(state.validators[i]))
            eb_new = model.eb_update(eb, bal, max_eb)
            checks += 1
            got = (int(state.balances[i]), int(state.validators[i].effective_balance))
            if got != (bal, eb_new):
                mism += 1
                if mism < 5:
                    print("mismatch", name, E, i, got, (bal, eb_new))
            if processed:
                key = out.setdefault("processed", {})
                key[str(i)] = {"epoch_after_S": E - S_EPOCH,
                               "correlation_frac": round((pre_corr_bal[i] - got[0]) / slash_eb[i], 6),
                               "correlation_frac_if_total_were_all_active_stake": round(corr_S / slash_eb[i], 6),
                               "total_loss_frac": round(1 - got[0] / (slash_eb[i] + 0.0), 6),
                               "balance_left_gwei": got[0]}
        Enew = E + 1
        if Enew >= S_EPOCH - 1:
            core_next, _, _ = members(state, Enew + 1)
            log = out.setdefault("core_log", [])
            core_prev, _, _ = members(state, Enew)
            log.append({"epoch": Enew + 1, "entered": sorted(core_next - core_prev),
                        "left": sorted(core_prev - core_next), "size": len(core_next),
                        "core_eth": total_eb(state, core_next) // ETH,
                        "core_entry_balance_eth": int(state.core_entry_balance) / ETH,
                        "justified": int(state.current_justified_checkpoint.epoch),
                        "finalized": int(state.finalized_checkpoint.epoch)})
        if name == "queue_only" and all(
                i in members(state, Enew + 1)[0] for i in queued):
            out["queue_all_in_core_from_epoch"] = Enew + 1
            break
        if Enew >= S_EPOCH + epochs_after:
            break
    out["model_checks"], out["model_mismatches"] = checks, mism
    out["seconds"] = round(time.time() - t0)
    return out, state, tracked, slash_eb


results = []
for sc in SCENARIOS:
    after = 4 if args.preset == "mainnet" else (115 if sc == "third_exitq" else 65)
    r, final_state, tracked, slash_eb = run(sc, after)
    print(json.dumps({k: v for k, v in r.items() if k != "core_log"}, indent=None)[:3000], flush=True)
    results.append(r)

if args.preset == "mainnet":
    # The correlation penalty at mainnet constants, on the state 4 epochs after the
    # slashing, with the inherited tests' shortcut: withdrawable_epoch moved to
    # current + EPOCHS_PER_SLASHINGS_VECTOR // 2, then process_slashings.
    st = copy.deepcopy(final_state)
    E = int(spec.get_current_epoch(st))
    core_E, orbit_E, _ = members(st, E)
    T = total_eb(st, core_E | orbit_E)
    S_all = total_eb(st, [i for i, v in enumerate(st.validators) if spec.is_active_validator(v, E)])
    for i in tracked:
        st.validators[i].withdrawable_epoch = spec.Epoch(E + V // 2)
    before = {i: int(st.balances[i]) for i in tracked}
    spec.process_slashings(st)
    slashed_sum = sum(int(x) for x in st.slashings)
    ok = all(before[i] - int(st.balances[i]) ==
             min(before[i], model.correlation(int(st.validators[i].effective_balance), slashed_sum, T))
             for i in tracked)
    results[0]["mainnet_process_slashings"] = {
        "attesting_set_eth": T // ETH, "all_active_eth": S_all // ETH, "slashed_eth": slashed_sum // ETH,
        "matches_model_on_attesting_set": ok,
        "loss_frac": {str(i): round((before[i] - int(st.balances[i])) / slash_eb[i], 6) for i in tracked},
        "frac_if_total_were_all_active": round(
            model.correlation(1024 * ETH, slashed_sum, S_all) / (1024 * ETH), 6),
    }
    print(json.dumps(results[0]["mainnet_process_slashings"]))


path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"spec_run_{args.preset}.json")
with open(path, "w") as f:
    json.dump(results, f, indent=1)
print("wrote", os.path.basename(path))
