# /// script
# requires-python = ">=3.11"
# dependencies = ["scipy>=1.11", "numpy>=1.26"]
# ///
"""Adversarial weight in Ethereum slot committees under MaxEB consolidation.

Model (Ethereum attestation committees):
- Each epoch, the active validators are shuffled uniformly and split into
  SLOTS_PER_EPOCH slot committees. The shuffle ignores balances.
- One slot committee (all committees of the slot) has n = N / 32 validators.
  A window of k slots of one epoch has k * N / 32 validators.
- Two balance classes: the adversary holds alpha * S in validators of balance
  b_adv, the honest validators hold the rest in validators of balance b_hon.
  Then the adversary's validator count K in a window is hypergeometric, and K
  fixes the adversary's weight fraction in the window exactly.
- A slot "fails" at threshold theta when the adversary's weight fraction in
  the window is >= theta.
- Events per year = P(fail) * windows per year (one window per slot), by
  linearity of expectation. Correlation between slots does not change this.

Run: uv run --script tails.py > tails.out.md
"""

from __future__ import annotations

import math

from scipy.stats import hypergeom

SLOTS_PER_EPOCH = 32
SECONDS_PER_SLOT = 12
SLOTS_PER_YEAR = 365.25 * 86400 / SECONDS_PER_SLOT  # 2,629,800
STAKE_DEFAULT = 34_406_400  # ETH, an illustrative attesting stake
STAKE_ALT = 40_000_000  # ETH, a second illustrative stake


