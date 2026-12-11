"""
Slashing on pq-orbit at mainnet sizes, from model.py (checked against the pyspec
by spec_runs.py). No dependencies: python3 mainnet.py

Inputs, from earlier records (snapshot arithmetic, mainnet slots 15,805,056 and
15,836,224):
- All active stake S = 42.58M ETH (rewards-and-issuance), the same in every
  population: they differ in how stake is consolidated, not in how much.
- Core stake C, attesting-set stake T = C + expected orbit stake, the core's cut
  ("bar") and the number of candidates outside the core, per population:
  today's credentials (accountable-safety-under-rotation), today merged, the
  Hegota forecast and the plateau (core-entry-and-churn, leak-core-and-orbit).
- "A third of the core" is C/3 ETH in 2,048 seats; the seats it frees refill
  with the next 2,048 candidates, each at most the bar.
Mainnet comparisons use today's rules (Electra/Fulu: exit churn capped at
256 ETH an epoch) and Heze's (Gloas: exit churn S / 32,768, uncapped), both
with every active validator in the total.
"""

import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402

ETH = model.ETH
M = 10**6 * ETH
V, D = 8192, 256          # EPOCHS_PER_SLASHINGS_VECTOR, MIN_VALIDATOR_WITHDRAWABILITY_DELAY
EPOCHS_PER_DAY = 225
K = 2048
SEATS_THIRD = 2048
S_ALL = 42_580_000 * ETH
BRPI = model.base_reward_per_increment(S_ALL)
POPS = [  # name, core stake C, attesting set T, bar (ETH), candidates outside the core, typical core EB (ETH)
    ("today's credentials", 12_248_642 * ETH, 12_338_456 * ETH, 1892, 714_399, 2048),
    ("today merged", 21_630_000 * ETH, 21_700_000 * ETH, 106, 662_821, 8192),
    ("Hegota forecast", 33_080_000 * ETH, 33_140_000 * ETH, 283, 298_223, 8192),
    ("plateau", 39_210_000 * ETH, 39_300_000 * ETH, 794, 91_540, 8192),
]
LAST_IN_WINDOW = 3 * V // 2 - D - 1  # exit epoch - slash epoch, at most 12,031


def pct(x, d=2):
    return f"{100 * x:.{d}f}%"


def m(x):
    return f"{x / M:.2f}M"


def life(eb_eth, slashed_sum, total_at_p, orbit_scale=None, in_window=True):
    """Loss of one validator from slashing to withdrawability (8,192 epochs), as a share of its EB.

    orbit_scale: (count, K) when it was in the orbit of the slashing epoch; it is
    then in the next epoch's orbit with probability K/count (counted in expectation).
    """
    eb = eb_eth * ETH
    bal = eb - model.initial_penalty(eb)
    parts = {"initial": model.initial_penalty(eb), "flags": 0, "orbit_extra": 0, "correlation": 0}
    for t in range(V):
        pen = model.flag_penalty(eb, BRPI)
        if orbit_scale and t <= 1:
            scaled = model.flag_penalty(eb, BRPI, *orbit_scale)
            w = 1.0 if t == 0 else orbit_scale[1] / orbit_scale[0]
            extra = int(w * (scaled - pen))
            parts["orbit_extra"] += extra
            pen += extra
        pen = min(pen, bal)
        bal -= pen
        parts["flags"] += pen
        if t == V // 2:
            c = min(bal, model.correlation(eb, slashed_sum if in_window else 0, total_at_p))
            bal -= c
            parts["correlation"] += c
        eb = model.eb_update(eb, bal, 2048 * ETH if eb_eth <= 2048 else 8192 * ETH)
    parts["flags"] -= parts["orbit_extra"]
    total = sum(parts.values())
    return total / (eb_eth * ETH), {k: v / (eb_eth * ETH) for k, v in parts.items()}


def exits_in_window(n, each, churn, queue_epochs):
    """Share of n equal exits, started in one epoch behind queue_epochs of earlier exits, that stay in the window."""
    # compute_activation_exit_epoch is the slashing epoch + 5; an earlier queue ends queue_epochs later, full.
    start = 5 + queue_epochs if queue_epochs else 0
    epochs, _, _ = model.exit_epochs([each] * n, 0, churn, earliest_exit_epoch=start, to_consume=0)
    return sum(1 for e in epochs if e <= LAST_IN_WINDOW) / n, epochs[-1]


def binom_tail(n, p, k):
    return sum(comb(n, j) * p**j * (1 - p) ** (n - j) for j in range(k, n + 1))


print(f"S = {m(S_ALL)} ETH, base reward {BRPI} gwei per ETH per epoch, "
      f"flag penalty {model.flag_penalty(ETH, BRPI)} gwei per ETH per epoch while slashed")
