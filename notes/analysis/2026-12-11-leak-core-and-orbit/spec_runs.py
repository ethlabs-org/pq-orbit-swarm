"""
Run the pq-orbit pyspec through an inactivity leak on a state built here, and
check model.py's epoch step against it at every epoch for every validator.

Run from a clone of ethlabs-org/consensus-specs at
2aef45d3df72e8731ab5ae826485d18d6bd78667 after `make build`:

    .venv/bin/python <this folder>/spec_runs.py [--preset minimal|mainnet] [--epochs N] [--perturb-count]

Setup (minimal preset unless --preset mainnet; CORE_SIZE and ORBIT_SIZE are
config values, overridden as the PQ tests do):
- CORE_SIZE 48, ORBIT_SIZE 8, 256 validators: 0-47 at 1,024 ETH (the core),
  48 at 33 ETH with compounding credentials (max 2,048), 49-255 at 32 ETH.
  Orbit candidates: 208, scale 208 // 8 = 26.
- Offline from genesis: core validators 0-16 (17 of 48, 35.4% of core stake)
  and pool validators 49-88. Everyone else attests with all three flags in
  every epoch it is in the attesting set (flags set directly in
  current_epoch_participation; no blocks).
- At epoch 50 (in the leak), validator 48's balance is set to 2,048 ETH, as a
  deposit would, so it outranks every core validator: core entry should stay
  frozen until finality returns.
"""

import argparse
import csv
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--preset", default="minimal")
parser.add_argument("--epochs", type=int, default=2600)
parser.add_argument("--after", type=int, default=80, help="epochs to run after the leak ends")
parser.add_argument("--out", default=None)
parser.add_argument(
    "--perturb-count", action="store_true",
    help="feed the model one orbit candidate more than the spec: the comparison must then fail",
)
args = parser.parse_args()

if args.preset == "minimal":
    from eth_consensus_specs.pq import minimal as base
else:
    from eth_consensus_specs.pq import mainnet as base
from eth_consensus_specs.test.context import get_copy_of_spec, spec_with_config_overrides
from eth_consensus_specs.test.helpers.genesis import create_genesis_state

CORE, ORBIT, N = 48, 8, 256
spec, _ = spec_with_config_overrides(get_copy_of_spec(base), {"CORE_SIZE": CORE, "ORBIT_SIZE": ORBIT})
ETH = 10**9
balances = [1024 * ETH] * CORE + [33 * ETH] + [32 * ETH] * (N - CORE - 1)
state = create_genesis_state(
    spec=spec, validator_balances=balances, activation_threshold=spec.MIN_ACTIVATION_BALANCE
)

# Genesis puts every validator in the core; rebuild the sets of epochs 0 and 1
# with the spec's own rank and orbit draw.
for epoch in (spec.Epoch(0), spec.Epoch(1)):
    candidates = spec.get_attesting_candidates(state, epoch)
    ranked = sorted(candidates, key=lambda i: spec.get_core_rank(state, epoch, i))
    core = sorted(ranked[:CORE])
    state.attesting_sets[epoch % spec.ATTESTING_SET_EPOCHS] = spec.compute_attesting_set(
        state, epoch, core, candidates
    )
assert sorted(spec.get_attesting_set(state, 0).core) == list(range(CORE))

OFFLINE_CORE = set(range(17))
OFFLINE_POOL = set(range(49, 89))
OFFLINE = OFFLINE_CORE | OFFLINE_POOL
BIG = 48
BIG_EPOCH = 50
ALL_FLAGS = spec.ParticipationFlags(0)
for flag_index in range(len(spec.PARTICIPATION_FLAG_WEIGHTS)):
    ALL_FLAGS = spec.add_flag(ALL_FLAGS, flag_index)
assert tuple(spec.PARTICIPATION_FLAG_WEIGHTS) == model.WEIGHTS
assert spec.INACTIVITY_PENALTY_QUOTIENT_BELLATRIX == model.QUOTIENT
assert spec.config.INACTIVITY_SCORE_BIAS == model.BIAS

scores_model = [0] * N
rows = []
draws = [0] * N
mismatches = 0
checked = 0
leak_start = leak_end = None
first_justified_in_leak = None
big_entered = None
t0 = time.time()
slots = spec.SLOTS_PER_EPOCH