def population(stake: float, alpha: float, b_adv: int, b_hon: int):
    n_adv = int(alpha * stake // b_adv)
    n_hon = int((1 - alpha) * stake // b_hon)
    return n_adv, n_hon


def fail_prob(n_adv: int, n_hon: int, b_adv: int, b_hon: int, theta: float,
              k_slots: int = 1) -> float:
    """P(adversary weight fraction >= theta) in a window of k slots."""
    n_total = n_adv + n_hon
    draw = (n_total * k_slots) // SLOTS_PER_EPOCH
    # Smallest adversary count K with K*b_adv / (K*b_adv + (draw-K)*b_hon) >= theta:
    # K * (b_adv*(1-theta) + theta*b_hon) >= theta * draw * b_hon
    k_min = math.ceil(theta * draw * b_hon / (b_adv * (1 - theta) + theta * b_hon) - 1e-12)
    # sf(x) = P(K > x)
    return float(hypergeom.sf(k_min - 1, n_total, n_adv, draw))


def events_per_year(p: float) -> float:
    return p * SLOTS_PER_YEAR


def max_alpha(stake: float, b_adv: int, b_hon: int, theta: float,
              per_year: float, k_slots: int = 1) -> float:
    """Largest alpha with expected failures per year <= per_year (bisection)."""
    lo, hi = 0.0, theta
    for _ in range(60):
        mid = (lo + hi) / 2
        n_adv, n_hon = population(stake, mid, b_adv, b_hon)
        rate = events_per_year(fail_prob(n_adv, n_hon, b_adv, b_hon, theta, k_slots))
        if rate <= per_year:
            lo = mid
        else:
            hi = mid
    return lo


def pct(x: float) -> str:
    return f"{100 * x:.2f}%"


def box(headers: list[str], rows: list[list[str]]) -> str:
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]

    def line(left, mid, right):
        return left + mid.join("─" * (w + 2) for w in widths) + right

    def row(cells):
        return "│" + "│".join(f" {c:<{w}} " for c, w in zip(cells, widths)) + "│"

    out = [line("┌", "┬", "┐"), row(headers), line("├", "┼", "┤")]
    out += [row(r) for r in rows]
    out.append(line("└", "┴", "┘"))
    return "```text\n" + "\n".join(out) + "\n```"


def main() -> None:
    print("# Output of tails.py\n")
    print(f"Slots per year: {SLOTS_PER_YEAR:,.0f}. Failure: adversary weight "
          "fraction >= theta in the window.\n")

    # T1: alpha bound for theta = 25%, one slot, by balance assumption.
    for stake in (STAKE_DEFAULT, STAKE_ALT):
        rows = []
        cases = [
            ("all 32 ETH", 32, 32),
            ("all 256 ETH", 256, 256),
            ("all 1024 ETH", 1024, 1024),
            ("all 2048 ETH", 2048, 2048),
            ("adversary 2048, honest 32", 2048, 32),
            ("adversary 2048, honest 256", 2048, 256),
            ("adversary 1024, honest 32", 1024, 32),
            ("adversary 32, honest 2048", 32, 2048),
        ]
        for name, b_adv, b_hon in cases:
            n_adv, n_hon = population(stake, 0.25, b_adv, b_hon)
            n_slot = (n_adv + n_hon) // SLOTS_PER_EPOCH
            a1 = max_alpha(stake, b_adv, b_hon, 0.25, 1.0)
            a100 = max_alpha(stake, b_adv, b_hon, 0.25, 0.01)
            rows.append([name, f"{n_slot:,}", pct(a1), f"{100 * (0.25 - a1):.2f}pp",
                         pct(a100), f"{100 * (0.25 - a100):.2f}pp"])
        print(f"## T1. Largest global adversary share, theta = 25%, one slot, "
              f"S = {stake:,} ETH\n")
        print(box(["Balances", "Validators per slot", "alpha, 1/yr", "Haircut",
                   "alpha, 1/100 yr", "Haircut"], rows))
        print()

    # T2: window length, adversary 2048 / honest 32 and all 2048.
    stake = STAKE_DEFAULT
    rows = []
    for k in (1, 2, 4, 8, 16, 31, 32):
        r = [str(k)]
        for b_adv, b_hon in ((2048, 32), (2048, 2048)):
            a1 = max_alpha(stake, b_adv, b_hon, 0.25, 1.0, k)
            r.append(f"{pct(a1)} ({100 * (0.25 - a1):.2f}pp)")
        rows.append(r)
    print(f"## T2. Window of k slots of one epoch, theta = 25%, 1/yr, "
          f"S = {stake:,} ETH\n")
    print(box(["k", "adversary 2048, honest 32", "all 2048"], rows))
    print()

    # T3: a 25% adversary against other thresholds.
    rows = []
    for name, b_adv, b_hon in (("adversary 2048, honest 32", 2048, 32),
                               ("all 2048", 2048, 2048),
                               ("all 32", 32, 32)):
        n_adv, n_hon = population(stake, 0.25, b_adv, b_hon)
        r = [name]
        for theta in (0.25, 0.30, 1 / 3, 0.5):
            r.append(f"{events_per_year(fail_prob(n_adv, n_hon, b_adv, b_hon, theta)):.3g}")
        rows.append(r)
    print(f"## T3. Expected failing slots per year, alpha = 25%, one slot, "
          f"S = {stake:,} ETH\n")
    print(box(["Balances", "theta 25%", "theta 30%", "theta 1/3", "theta 1/2"], rows))
    print()

    # T4: the regime of the public MaxEB security note (575k validators of 32 ETH, all consolidated by
    # k, majority threshold).
    rows = []
    base_validators = 575_000
    for kx in (1, 2, 4, 8, 64):
        b = 32 * kx
        s = base_validators * 32
        for alpha in (0.40, 0.45):
            n_adv, n_hon = population(s, alpha, b, b)
            n_slot = (n_adv + n_hon) // SLOTS_PER_EPOCH
            rate = events_per_year(fail_prob(n_adv, n_hon, b, b, 0.5 + 1e-9))
            rows.append([f"{kx}x ({b} ETH)", f"{n_slot:,}", pct(alpha), f"{rate:.3g}"])
    print("## T4. MaxEB note regime: 575k x 32 ETH stake, all at k x 32 ETH, "
          "theta > 50%\n")
    print(box(["Consolidation", "Validators per slot", "alpha", "Failing slots/yr"], rows))
    print()


if __name__ == "__main__":
    main()