print(f"process_slashings sees its own slashing if the exit epoch is at most {LAST_IN_WINDOW} epochs after it")

print("\n== 1. A third of the core slashed in one epoch: loss over the slashed validator's life")
for name, C, T, bar, count, core_eb in POPS:
    third = C // 3
    t_refill = T - third + SEATS_THIRD * bar * ETH
    pq_churn = model.exit_churn(T, 32768, 128 * ETH)
    share_pq, last_pq = exits_in_window(SEATS_THIRD, third // SEATS_THIRD, pq_churn, 0)
    print(f"-- {name}: C {m(C)}, T {m(T)}, third {m(third)} ETH; T at processing with seats refilled at the bar "
          f"{m(t_refill)}; exit churn {pq_churn // ETH} ETH, last exit +{last_pq} epochs, in window {pct(share_pq, 1)}")
    for pos, eb_eth, orb in (("core", core_eb, None), ("core, 32 ETH", 32, None),
                             ("orbit", 32, (count, K)), ("outside", 32, None)):
        tot, parts = life(eb_eth, third, t_refill, orb)
        print(f"   PQ {pos:13s} EB {eb_eth:5d}: total {pct(tot, 3)} = initial {pct(parts['initial'], 4)} + flags "
              f"{pct(parts['flags'], 4)} + orbit extra {pct(parts['orbit_extra'], 4)} + correlation {pct(parts['correlation'], 3)}")
    # Upper bound on T at processing: refills at the bar, plus 4,096 epochs of core entry churn and
    # activation churn (top-ups) all adding stake.
    entry_churn = (T // 65536 - (T // 65536) % ETH) // 2
    t_max = t_refill + (V // 2) * (entry_churn + 256 * ETH)
    tot, parts = life(core_eb, third, t_max)
    print(f"   PQ bound with T grown at entry and activation churn to {m(t_max)}: correlation {pct(parts['correlation'], 2)}")
    # Mainnet today: same ETH slashed, total all active stake, exit churn capped at 256 ETH
    for rules, churn in (("today's mainnet", 256 * ETH), ("Heze", model.exit_churn(S_ALL, 32768, 128 * ETH))):
        share, last = exits_in_window(SEATS_THIRD, third // SEATS_THIRD, churn, 0)
        exited_by_p = min(third, (V // 2 - 5) * churn)
        tot, parts = life(core_eb, third, S_ALL - exited_by_p)
        print(f"   {rules:15s} same {m(third)} ETH: correlation {pct(parts['correlation'], 1)} for the {pct(share, 1)} "
              f"exiting in the window, 0 for the rest (last exit +{last}); ETH burned by correlation "
              f"{m(int(share * third * parts['correlation']))}")
for rules, churn in (("today's mainnet", 256 * ETH), ("Heze", model.exit_churn(S_ALL, 32768, 128 * ETH))):
    third_all = S_ALL // 3
    share, last = exits_in_window(SEATS_THIRD * 3, third_all // (SEATS_THIRD * 3), churn, 0)
    print(f"-- {rules}: a third of all stake ({m(third_all)}): correlation 100% for the {pct(share, 1)} in the window, "
          f"burned {m(int(share * third_all))} ETH; last exit +{last}")

print("\n== 2. ETH burned for conflicting finality (a third of the core, 100% correlation where in the window)")
print("pre-existing exit queue (days) -> share of the slashed third that keeps its correlation penalty, ETH burned")
for name, C, T, bar, count, core_eb in POPS:
    third = C // 3
    churn = model.exit_churn(T, 32768, 128 * ETH)
    cells = []
    for days in (0, 5, 10, 20, 30, 53):
        share, _ = exits_in_window(SEATS_THIRD, third // SEATS_THIRD, churn, days * EPOCHS_PER_DAY)
        cells.append(f"{days}d {pct(share, 0)} {m(int(share * third))}")
    margin = LAST_IN_WINDOW - exits_in_window(SEATS_THIRD, third // SEATS_THIRD, churn, 0)[1]
    print(f"   {name:20s} margin {margin} epochs ({margin / EPOCHS_PER_DAY:.1f} days, {m(margin * churn)} ETH of "
          f"exits ahead): " + "; ".join(cells))
    q = 2_500_000 * ETH // churn
    share, _ = exits_in_window(SEATS_THIRD, third // SEATS_THIRD, churn, q)
    print(f"   {'':20s} behind 2.5M ETH of exits ({q / EPOCHS_PER_DAY:.1f} days at {churn // ETH} ETH an epoch): "
          f"{pct(share, 0)} keep the penalty, {m(int((1 - share) * third))} ETH escapes it")
for rules, churn in (("today's mainnet", 256 * ETH), ("Heze", model.exit_churn(S_ALL, 32768, 128 * ETH))):
    third_all = S_ALL // 3
    cells = []
    for days in (0, 5, 10, 20, 30, 53):
        share, _ = exits_in_window(SEATS_THIRD * 3, third_all // (SEATS_THIRD * 3), churn, days * EPOCHS_PER_DAY)
        cells.append(f"{days}d {pct(share, 0)} {m(int(share * third_all))}")
    print(f"   {rules:20s} third of all stake: " + "; ".join(cells))

print("\n== 3. Core entry after a third of the core is slashed")
for name, C, T, bar, count, core_eb in POPS:
    third = C // 3
    entry_churn = (T // 65536 - (T // 65536) % ETH) // 2
    refill = SEATS_THIRD * bar * ETH
    exit_churn = model.exit_churn(T, 32768, 128 * ETH)
    print(f"   {name:20s} budget {m(third)} ETH in one update = {third // entry_churn:,} epochs "
          f"({third // entry_churn / EPOCHS_PER_DAY:.0f} days) of core entry churn ({entry_churn // ETH} ETH); "
          f"free seats take at most {m(refill)}, so at least {m(third - refill)} is left for queued entrants that "
          f"outrank members, the rest dropped; a voluntary exit of the same stake frees it over "
          f"{third // exit_churn:,} epochs")
    eb = core_eb
    tot, parts = life(eb, eb * ETH, T)
    print(f"   {'':20s} one {eb}-ETH core member slashed alone: {pct(tot, 3)} = {tot * eb:.1f} ETH "
          f"(correlation {parts['correlation'] * eb:.2f} ETH); frees {eb} ETH of budget two epochs later")

print("\n== 4. PTC seats held by the slashed third (PTC_SIZE_PQ 32; theft 10, griefing 8, majority 17 seats)")
print("   expected slots in which the slashed hold at least 8 / 10 / 17 seats: today's spec (at most 63 slots) "
      "against keeping them seated until their exit (they leave at exit churn, T unchanged)")
for name, C, T, bar, count, core_eb in POPS:
    v = (C / 3) / T
    exit_churn = model.exit_churn(T, 32768, 128 * ETH)
    L = (C // 3) // exit_churn
    p8, p10, p17 = (binom_tail(32, v, k) for k in (8, 10, 17))
    seated = [0.0, 0.0, 0.0]
    for t in range(5 + L):
        vt = v if t < 5 else max(0.0, (C / 3 - (t - 4) * exit_churn) / T)
        for j, k in enumerate((8, 10, 17)):
            seated[j] += 32 * binom_tail(32, vt, k)
    print(f"   {name:20s} v = {v:.3f}: per slot P(>=8) {p8:.3f}, P(>=10) {p10:.3f}, P(>=17) {p17:.4f}; "
          f"today {63 * p8:.0f} / {63 * p10:.0f} / {63 * p17:.1f} slots; seated until exit "
          f"{seated[0]:,.0f} / {seated[1]:,.0f} / {seated[2]:,.0f} slots over {(5 + L) / EPOCHS_PER_DAY:.0f} days")

print("\n== 5. Correlated slashing outside the core: the total is the attesting set, not all stake")
for name, C, T, bar, count, core_eb in POPS:
    cells = [f"{x:.0%} of S -> {pct(min(1, 3 * x * S_ALL / T), 1)} (mainnet {pct(min(1, 3 * x), 1)})"
             for x in (0.01, 0.05, 0.10)]
    print(f"   {name:20s} ratio S/T {S_ALL / T:.2f}; full loss from {m(T // 3)} ETH slashed ({pct(T / 3 / S_ALL, 1)} of S); "
          + "; ".join(cells))

print("\n== Options for the total (a third of the core slashed, in window; and 5% of S slashed outside the core)")
for name, C, T, bar, count, core_eb in POPS:
    x = 0.05 * S_ALL
    # Under B the slashed third leaves S as it exits: by the processing epoch, 4,091 epochs of exit churn on T.
    s_at_p = S_ALL - min(C // 3, (V // 2 - 5) * model.exit_churn(T, 32768, 128 * ETH))
    print(f"   {name:20s} A attesting set: {pct(1)} / {pct(min(1, 3 * x / T), 1)};  B all active stake: "
          f"{pct(min(1, C / s_at_p), 1)} / {pct(min(1, 3 * x / S_ALL), 1)};  C core: {pct(1)} / "
          f"{pct(min(1, 3 * x / C), 1)};  D core slashings on the core, others on S: {pct(1)} / "
          f"{pct(min(1, 3 * x / S_ALL), 1)}")
