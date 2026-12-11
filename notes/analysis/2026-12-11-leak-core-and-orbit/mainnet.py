"""
Mainnet-size figures for the record, from model.py (checked against the pyspec
by spec_runs.py). Standard library only; about a minute on one core.

    python3 mainnet.py > mainnet_output.txt

Inputs: 42.58M ETH of active stake (base reward 310 Gwei per ETH per epoch),
orbit of 2,048, and four counts of candidates outside the core: the plateau,
the Hegota forecast and "today, merged" populations of the rewards and
core-entry records, and about 1M validators as in the task (1,000,000 less
the core of 6,144).
"""

import random
import sys

import model
from model import EPOCHS_PER_DAY, GWEI, QUOTIENT

STAKE = 42_580_000 * GWEI
BRPI = model.base_reward_per_increment(STAKE)
K = 2048
POPULATIONS = [
    ("Plateau", 91_540),
    ("Hegota forecast", 298_223),
    ("Today, merged", 662_821),
    ("About 1M validators", 1_000_000 - 6_144),
]
DAYS = [1, 2, 3, 7, 14, 21]


def pct(x, digits=4):
    return f"{100 * x:.{digits}f}%"


def section(title):
    print()
    print("## " + title)
    print()


print(f"base reward per increment at 42.58M ETH: {BRPI} Gwei")

# ---------------------------------------------------------------------------
section("1. Offline from the first leak epoch: share of stake lost, core")