for _ in range(args.epochs):
    E = int(spec.get_current_epoch(state))
    if E == BIG_EPOCH:
        state.balances[BIG] = 2048 * ETH
    attesting = spec.get_attesting_set(state, E)
    for i in list(attesting.core) + list(attesting.orbit):
        if int(i) not in OFFLINE:
            state.current_epoch_participation[i] = ALL_FLAGS
    spec.process_slots(state, (E + 1) * slots - 1)
    # Inputs of the boundary at the end of E, read from the state before it
    eligible = set(int(i) for i in spec.get_eligible_validator_indices(state))
    if E >= 1:
        prev_set = spec.get_attesting_set(state, E - 1)
        orbit = set(int(i) for i in prev_set.orbit)
        count, orbit_len = int(prev_set.orbit_candidate_count), max(len(prev_set.orbit), 1)
        prev_members = [int(i) for i in prev_set.core] + sorted(orbit)
    else:
        orbit, count, orbit_len, prev_members = set(), 1, 1, []
    participated = [
        spec.has_flag(state.previous_epoch_participation[i], spec.TIMELY_TARGET_FLAG_INDEX)
        for i in range(N)
    ]
    brpi = int(spec.get_base_reward_per_increment(state))
    part_incr = sum(int(state.validators[i].effective_balance) for i in range(N) if participated[i]) // ETH
    active_incr = sum(int(state.validators[i].effective_balance) for i in prev_members) // ETH
    pre_bal = [int(b) for b in state.balances]
    pre_eb = [int(v.effective_balance) for v in state.validators]
    max_eb = [int(spec.get_max_effective_balance(v)) for v in state.validators]
    for i in orbit:
        draws[i] += 1

    spec.process_slots(state, (E + 1) * slots)

    leak = (E - 1) - int(state.finalized_checkpoint.epoch) > spec.MIN_EPOCHS_TO_INACTIVITY_PENALTY
    for i in range(N):
        if E == 0:
            continue
        bal, score = model.epoch_step(
            eb=pre_eb[i], bal=pre_bal[i], score=scores_model[i], eligible=i in eligible,
            in_orbit=i in orbit, participated=participated[i], leak=leak, brpi=brpi,
            part_incr=part_incr, active_incr=active_incr, count=count + int(args.perturb_count), orbit_len=orbit_len,
        )
        eb = model.effective_balance_update(pre_eb[i], bal, max_eb[i])
        scores_model[i] = score
        checked += 1
        if (bal, score, eb) != (
            int(state.balances[i]), int(state.inactivity_scores[i]), int(state.validators[i].effective_balance)
        ):
            mismatches += 1
            if mismatches < 10:
                print("mismatch", E, i, bal, int(state.balances[i]), score, int(state.inactivity_scores[i]), eb,
                      int(state.validators[i].effective_balance))
    if leak and leak_start is None:
        leak_start = E
    justified = int(state.current_justified_checkpoint.epoch)
    if leak_start is not None and first_justified_in_leak is None and justified > 0:
        first_justified_in_leak = (E, justified)
    if leak_start is not None and leak_end is None and not spec.is_in_inactivity_leak(state):
        leak_end = int(spec.get_current_epoch(state))
    core_now = set(int(i) for i in spec.get_attesting_set(state, spec.get_current_epoch(state)).core)
    if BIG in core_now and big_entered is None:
        big_entered = int(spec.get_current_epoch(state))
    core_eb = sum(int(state.validators[i].effective_balance) for i in core_now)
    online_eb = sum(int(state.validators[i].effective_balance) for i in core_now if i not in OFFLINE)
    loss_core = sum(1024 * ETH - int(state.balances[i]) for i in OFFLINE_CORE) / len(OFFLINE_CORE)
    loss_pool = sum(32 * ETH - int(state.balances[i]) for i in OFFLINE_POOL) / len(OFFLINE_POOL)
    rows.append([
        E + 1, int(leak), justified, int(state.finalized_checkpoint.epoch), core_eb // ETH, online_eb // ETH,
        len(core_now), int(BIG in core_now), round(loss_core / (1024 * ETH), 9), round(loss_pool / (32 * ETH), 9),
        round(sum(draws[i] for i in OFFLINE_POOL) / len(OFFLINE_POOL), 3), brpi,
    ])
    if E % 200 == 0:
        print(f"epoch {E + 1} leak={leak} justified={justified} core {online_eb // ETH}/{core_eb // ETH} "
              f"mismatches={mismatches} {time.time() - t0:.0f}s", flush=True)
    if leak_end is not None and spec.get_current_epoch(state) >= leak_end + args.after:
        break

out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), f"spec_run_{args.preset}.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["epoch", "leak", "justified", "finalized", "core_eb_eth", "core_online_eb_eth", "core_size",
                "big_in_core", "offline_core_loss_frac", "offline_pool_loss_frac", "offline_pool_mean_draws",
                "base_reward_per_increment"])
    w.writerows(rows)

print(f"preset={args.preset} checked={checked} validator-epochs mismatches={mismatches}")
print(f"leak from epoch {leak_start}; first justification in leak {first_justified_in_leak}; leak over at {leak_end}")
print(f"validator {BIG} (2,048 ETH from epoch {BIG_EPOCH}) entered the core at epoch {big_entered}")
print(f"elapsed {time.time() - t0:.0f}s; wrote {os.path.basename(out)}")
