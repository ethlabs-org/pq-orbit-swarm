"""Many epochs of the spec's own epoch processing, with the orbit redrawn by the spec each epoch.

Minimal preset with CORE_SIZE = 16 and ORBIT_SIZE = 8 (config overrides). 16 core validators at
8,192 ETH and 120 candidates outside the core (60 at 32 ETH, 60 at 256 ETH), so C/K = 15. No blocks:
before each epoch the script sets the participation flags of the members of that epoch's attesting
set that attest, as included attestations would, and process_slots runs the spec's epoch processing
(justification, rewards, effective balances, the attesting-set update that draws the orbit).

Behaviours, in each balance class:
  online   attests whenever it is in the attesting set
  offline  never attests
  p90      attests with probability 0.9 each time it is in the set

It reports, per class and behaviour, income per ETH-epoch (balance change over the sum of effective
balances held) against the core's online 8,192-ETH validators, and the spread across validators
against the binomial draw model. Writes redraw_run.csv. Rerun: python redraw_run.py [epochs]
"""
import csv
import random
import statistics
import sys

from eth_consensus_specs.pq import minimal as base_spec
from eth_consensus_specs.test.context import get_copy_of_spec, spec_with_config_overrides
from eth_consensus_specs.test.helpers.genesis import create_genesis_state
from eth_consensus_specs.utils import xmss
from state_builder import ETH, all_flags, compounding_credentials

CORE, ORBIT = 16, 8
spec, _ = spec_with_config_overrides(get_copy_of_spec(base_spec), {"CORE_SIZE": CORE, "ORBIT_SIZE": ORBIT})


def setup():
    xmss.xmss_active = False
    balances = [8192] * CORE + [32] * 60 + [256] * 60
    state = create_genesis_state(spec, [eth * ETH for eth in balances], spec.MIN_ACTIVATION_BALANCE)
    for i, eth in enumerate(balances):
        v = state.validators[i]
        v.withdrawal_credentials = (
            compounding_credentials(spec, 8192)
            if eth > 32
            else spec.ETH1_ADDRESS_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x22" * 20
        )
        v.effective_balance = eth * ETH
    core = list(range(CORE))
    candidates = spec.get_attesting_candidates(state, spec.GENESIS_EPOCH)
    for epoch in (spec.GENESIS_EPOCH, spec.GENESIS_EPOCH + 1):
        state.attesting_sets[epoch % spec.ATTESTING_SET_EPOCHS] = spec.compute_attesting_set(
            state, spec.Epoch(epoch), core, candidates
        )
    behaviour = {}
    for start in (0, CORE, CORE + 60):
        n = CORE if start == 0 else 60
        idx = list(range(start, start + n))
        if start == 0:
            behaviour.update({i: "online" for i in idx[:14]})
            behaviour[idx[14]] = "offline"
            behaviour[idx[15]] = "p90"
        else:
            behaviour.update({i: "online" for i in idx[:40]})
            behaviour.update({i: "offline" for i in idx[40:50]})
            behaviour.update({i: "p90" for i in idx[50:]})
    return state, balances, behaviour


def main(epochs=1200, warmup=10):
    state, balances, behaviour = setup()
    rng = random.Random(7)
    flags = all_flags(spec)
    n = len(balances)
    draws = [0] * n
    income = [0] * n
    eth_epochs = [0] * n
    leak_epochs = 0
    scale_seen = set()
    for e in range(epochs):
        assert spec.get_current_epoch(state) == e
        att = spec.get_attesting_set(state, spec.Epoch(e))
        if e >= 1:
            scale_seen.add((int(att.orbit_candidate_count), len(att.orbit)))
        members = list(att.core) + list(att.orbit)
        for i in members:
            b = behaviour[i]
            attests = b == "online" or (b == "p90" and rng.random() < 0.9)
            state.current_epoch_participation[i] = flags if attests else spec.ParticipationFlags(0)
        pre = [int(x) for x in state.balances]
        eff = [int(v.effective_balance) for v in state.validators]
        leak = spec.is_in_inactivity_leak(state)
        prev_orbit = list(spec.get_attesting_set(state, spec.Epoch(e - 1)).orbit) if e >= 1 else []
        spec.process_slots(state, spec.compute_start_slot_at_epoch(spec.Epoch(e + 1)))
        # Rewards processed at the end of epoch e are for epoch e - 1
        if e >= warmup + 1:
            for i in prev_orbit:
                draws[i] += 1
            leak_epochs += int(leak)
            for i in range(n):
                income[i] += int(state.balances[i]) - pre[i]
                eth_epochs[i] += eff[i] // ETH
    counted = epochs - warmup - 1
    ref = [i for i in range(CORE) if behaviour[i] == "online"]
    ref_yield = sum(income[i] for i in ref) / sum(eth_epochs[i] for i in ref)
    C, K = 120, ORBIT
    rows = []
    for label, lo, hi in (("core 8192", 0, CORE), ("outside 32", CORE, CORE + 60), ("outside 256", CORE + 60, CORE + 120)):
        for b in ("online", "offline", "p90"):
            idx = [i for i in range(lo, hi) if behaviour[i] == b]
            ratios = [income[i] / eth_epochs[i] / ref_yield for i in idx]
            mean = statistics.fmean(ratios)
            sd = statistics.pstdev(ratios) if len(ratios) > 1 else 0.0
            d = [draws[i] for i in idx]
            # Per draw: income per ETH-epoch over the draw rate, i.e. pay per draw over C/K core epochs
            per_draw = (
                statistics.fmean(r * counted * K / C / draws[i] for r, i in zip(ratios, idx))
                if lo >= CORE else mean
            )
            row = {
                "class": label,
                "behaviour": b,
                "validators": len(idx),
                "epochs_counted": counted,
                "mean_draws": f"{statistics.fmean(d):.1f}",
                "expected_draws": f"{counted * K / C:.1f}" if lo >= CORE else "-",
                "income_per_eth_epoch_vs_core_online": f"{mean:.4f}",
                "per_draw_vs_core_epochs": f"{per_draw:.4f}",
                "sd_across_validators": f"{sd:.4f}",
                "binomial_sd": f"{((1 - K / C) / (counted * K / C)) ** 0.5:.4f}" if lo >= CORE else "0",
            }
            rows.append(row)
            print(row)
    print("reference core yield per ETH-epoch (Gwei):", ref_yield, "leak epochs:", leak_epochs, "scales:", scale_seen)
    with open("redraw_run.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1200)
