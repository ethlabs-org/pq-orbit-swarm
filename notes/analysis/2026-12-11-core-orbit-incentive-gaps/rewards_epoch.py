"""One epoch of the spec's process_rewards_and_penalties on constructed mainnet-stake states.

For each population (C/K = 323.6, 145.6, 44.7) and two participation levels, it reports what the
spec pays a core member and an orbit member per epoch, the yearly yield per ETH that implies (an orbit
member is drawn with probability K/C each epoch), and how far the spec's integer arithmetic falls
below the exact rational value. Writes rewards_epoch.csv.
"""
import csv
import random
from fractions import Fraction

from eth_consensus_specs.pq import mainnet as spec
from state_builder import EPOCHS_PER_YEAR, ETH, POPULATIONS, all_flags, build_state, use_token_cache_keys

use_token_cache_keys(spec)

FLAGS = range(len(spec.PARTICIPATION_FLAG_WEIGHTS))


def run(population, participation):
    state, core, orbit, _ = build_state(spec, population)
    K = len(orbit)
    C = int(spec.get_attesting_set(state, spec.get_previous_epoch(state)).orbit_candidate_count)
    rng = random.Random(1)
    flags = all_flags(spec)
    cut = next(i for i in core if state.validators[i].effective_balance < 8192 * ETH)
    # Measured validators: (label, index, attests)
    probes = [
        ("core 8192 ETH", core[0], True),
        ("core 273 ETH (cut)", cut, True),
        ("orbit 32 ETH", orbit[0], True),
        ("orbit 256 ETH", orbit[-1], True),
        ("core 8192 ETH, missed", core[1], False),
        ("core 273+ ETH, missed", cut + 1, False),
        ("orbit 32 ETH, missed", orbit[1], False),
        ("orbit 256 ETH, missed", orbit[-2], False),
    ]
    forced = {index: attests for _, index, attests in probes}
    q_core, q_orbit = participation
    for index in core + orbit:
        q = q_core if index in core else q_orbit
        attests = forced.get(index, rng.random() < q)
        state.previous_epoch_participation[index] = flags if attests else spec.ParticipationFlags(0)

    pre = [int(b) for b in state.balances]
    previous = spec.get_previous_epoch(state)
    attesting = set(spec.get_active_validator_indices(state, previous))
    active_increments = spec.get_total_balance(state, attesting) // spec.EFFECTIVE_BALANCE_INCREMENT
    part_increments = [
        spec.get_total_balance(state, spec.get_unslashed_participating_indices(state, f, previous))
        // spec.EFFECTIVE_BALANCE_INCREMENT
        for f in FLAGS
    ]
    base = {index: int(spec.get_base_reward(state, index)) for _, index, _ in probes}
    per_increment = int(spec.get_base_reward_per_increment(state))
    total_stake = int(spec.get_total_active_stake(state))

    spec.process_rewards_and_penalties(state)

    rows = []
    for label, index, attests in probes:
        eth = int(state.validators[index].effective_balance) // ETH
        delta = int(state.balances[index]) - pre[index]
        scale = Fraction(C, K) if index in orbit else Fraction(1)
        if attests:
            exact = sum(
                Fraction(base[index] * int(spec.PARTICIPATION_FLAG_WEIGHTS[f]) * int(part_increments[f]),
                         int(active_increments) * 64)
                for f in FLAGS
            ) * scale
        else:
            exact = -sum(Fraction(base[index] * int(spec.PARTICIPATION_FLAG_WEIGHTS[f]), 64) for f in (0, 1)) * scale
        draw = Fraction(K, C) if index in orbit else Fraction(1)
        per_epoch_expected = delta * draw
        rows.append({
            "population": population,
            "C_over_K": f"{C / K:.2f}",
            "participation_core_orbit": f"{q_core}/{q_orbit}",
            "validator": label,
            "effective_eth": eth,
            "base_reward_gwei": base[index],
            "delta_when_attesting_set_gwei": delta,
            "exact_gwei": f"{float(exact):.3f}",
            "rounding_loss_gwei": f"{float(exact - delta):.3f}",
            "expected_per_epoch_gwei": f"{float(per_epoch_expected):.4f}",
            "yearly_yield_per_eth_pct": f"{float(per_epoch_expected) * EPOCHS_PER_YEAR / (eth * ETH) * 100:.5f}",
            "yearly_rounding_loss_eth": f"{float((exact - delta) * draw) * EPOCHS_PER_YEAR / ETH:.7f}",
            "base_reward_per_increment": per_increment,
            "total_active_stake_eth": total_stake // ETH,
            "participation_ratio_target": f"{part_increments[1] / active_increments:.6f}",
        })
    return rows


def main():
    rows = []
    for population in POPULATIONS:
        for participation in ((1.0, 1.0), (0.97, 0.90)):
            rows += run(population, participation)
    with open("rewards_epoch.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["population"], r["participation_core_orbit"], r["validator"], r["delta_when_attesting_set_gwei"],
              r["exact_gwei"], r["yearly_yield_per_eth_pct"], r["yearly_rounding_loss_eth"])


if __name__ == "__main__":
    main()
