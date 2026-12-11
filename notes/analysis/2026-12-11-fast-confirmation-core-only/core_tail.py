#!/usr/bin/env python3
"""Tail of the Byzantine share of the core's part of a slot committee.

Run: python3 core_tail.py > core_tail.out.md        (Python 3.10+, standard library only)

What the spec does (pq-orbit, specs/_features/pq/fork-choice.md)
- An epoch's attesting set is the core (CORE_SIZE seats) and the orbit (ORBIT_SIZE seats). The
  set is shuffled by count into SLOTS_PER_EPOCH slots, so a window of k slots of one epoch holds
  k * (CORE_SIZE + ORBIT_SIZE) / SLOTS_PER_EPOCH seats drawn without replacement.
- Fast confirmation weighs a window with compute_committee_weight_between_slots, which keeps the
  members that are in get_fork_choice_indices (the core) and adds their effective balances. Orbit
  members take seats and carry no weight.
- compute_adversarial_weight allows the Byzantine validators CONFIRMATION_BYZANTINE_THRESHOLD = 25%
  of that weight.

Model
- Validators fall in classes of equal balance; a class is Byzantine or honest. The Byzantine
  validators hold the share beta of the core's stake.
- A window "fails" when the Byzantine weight in it is strictly more than 25% of the window's
  core weight. Assumption 2 of the fast confirmation paper, as EthLib states it, allows "at
  most", so this is the event that the assumption is false for the window. It is not yet a reorg.
- The count of each class in a window is multivariate hypergeometric. The script sums that
  distribution over the failing region: no sampling. Probabilities are computed in floating point
  from log-gamma; check_exact() recomputes cells with integer binomials and fractions, and
  check_sampling() simulates the draw for two cells.
- Expected failing windows a year = P(fail) * windows a year (one window starts at each slot).

Baseline: Heze on mainnet, where every active validator attests once an epoch and counts.
"""

from __future__ import annotations

import math
from fractions import Fraction

SECONDS_PER_SLOT = 12
SLOTS_PER_YEAR = int(365.25 * 86400 / SECONDS_PER_SLOT)  # 2,629,800
CORE_SIZE = 6144
ORBIT_SIZE = 2048
MAX_EB = 8192  # ETH, MAX_EFFECTIVE_BALANCE_PQ
THETA = Fraction(25, 100)  # CONFIRMATION_BYZANTINE_THRESHOLD
SLOTS_PER_EPOCH = {"mainnet": 32, "minimal": 8}

# Stake of the core in the three populations of the swarm's records (a third of the core is
# 4.08M / 11.22M / 13.29M ETH, notes/analysis/2026-12-10-design-overview.md), and the snapshot's
# total active stake.
CORE_STAKE = {"today": 12_240_000, "Hegota": 33_660_000, "plateau": 39_870_000}
TOTAL_STAKE = 43_850_000
BETAS = [0.10, 0.12, 0.14, 0.15, 0.16, 0.18, 0.20, 0.22, 0.24, 0.25, 0.26, 0.28, 0.30, 0.33]

NEG_INF = float("-inf")


def lcomb(n: int, k: int) -> float:
    if k < 0 or k > n:
        return NEG_INF
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


class Population:
    """Byzantine seats at one balance, honest classes, and seats that carry no weight."""

    def __init__(self, name, n_adv, b_adv, honest, weightless=0):
        self.name = name
        self.n_adv = int(n_adv)
        self.b_adv = Fraction(b_adv)
        # honest: list of (count, balance); balances may be fractions
        self.honest = [(int(c), Fraction(b)) for c, b in honest if c > 0]
        self.weightless = int(weightless)

    @property
    def seats(self) -> int:
        return self.n_adv + sum(c for c, _ in self.honest) + self.weightless

    @property
    def stake(self) -> Fraction:
        return self.n_adv * self.b_adv + sum(c * b for c, b in self.honest)

    @property
    def beta(self) -> float:
        return float(self.n_adv * self.b_adv / self.stake)


