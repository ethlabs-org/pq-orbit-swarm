"""Yearly yield per ETH, and its spread, for validators in and outside the core at mainnet sizes.

A model, not the spec: it takes the flag reward per ETH-epoch and the base reward per increment
from the spec run (rewards_epoch.csv), computes the proposer reward per block with the spec's
formula (8/64 of an epoch's base rewards over 32 slots; proposer_reward.py checks it on one slot),
and draws a year of duties:

- attestation: a core member earns the flag reward every epoch; a validator outside the core is drawn
  Binomial(epochs, K/C) times and earns C/K times the flag reward each time (spec: get_flag_index_deltas);
- proposals: each of the year's slots picks it with probability b / S (spec: proposers drawn by
  effective balance from all candidates; checked in proposer_reward.py); each proposal pays the
  consensus-layer proposer reward and an execution-layer payment drawn from 30 days of MEV-Boost
  payments (mev_payments.csv.gz, fetch_mev.py).

Full participation, no missed slots, no inactivity leak. It also prices the one gap the spec runs
cannot show: a proposer at the end of an epoch choosing, by publishing or withholding its block,
between two orbit draws for its own validators outside the core.
Writes yield_model.csv and randao_orbit.csv. Rerun: python3 yield_model.py (numpy needed).
"""
import csv
import gzip
import math

import numpy as np

EPOCHS = 365.25 * 225
SLOTS = EPOCHS * 32
STAKE = 42_580_000
K = 2048
POP_C = {"today": 662_821, "hegota": 298_223, "plateau": 91_540}
# A mid-size validator below each population's core bar (106 / 283 / 794 ETH, core-entry record)
MID = {"today": 96, "hegota": 256, "plateau": 768}
TRIALS = 100_000
rng = np.random.default_rng(2026_12_11)