CORE_EB = 8192
core_path = model.core_offline_path(CORE_EB, 21 * EPOCHS_PER_DAY, BRPI)
core_flag_only = []
eb = bal = CORE_EB * GWEI
for _ in range(21 * EPOCHS_PER_DAY):
    bal -= (eb // GWEI * BRPI) * (15 + 27) // 64
    core_flag_only.append(bal)


def core_loss(days):
    return 1 - core_path[days * EPOCHS_PER_DAY - 1][0] / (CORE_EB * GWEI)


print("| Days of leak | Lost by then | Lost in that day | of which flag penalties | Linear rule N(N+1)/2^25 |")
print("|---:|---:|---:|---:|---:|")
for d in DAYS:
    n = d * EPOCHS_PER_DAY
    lost = core_loss(d)
    prev = core_loss(d - 1) if d > 1 else 0.0
    flags = 1 - core_flag_only[n - 1] / (CORE_EB * GWEI)
    print(f"| {d} | {pct(lost, 3)} | {pct(lost - prev, 3)} | {pct(flags, 4)} | {pct(n * (n + 1) / 2 / QUOTIENT, 3)} |")
for eb_eth in (32, 2048):
    p = model.core_offline_path(eb_eth, 14 * EPOCHS_PER_DAY, BRPI)
    print(f"check: a {eb_eth}-ETH core validator loses {pct(1 - p[7 * 225 - 1][0] / (eb_eth * GWEI), 3)} "
          f"in 7 days and {pct(1 - p[14 * 225 - 1][0] / (eb_eth * GWEI), 3)} in 14")

# ---------------------------------------------------------------------------
section("1. Offline from the first leak epoch: outside the core (status quo), share of stake")

POOL_EB = 32


def pool_dist(c, days, eb_eth=POOL_EB):
    n_epochs = days * EPOCHS_PER_DAY
    p = K / c
    pairs = []
    for n, w in model.binom_dist(n_epochs, p):
        loss = model.pool_offline_loss(eb_eth, n, c, K, BRPI) / (eb_eth * GWEI)
        pairs.append((loss, w))
    mean = sum(v * w for v, w in pairs)
    return mean, model.quantile(pairs, 0.5), model.quantile(pairs, 0.99)


def pool_inactivity_mean(c, days):
    n_epochs = days * EPOCHS_PER_DAY
    p = K / c
    return sum(model.leak_fraction_status_quo(n) * w for n, w in model.binom_dist(n_epochs, p))


print("| Population | C/K | Days | Expected loss | median | 99th percentile | inactivity part (expected) | "
      "core / outside (expected) | (K/C)^2 rule's ratio |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for name, c in POPULATIONS:
    for d in (1, 2, 7, 14):
        mean, med, p99 = pool_dist(c, d)
        inact = pool_inactivity_mean(c, d)
        print(f"| {name} | {c / K:.1f} | {d} | {pct(mean, 4)} | {pct(med, 4)} | {pct(p99, 4)} | {pct(inact, 5)} | "
              f"{core_loss(d) / mean:,.0f} | {(c / K) ** 2:,.0f} |")

print()
print("Flag penalties alone (expected, either position), per day of leak: "
      f"{pct(225 * BRPI * 42 / 64 / GWEI, 5)} of stake")
print("Validator outside the attesting set in an epoch (not drawn): no score change, no penalty, "
      "no reward; its score is frozen, neither rising nor decaying.")

# ---------------------------------------------------------------------------
section("2. Correlated outage: loss per position for an outage that lasts the whole leak")

print("| Leak and outage | Core | Outside the core, Hegota forecast | Outside, about 1M validators |")
print("|---|---:|---:|---:|")
for d in (1, 2, 4, 7, 14):
    m1 = pool_dist(298_223, d)[0]
    m2 = pool_dist(1_000_000 - 6_144, d)[0]
    print(f"| {d} days | {pct(core_loss(d), 3)} | {pct(m1, 4)} | {pct(m2, 4)} |")

print()
print("Expected yearly cost of the leak's extra charge (core loss less flag penalties, which both positions pay),")
print("for a validator offline through a leak of D days once every Y years, against 2.55%/yr consensus income:")
print()
print("| D | once a year | once in 5 years | once in 10 years |")
print("|---:|---:|---:|---:|")
for d in (1, 2, 4, 7):
    extra = core_loss(d) - d * 225 * BRPI * 42 / 64 / GWEI
    cells = [f"{pct(extra / y, 3)}/yr ({100 * extra / y / 0.0255:.1f}% of income)" for y in (1, 5, 10)]
    print(f"| {d} | " + " | ".join(cells) + " |")

# ---------------------------------------------------------------------------
section("2. Poor uptime during a leak caused by others (i.i.d. offline share q), 7 days, Monte Carlo")


def simulate(rule, q, c, n_epochs, trials, rng):
    """
    Inactivity loss (fraction of stake, no EB decrease, flags left out) of a
    validator offline with probability q in each epoch, independently.
    rule: core, status_quo, scaled, sticky.
    """
    p = K / c
    r = c / K
    total = 0.0
    samples = []
    for _ in range(trials):
        score = 0.0
        loss = 0.0
        status_offline = False  # sticky: last observed status (online before the leak)
        for _ in range(n_epochs):
            offline = rng.random() < q
            if rule == "core":
                if offline:
                    score += 4
                    loss += score / (4 * QUOTIENT)
                else:
                    score = max(score - 1, 0)
                continue
            drawn = rng.random() < p
            if rule == "status_quo":
                if drawn:
                    if offline:
                        score += 4
                        loss += score / (4 * QUOTIENT)
                    else:
                        score = max(score - 1, 0)
            elif rule == "scaled":
                if drawn:
                    if offline:
                        loss += r * (score + 4) / (4 * QUOTIENT)
                        score += 4 * r
                    else:
                        score = max(score - r, 0)
            elif rule == "sticky":
                if drawn:
                    status_offline = offline
                if status_offline:
                    score += 4
                    loss += score / (4 * QUOTIENT)
                else:
                    score = max(score - 1, 0)
        samples.append(loss)
        total += loss
    samples.sort()
    return total / trials, samples[int(0.99 * trials)]


rng = random.Random(20261211)
TRIALS = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
N7 = 7 * EPOCHS_PER_DAY
print(f"{TRIALS} trials per cell; loss over 7 days of leak, expected (99th percentile)")
print()
print("| q | Population | Core | Outside, status quo | Outside, scaled | Outside, sticky |")
print("|---:|---|---:|---:|---:|---:|")
for q in (0.1, 0.2, 0.3, 0.5, 1.0):
    for name, c in (("Plateau", 91_540), ("Hegota forecast", 298_223)):
        cells = []
        for rule in ("core", "status_quo", "scaled", "sticky"):
            mean, p99 = simulate(rule, q, c, N7, TRIALS, rng)
            cells.append(f"{pct(mean, 4)} ({pct(p99, 4)})")
        print(f"| {q} | {name} | " + " | ".join(cells) + " |")

# ---------------------------------------------------------------------------
section("3. Epochs of leak until the online share of the core is two thirds, entry frozen")

print("| Offline share of core stake | Exact, 8,192 ETH | Exact, 2,048 ETH | Days | Continuous exp(-t^2/2^25) | "
      "Linear t = sqrt(f 2^25) |")
print("|---:|---:|---:|---:|---:|---:|")
for x in (0.34, 0.354, 0.4, 0.5, 0.6, 0.75, 0.9):
    t8 = model.restoration_epochs(x, 8192, BRPI, 12000)
    t2 = model.restoration_epochs(x, 2048, BRPI, 12000)
    cont = model.restoration_epochs_continuous(x)
    f = 1 - (1 - x) / (2 * x)
    lin = (f * 2 * QUOTIENT) ** 0.5
    print(f"| {x:.3f} | {t8} | {t2} | {t8 / 225:.1f} | {cont:.0f} | {lin:.0f} |")

# Upper bound on how much core entry during a leak could speed this up: move
# churn c ETH an epoch from the offline side to the online side.
print()
print("Upper bound on the effect of core entry during a leak (entry at core entry churn, each entrant displacing")
print("offline stake one for one), x = 0.5, 8,192-ETH core:")
path = model.core_offline_path(8192, 12000, BRPI)
for name, core_stake, churn in (("Today, merged", 21.63e6, 165), ("Hegota forecast", 33.08e6, 252),
                                ("Plateau", 39.21e6, 299)):
    x = 0.5
    for t, (_, eb) in enumerate(path, start=1):
        moved = churn * t / core_stake
        online = (1 - x) + moved
        offline = max(x - moved, 0) * eb / (8192 * GWEI)
        if 3 * online >= 2 * (online + offline):
            break
    print(f"- {name}: {t} epochs ({t / 225:.1f} days) against "
          f"{model.restoration_epochs(0.5, 8192, BRPI, 12000)} frozen")

# Ejection: a core validator at the bar is ejected when its effective balance
# reaches 16 ETH.
print()
for name, bar in (("Today, merged", 106), ("Hegota forecast", 283), ("Plateau", 794), ("2,048 cap", 1892)):
    keep = 16 / bar
    for t, (_, eb) in enumerate(model.core_offline_path(bar, 30000, BRPI), start=1):
        if eb <= 16 * GWEI:
            break
    print(f"- a {bar}-ETH core validator offline from the leak's start reaches the 16 ETH ejection balance "
          f"after {t} epochs ({t / 225:.1f} days), having lost {pct(1 - keep, 1)}")

# ---------------------------------------------------------------------------
section("4. Options for the orbit's leak: always-offline validator outside the core, inactivity part only")


def option_stats(rule, c, days):
    n_epochs = days * EPOCHS_PER_DAY
    p = K / c
    r = c / K
    pairs = []
    if rule == "sticky":
        acc = 0.0
        g = 1
        q = 1.0
        while g <= n_epochs:
            w = q * p
            pairs.append((model.leak_fraction_sticky(g, n_epochs), w))
            acc += w
            q *= 1 - p
            g += 1
        pairs.append((0.0, 1 - acc))
    else:
        for n, w in model.binom_dist(n_epochs, p):
            v = model.leak_fraction_status_quo(n) if rule == "status_quo" else model.leak_fraction_scaled(n, r)
            pairs.append((v, w))
    mean = sum(v * w for v, w in pairs)
    return mean, model.quantile(pairs, 0.01), model.quantile(pairs, 0.99)


print("Core reference uses the same linear rule (no effective-balance decrease), so the ratios compare like with like.")
print()
print("| Population | Days | Core | Status quo mean | Scaled mean (1st-99th pct) / core | Sticky mean (1st-99th pct) / core |")
print("|---|---:|---:|---:|---:|---:|")
for name, c in POPULATIONS:
    for d in (1, 7, 14):
        core = model.leak_fraction_core(d * EPOCHS_PER_DAY)
        sq = option_stats("status_quo", c, d)
        sc = option_stats("scaled", c, d)
        st = option_stats("sticky", c, d)
        print(f"| {name} | {d} | {pct(core, 3)} | {sq[0] / core:.2e} | {sc[0] / core:.2f} ({sc[1] / core:.2f}-{sc[2] / core:.2f}) "
              f"| {st[0] / core:.2f} ({st[1] / core:.2f}-{st[2] / core:.2f}) |")

print()
print("One missed draw in a leak, online otherwise (score 0 before), inactivity loss as a share of stake:")
for name, c in POPULATIONS:
    r = c / K
    core_one = 4 / (4 * QUOTIENT)  # one missed epoch in the core
    scaled_one = r * 4 / (4 * QUOTIENT)
    # sticky: charged as offline until the next draw, a geometric gap with mean r epochs
    p = K / c
    sticky = 0.0
    g, q = 1, 1.0
    while q > 1e-12:
        sticky += q * p * model.leak_fraction_core(g)
        q *= 1 - p
        g += 1
    print(f"- {name}: core miss {pct(core_one, 6)}; scaled {pct(scaled_one, 5)} ({r:.0f} core misses, "
          f"once per {r:.0f} epochs in expectation); sticky {pct(sticky, 4)} expected")