def hyper_cdf(pool: int, good: int, draws: int, x: int) -> float:
    """P(X <= x) for X the number of `good` among `draws` drawn from `pool` without replacement.

    Sums the shorter side outward from x by the ratio of consecutive terms, and stops once a term
    no longer changes the sum."""
    lo, hi = max(0, draws - (pool - good)), min(draws, good)
    if x >= hi:
        return 1.0
    if x < lo:
        return 0.0
    mode = (draws + 1) * (good + 1) // (pool + 2)
    bad = pool - good
    if x < mode:
        # lower tail: x, x - 1, ...
        t = lcomb(good, x) + lcomb(bad, draws - x) - lcomb(pool, draws)
        term = math.exp(t) if t > -745.0 else 0.0
        if term == 0.0:
            return 0.0
        total = term
        h = x
        while h > lo:
            # p(h - 1) / p(h)
            term *= h * (bad - draws + h) / ((good - h + 1) * (draws - h + 1))
            h -= 1
            total += term
            if term < total * 1e-17:
                break
        return total
    # upper tail: x + 1, x + 2, ...
    h = x + 1
    t = lcomb(good, h) + lcomb(bad, draws - h) - lcomb(pool, draws)
    term = math.exp(t) if t > -745.0 else 0.0
    total = term
    while h < hi and term > 0.0:
        # p(h + 1) / p(h)
        term *= (good - h) * (draws - h) / ((h + 1) * (bad - draws + h + 1))
        h += 1
        total += term
        if term < total * 1e-17:
            break
    return 1.0 - total