def spec_inputs():
    """Per-ETH flag reward per epoch (spec run) and per-block CL proposer reward (spec formula)."""
    with open("rewards_epoch.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["participation_core_orbit"] == "1.0/1.0"]
    core = next(r for r in rows if r["population"] == "hegota" and r["validator"] == "core 8192 ETH")
    flag_per_eth_epoch = int(core["delta_when_attesting_set_gwei"]) / 8192 / 1e9  # ETH
    per_increment = int(core["base_reward_per_increment"])
    # Proposer: 8/64 of an epoch's base rewards over its 32 slots, base rewards over all stake
    cl_per_block = STAKE * per_increment * 8 / 64 / 32 / 1e9
    return flag_per_eth_epoch, cl_per_block


def mev_values():
    with gzip.open("mev_payments.csv.gz", "rt") as f:
        next(f)
        return np.array([int(line) / 1e9 for line in f])


def year(b, outside, C, flag, cl, mev, n=TRIALS):
    if outside:
        draws = rng.binomial(int(EPOCHS), K / C, n)
        att = draws * (C / K) * b * flag
    else:
        att = np.full(n, EPOCHS * b * flag)
    props = rng.poisson(SLOTS * b / STAKE, n)
    flat = mev[rng.integers(0, len(mev), int(props.sum()))]
    owner = np.repeat(np.arange(n), props)
    el = np.bincount(owner, weights=flat, minlength=n)
    return att, props * cl, el


def stats(x):
    p = np.percentile(x, [1, 5, 50, 95, 99])
    return {"mean": x.mean(), "sd": x.std(), "p1": p[0], "p5": p[1], "p50": p[2], "p95": p[3], "p99": p[4]}


def yields(flag, cl, mev):
    rows = []
    for pop, C in POP_C.items():
        mid = MID[pop]
        cases = [
            ("32 ETH outside the core", 32, True, 1),
            (f"{mid} ETH outside the core", mid, True, 1),
            (f"{mid} ETH as {mid // 32} x 32 ETH outside the core", 32, True, mid // 32),
            ("2,048 ETH in the core", 2048, False, 1),
            ("8,192 ETH in the core", 8192, False, 1),
            ("8,192 ETH as 256 x 32 ETH outside the core", 32, True, 256),
        ]
        for label, b, outside, copies in cases:
            n = TRIALS if copies == 1 else 4_000
            parts = [year(b, outside, C, flag, cl, mev, n * copies) for _ in range(1)][0]
            att, prop, el = (x.reshape(n, copies).sum(axis=1) for x in parts)
            eth = b * copies
            for what, x in (("consensus", att + prop), ("with EL", att + prop + el), ("attestation only", att)):
                s = stats(x / eth * 100)
                rows.append({"population": pop, "C_over_K": f"{C / K:.1f}", "validator": label, "income": what,
                             **{k: f"{v:.3f}" for k, v in s.items()}})
    return rows


def best_of_two(sd_value, cl, mev, m=400_000):
    """Expected gain per opportunity of choosing between two independent outcomes whose difference
    has standard deviation sd_value (ETH), at the price of a withheld block, and how often it pays."""
    diff = rng.normal(0, sd_value, m)
    block = cl + mev[rng.integers(0, len(mev), m)]
    gain = np.maximum(diff - block, 0)
    return gain.mean(), (gain > 0).mean()


def randao(flag, cl, mev):
    """An entity holding a share sigma of all stake proposes the last slot of an epoch with
    probability sigma. Its block's RANDAO reveal fixes the seed of the orbit two epochs ahead, so by
    publishing or withholding it chooses between two orbit draws. Its validators outside the core,
    N of balance b, hold hypergeometric(C, N, K) seats under each seed, independently; one draw pays
    C/K * b times the flag reward per ETH. It withholds when the better draw beats the block's value
    (the CL proposer reward plus an EL payment drawn from the data). The normal approximation of the
    difference is used. A holder keeps all of its stake outside the core, up to half of what the
    population holds there. Yearly gain is compared with the expected income of its stake outside the
    core and of all its stake.

    For comparison, the same method on today's sync committee (Altair to Heze, removed in PQ): 512
    seats drawn by stake once per 256 epochs, a seat paying 2/64 of 256 epochs of base rewards over
    512 seats; the entity's seats are Binomial(512, sigma)."""
    rows = []
    income_per_eth = EPOCHS * flag + SLOTS / STAKE * (cl + mev.mean())
    base_per_epoch = STAKE * flag * 64 / 56  # all base rewards of an epoch, ETH
    seat = 2 / 64 * base_per_epoch * 256 / 512
    for pop, C0 in POP_C.items():
        outside_total = C0 * 32.7  # stake outside the core, about 32.7 ETH a validator
        # (holder's share of all stake, its stake outside the core as a share of all stake)
        cases = [(0.01, 0.01), (0.05, 0.05), (0.20, 0.20), (0.20, 0.01)]
        for (sigma, kept), b in [(c, v) for c in cases for v in (32, MID[pop])]:
            outside = min(kept * STAKE, outside_total / 2)
            N = outside / b
            # The population counts this stake as 32-ETH validators; held in validators of b ETH
            # it is fewer candidates, so C falls.
            C = C0 - outside / 32 + N
            v = C / K * b * flag
            # The orbit is K drawn from C without replacement: hypergeometric seats, independent
            # under the two seeds
            sd = math.sqrt(2 * N * K / C * (1 - K / C) * (C - N) / (C - 1)) * v
            per_opp, rate = best_of_two(sd, cl, mev)
            per_year = per_opp * EPOCHS * sigma
            s_sd = math.sqrt(2 * 512 * sigma * (1 - sigma)) * seat
            s_opp, s_rate = best_of_two(s_sd, cl, mev)
            s_year = s_opp * EPOCHS / 256 * sigma
            rows.append({
                "population": pop, "C_over_K": f"{C / K:.1f}", "stake_share_pct": f"{sigma * 100:.0f}",
                "outside_core_eth": f"{outside:.0f}", "validator_eth": b, "validators_outside_core": f"{N:.0f}",
                "draw_value_eth": f"{v:.5f}", "sd_of_choice_eth": f"{sd:.4f}",
                "withhold_rate_pct": f"{rate * 100:.2f}", "gain_per_last_slot_eth": f"{per_opp:.5f}",
                "gain_per_year_eth": f"{per_year:.1f}",
                "gain_pct_of_outside_income": f"{per_year / (outside * income_per_eth) * 100:.3f}",
                "gain_pct_of_all_income": f"{per_year / (sigma * STAKE * income_per_eth) * 100:.4f}",
                "sync_today_gain_per_year_eth": f"{s_year:.1f}",
                "sync_today_gain_pct_of_all_income": f"{s_year / (sigma * STAKE * income_per_eth) * 100:.4f}",
            })
    return rows


def write(name, rows):
    with open(name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    flag, cl = spec_inputs()
    mev = mev_values()
    print(f"flag reward per ETH-epoch {flag * 1e9:.2f} Gwei, CL per block {cl:.5f} ETH, "
          f"EL blocks {len(mev)}, mean {mev.mean():.5f}, median {np.median(mev):.5f}")
    y = yields(flag, cl, mev)
    write("yield_model.csv", y)
    for r in y:
        print(r)
    rr = randao(flag, cl, mev)
    write("randao_orbit.csv", rr)
    for r in rr:
        print(r)


if __name__ == "__main__":
    main()