def fail_prob(pop: Population, draws: int, theta: Fraction = THETA) -> float:
    """P(Byzantine weight > theta * counted weight) among `draws` seats drawn without replacement.

    The last honest class and the seats without weight are summed in closed form: given the other
    counts, the last honest count is hypergeometric, and the window fails when it is small."""
    total = pop.seats
    assert 0 < draws <= total
    num, den = theta.numerator, theta.denominator
    # Balances as integers on a common scale
    scale = math.lcm(pop.b_adv.denominator, *(b.denominator for _, b in pop.honest))
    b_adv = int(pop.b_adv * scale)
    honest = [(c, int(b * scale)) for c, b in pop.honest]
    log_all = lcomb(total, draws)
    exp = math.exp
    p = 0.0
    k_top = min(pop.n_adv, draws)

    if len(honest) == 1:
        (c1, b1) = honest[0]
        pool = c1 + pop.weightless
        for k in range(1, k_top + 1):
            t = lcomb(pop.n_adv, k) + lcomb(pool, draws - k) - log_all
            if t < -745.0:
                continue
            # fails iff num * h * b1 < (den - num) * k * b_adv
            h_max = ((den - num) * k * b_adv - 1) // (num * b1)
            p += exp(t) * hyper_cdf(pool, c1, draws - k, h_max)
        return p

    assert len(honest) == 2, "one or two honest classes"
    (c1, b1), (c2, b2) = honest
    pool = c2 + pop.weightless
    l1 = [lcomb(c1, h) for h in range(draws + 1)]
    lp = [lcomb(pool, r) for r in range(draws + 1)]
    for k in range(1, k_top + 1):
        base_k = lcomb(pop.n_adv, k) - log_all
        budget = (den - num) * k * b_adv  # fails iff num * (h1 * b1 + h2 * b2) < budget
        h1_top = min((budget - 1) // (num * b1), c1, draws - k)
        for h1 in range(0, h1_top + 1):
            rest = draws - k - h1
            t = base_k + l1[h1] + lp[rest]
            if t < -745.0:
                continue
            h2_max = (budget - num * h1 * b1 - 1) // (num * b2)
            p += exp(t) * hyper_cdf(pool, c2, rest, h2_max)
    return p


def fail_prob_exact(pop: Population, draws: int, theta: Fraction = THETA) -> Fraction:
    """The same probability with integer binomials. One honest class only."""
    assert len(pop.honest) == 1
    (c1, b1) = pop.honest[0]
    num, den = theta.numerator, theta.denominator
    comb_adv = [math.comb(pop.n_adv, k) for k in range(draws + 1)]
    comb_hon = [math.comb(c1, h) for h in range(draws + 1)]
    comb_rest = [math.comb(pop.weightless, j) for j in range(draws + 1)]
    ways = 0
    for k in range(1, min(pop.n_adv, draws) + 1):
        bound = Fraction((den - num) * k * pop.b_adv, num * b1)
        h_max = min(math.ceil(bound) - 1, c1, draws - k)  # largest h with h < bound
        inner = 0
        for h in range(max(0, draws - k - pop.weightless), h_max + 1):
            inner += comb_hon[h] * comb_rest[draws - k - h]
        ways += comb_adv[k] * inner
    return Fraction(ways, math.comb(pop.seats, draws))


# Populations ---------------------------------------------------------------------------------


def core_equal(beta: float, core=CORE_SIZE, orbit=ORBIT_SIZE) -> Population:
    """Every core validator has the same balance."""
    n_adv = round(beta * core)
    return Population("equal balances", n_adv, 1, [(core - n_adv, 1)], orbit)


def core_heavy(beta: float, stake: int, core=CORE_SIZE, orbit=ORBIT_SIZE) -> Population:
    """Byzantine validators at 8,192 ETH; honest validators share the rest of the core's stake
    equally over the remaining seats."""
    n_adv = round(beta * stake / MAX_EB)
    n_hon = core - n_adv
    b_hon = Fraction(stake - n_adv * MAX_EB, n_hon)
    assert 0 < b_hon <= MAX_EB, (beta, stake, float(b_hon))
    return Population("Byzantine 8,192, honest equal", n_adv, MAX_EB, [(n_hon, b_hon)], orbit)


def core_mixed(beta: float, stake: int, core=CORE_SIZE, orbit=ORBIT_SIZE) -> Population:
    """Byzantine validators at 8,192 ETH; honest validators at 8,192 or 2,048 ETH, with as many
    at 8,192 as the core's stake needs."""
    n_adv = round(beta * stake / MAX_EB)
    n_hon = core - n_adv
    honest_stake = stake - n_adv * MAX_EB
    big = round((honest_stake - 2048 * n_hon) / (MAX_EB - 2048))
    assert 0 <= big <= n_hon, (beta, stake, big)
    return Population(
        "Byzantine 8,192, honest 8,192 or 2,048", n_adv, MAX_EB, [(big, MAX_EB), (n_hon - big, 2048)], orbit
    )


def core_unconsolidated(beta: float, core=CORE_SIZE, orbit=ORBIT_SIZE) -> Population:
    """Byzantine validators at 8,192 ETH, honest validators at 2,048 ETH: honest owners have not
    merged past today's cap."""
    # n_adv * 8192 = beta * S and (core - n_adv) * 2048 = (1 - beta) * S
    n_adv = round(core * beta / (beta + 4 * (1 - beta)))
    return Population("Byzantine 8,192, honest 2,048", n_adv, MAX_EB, [(core - n_adv, 2048)], orbit)


def whole_set(beta: float, stake: int, b_adv: int, b_hon: int) -> Population:
    """Heze: every active validator is in one committee an epoch and counts."""
    n_adv = int(beta * stake // b_adv)
    n_hon = int((1 - beta) * stake // b_hon)
    return Population(f"whole set, Byzantine {b_adv}, honest {b_hon}", n_adv, b_adv, [(n_hon, b_hon)])


# Tables --------------------------------------------------------------------------------------


def draws_of(pop: Population, slots_per_epoch: int, window: int = 1) -> int:
    return pop.seats * window // slots_per_epoch


def largest_beta(make, slots_per_epoch: int, per_year: float, window: int = 1) -> float:
    """Largest Byzantine share with at most `per_year` expected failing windows a year.

    Bisection on beta; `make(beta)` rounds to whole validators, so the answer is exact to one
    validator. It assumes the tail grows with beta, which holds up to lattice steps."""
    lo, hi = 0.0, float(THETA)
    for _ in range(18):
        mid = (lo + hi) / 2
        pop = make(mid)
        rate = fail_prob(pop, draws_of(pop, slots_per_epoch, window)) * SLOTS_PER_YEAR
        if rate <= per_year:
            lo = mid
        else:
            hi = mid
    return make(lo).beta


def fmt_p(p: float) -> str:
    # a sum whose terms all underflow prints as 0: below about 1e-300
    return "<1e-300" if p == 0 else f"{p:.2e}"


def fmt_rate(p: float) -> str:
    r = p * SLOTS_PER_YEAR
    if r == 0:
        return "<1e-293"
    if r >= 100:
        return f"{r:,.0f}"
    if r >= 0.01:
        return f"{r:.2g}"
    return f"{r:.1e}"


def table(headers, rows) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] + ["---:"] * (len(headers) - 1)) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def core_models(preset_slots: int):
    return [
        ("Equal balances", core_equal),
        ("Byz. 8,192, honest equal, plateau", lambda b: core_heavy(b, CORE_STAKE["plateau"])),
        ("Byz. 8,192, honest equal, Hegota", lambda b: core_heavy(b, CORE_STAKE["Hegota"])),
        ("Byz. 8,192, honest 8,192 or 2,048, Hegota", lambda b: core_mixed(b, CORE_STAKE["Hegota"])),
        ("Byz. 8,192, honest 2,048", core_unconsolidated),
    ]


def baseline_models():
    return [
        ("Heze: all 32 ETH", lambda b: whole_set(b, TOTAL_STAKE, 32, 32)),
        ("Heze: all 2,048", lambda b: whole_set(b, TOTAL_STAKE, 2048, 2048)),
        ("Heze: Byz. 2,048, honest 32", lambda b: whole_set(b, TOTAL_STAKE, 2048, 32)),
    ]


def check_exact() -> None:
    worst = 0.0
    cells = 0
    for slots in (32, 8):
        for beta in (0.10, 0.16, 0.20, 0.25, 0.33):
            for make in (core_equal, lambda b: core_heavy(b, CORE_STAKE["Hegota"]), core_unconsolidated):
                pop = make(beta)
                n = draws_of(pop, slots)
                exact = fail_prob_exact(pop, n)
                approx = fail_prob(pop, n)
                if exact == 0:
                    assert approx == 0
                    continue
                err = abs(approx / float(exact) - 1) if float(exact) > 0 else abs(approx)
                # below 1e-300 the float sum underflows; such cells print as 0
                if float(exact) > 1e-280:
                    worst = max(worst, err)
                    cells += 1
    assert worst < 1e-8, worst
    print(f"Exact check: {cells} cells recomputed with integer binomials; largest relative error "
          f"{worst:.1e}.\n")


def check_sampling(trials: int = 60_000) -> None:
    """Two cells against a direct simulation of the draw, with a fixed seed."""
    import random

    rng = random.Random(119)
    rows = []
    for name, pop in (
        ("Equal balances, beta 20%", core_equal(0.20)),
        ("Byzantine 8,192, honest equal, Hegota, beta 20%", core_heavy(0.20, CORE_STAKE["Hegota"])),
    ):
        (c1, b1) = pop.honest[0]
        seats = [0] * pop.n_adv + [1] * c1 + [2] * pop.weightless
        draws = draws_of(pop, 32)
        fails = 0
        for _ in range(trials):
            drawn = rng.sample(seats, draws)
            byzantine = drawn.count(0) * pop.b_adv
            honest = drawn.count(1) * b1
            if byzantine > THETA * (byzantine + honest):
                fails += 1
        share = fails / trials
        error = 2 * math.sqrt(share * (1 - share) / trials)
        rows.append([name, fmt_p(fail_prob(pop, draws)), f"{share:.4f} ± {error:.4f}"])
    print(f"Sampling check: {trials:,} simulated slots a cell, seed 119, two standard errors.\n")
    print(table(["Cell (mainnet, one slot)", "Summed", "Simulated"], rows))
    print()


def check_starting_point() -> None:
    """tails.py of the committee-security record: theta 25%, one slot, 34,406,400 ETH, failure
    counted as share >= theta. Rerun here with >= by nudging theta down."""
    eps = Fraction(1, 10**12)
    stake = 34_406_400
    rows = []
    for name, b_adv, b_hon, published in (
        ("all 32 ETH", 32, 32, "23.86%"),
        ("all 2,048 ETH", 2048, 2048, "16.58%"),
        ("Byzantine 2,048, honest 32", 2048, 32, "17.74%"),
        ("Byzantine 32, honest 2,048", 32, 2048, "20.36%"),
    ):
        lo, hi = 0.0, 0.25
        for _ in range(40):
            mid = (lo + hi) / 2
            pop = whole_set(mid, stake, b_adv, b_hon)
            if fail_prob(pop, pop.seats // 32, THETA - eps) * SLOTS_PER_YEAR <= 1.0:
                lo = mid
            else:
                hi = mid
        rows.append([name, f"{100 * lo:.2f}%", published])
    print("## Check against the starting point\n")
    print("Largest Byzantine share with at most one failing slot a year, whole-set committees, "
          "34,406,400 ETH, failure counted at a share of 25% or more as in "
          "`2026-12-10-committee-security/tails.py`.\n")
    print(table(["Balances", "This script", "Record (section 1)"], rows))
    print()


def main() -> None:
    print("# Output of core_tail.py\n")
    print(f"Slots a year: {SLOTS_PER_YEAR:,}. CORE_SIZE {CORE_SIZE:,}, ORBIT_SIZE {ORBIT_SIZE:,}. "
          "A window fails when the Byzantine share of its counted weight is above 25%. "
          "beta is the Byzantine share of the counted stake: the core's under pq-orbit, all active "
          "stake under Heze.\n")
    check_exact()
    check_sampling()
    check_starting_point()

    for preset in ("mainnet", "minimal"):
        slots = SLOTS_PER_EPOCH[preset]
        seats = (CORE_SIZE + ORBIT_SIZE) // slots
        print(f"## T1 ({preset}). One slot: P(fail) and expected failing slots a year\n")
        print(f"{slots} slots an epoch, {seats} seats a slot, {CORE_SIZE // slots} of them core on "
              "average. Each cell: probability (failing slots a year). A year is 2,629,800 slots "
              "on both presets, so that the presets compare; minimal's own slots are shorter.\n")
        models = core_models(slots)
        rows = []
        for beta in BETAS:
            row = [f"{100 * beta:.0f}%"]
            for _, make in models:
                pop = make(beta)
                p = fail_prob(pop, draws_of(pop, slots))
                row.append(f"{fmt_p(p)} ({fmt_rate(p)})")
            rows.append(row)
        print(table(["beta"] + [name for name, _ in models], rows))
        print()

    print("## T2. Baseline: Heze whole-set committees on mainnet, one slot\n")
    print(f"{TOTAL_STAKE:,} ETH active, 32 slots an epoch. Each cell: probability (failing slots a year).\n")
    rows = []
    for beta in BETAS:
        row = [f"{100 * beta:.0f}%"]
        for _, make in baseline_models():
            pop = make(beta)
            p = fail_prob(pop, draws_of(pop, 32))
            row.append(f"{fmt_p(p)} ({fmt_rate(p)})")
        rows.append(row)
    print(table(["beta"] + [name for name, _ in baseline_models()], rows))
    print()

    print("## T3. Largest beta with at most one failing slot a year, and a century\n")
    print("Margin lost = 25% less the largest beta. One slot.\n")
    rows = []
    for name, make in baseline_models():
        a1 = largest_beta(make, 32, 1.0)
        a100 = largest_beta(make, 32, 0.01)
        rows.append([name, f"{100 * a1:.2f}%", f"{100 * (0.25 - a1):.2f} pp",
                     f"{100 * a100:.2f}%", f"{100 * (0.25 - a100):.2f} pp"])
    for preset in ("mainnet", "minimal"):
        slots = SLOTS_PER_EPOCH[preset]
        for name, make in core_models(slots):
            a1 = largest_beta(make, slots, 1.0)
            a100 = largest_beta(make, slots, 0.01)
            rows.append([f"pq-orbit {preset}: {name}", f"{100 * a1:.2f}%", f"{100 * (0.25 - a1):.2f} pp",
                         f"{100 * a100:.2f}%", f"{100 * (0.25 - a100):.2f} pp"])
    print(table(["Committees", "beta, 1 a year", "Margin lost", "beta, 1 a century", "Margin lost"], rows))
    print()

    print("## T4. Windows of k slots of one epoch (mainnet), largest beta with at most one failing window a year\n")
    print("A window of a whole epoch (k = 32) holds the whole core, so it fails only if beta is above 25%.\n")
    rows = []
    picks = [
        ("Equal balances", core_equal),
        ("Byz. 8,192, honest equal, Hegota", lambda b: core_heavy(b, CORE_STAKE["Hegota"])),
        ("Byz. 8,192, honest 2,048", core_unconsolidated),
    ]
    for k in (1, 2, 4, 8):
        row = [str(k)]
        for _, make in picks:
            a1 = largest_beta(make, 32, 1.0, k)
            row.append(f"{100 * a1:.2f}% ({100 * (0.25 - a1):.2f} pp)")
        rows.append(row)
    print(table(["k"] + [name for name, _ in picks], rows))
    print()

    print("## T5. With and without the orbit's seats (mainnet, one slot, equal balances)\n")
    print("The orbit takes a quarter of each committee's seats and none of the weight, so the number of "
          "counted members in a slot varies. Without the orbit each slot would hold exactly 192 core members.\n")
    rows = []
    for beta in (0.10, 0.15, 0.20, 0.25):
        with_orbit = core_equal(beta)
        without = core_equal(beta, orbit=0)
        rows.append([f"{100 * beta:.0f}%", fmt_p(fail_prob(with_orbit, 256)), fmt_p(fail_prob(without, 192))])
    print(table(["beta", "Core and orbit shuffled together", "Core alone"], rows))
    print()

    print("## T6. Test-sized registries, one slot, equal balances\n")
    print("The default test state has 8 validators a slot (64 on minimal, 256 on mainnet), all in the core, "
          "and no orbit. The inherited tests use it.\n")
    rows = []
    for beta in (0.10, 0.20, 0.25, 0.33):
        row = [f"{100 * beta:.0f}%"]
        for preset, n in (("minimal", 64), ("mainnet", 256)):
            pop = core_equal(beta, core=n, orbit=0)
            row.append(f"{fmt_p(fail_prob(pop, n // SLOTS_PER_EPOCH[preset]))} ({pop.n_adv} of {n})")
        rows.append(row)
    print(table(["beta", "minimal, 64 validators", "mainnet, 256 validators"], rows))
    print()

    print("## T7. The same Byzantine stake as a share of all active stake\n")
    print("Fork choice counts the core only, so Byzantine validators inside the core hold a larger share of "
          "the counted stake than of all stake. beta of the core is beta times the core's share of all stake.\n")
    rows = []
    for name, stake in CORE_STAKE.items():
        share = stake / TOTAL_STAKE
        rows.append([name, f"{stake / 1e6:.2f}M", f"{100 * share:.1f}%", f"{100 * 0.25 * share:.1f}%",
                     f"{100 * 0.25 / share:.1f}%" if 0.25 / share < 1 else "more than all of the core"])
    print(table(["Population", "Core stake (ETH)", "Core share of stake",
                 "25% of the core, as a share of all stake",
                 "25% of all stake inside the core, as a share of the core"], rows))


if __name__ == "__main__":
    main()
