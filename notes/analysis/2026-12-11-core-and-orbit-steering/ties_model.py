"""
Model of the tied group at the core's cut, for sizes the spec run cannot reach
and for many repetitions. Checked against `ties.py` (spec runs).

    python ties_model.py check     # compare with the spec runs' settings (ties.py)
    python ties_model.py table     # mainnet table

The group is K tied incumbents (the lowest-ranked core members) and M tied
entrants (the highest-ranked outsiders), all at balance B, with no other
entrant above B and no departures. Each epoch every member gets a fresh
uniform tie-break. The step copies the spec's rule:

- `get_qualified_core_entrants`: pair the best entrant with the worst
  incumbent, the second best with the second worst, and so on; stop at the
  first entrant that does not rank above its incumbent (an entrant paired
  with an incumbent above B never does);
- `get_core_entry_budget`: carry + churn C;
- `compute_funded_core_entrants`: accept qualified entrants while B fits; if
  one does not fit, carry what is left, otherwise carry nothing;
- `get_displaced_core_validators`: the accepted entrants replace the worst
  incumbents.

With `carry_ties` the model applies the record's proposal instead: when the
walk ends at a tied entrant that lost its tie-break, the budget is kept, up to
B (as `ties.py ... carry_ties` does on the spec).
"""

import math
import random
import sys


def run(K, M, B, C, epochs, rng, carry_ties=False):
    inc = list(range(K))
    ent = list(range(K, K + M))
    carry = 0.0
    swaps = 0
    for _ in range(epochs):
        h = {v: rng.random() for v in inc + ent}
        ent_sorted = sorted(ent, key=h.get)
        inc_worst_first = sorted(inc, key=h.get, reverse=True)
        qualified = []
        for i, e in enumerate(ent_sorted):
            if i >= len(inc_worst_first) or h[e] >= h[inc_worst_first[i]]:
                break
            qualified.append(e)
        budget = carry + C
        accepted = []
        carry = 0.0
        for e in qualified:
            if B > budget:
                carry = budget
                break
            accepted.append(e)
            budget -= B
        else:
            # The proposal (not the spec): keep the budget, up to B, when the
            # walk ended at a tied entrant that lost its tie-break
            if carry_ties and len(qualified) < M and len(qualified) < K:
                carry = min(budget, B)
        out = inc_worst_first[: len(accepted)]
        inc = [v for v in inc if v not in out] + accepted
        ent = [v for v in ent if v not in accepted] + out
        swaps += len(accepted)
    return swaps


def rate(K, M, B, C, epochs=400, reps=500, seed=1, carry_ties=False):
    rng = random.Random(seed)
    xs = [run(K, M, B, C, epochs, rng, carry_ties) for _ in range(reps)]
    mean = sum(xs) / reps
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (reps - 1))
    return mean, sd


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode == "check":
        # Settings of the spec runs in ties.py (churn as the runs report it)
        for K, M, B, C in [
            (1, 1, 283, 260.5),
            (1, 1, 600, 265.5),
            (1, 1, 1000, 272.0),
            (2, 2, 283, 260.5),
            (8, 8, 283, 260.5),
            (64, 64, 283, 260.5),
        ]:
            mean, sd = rate(K, M, B, C)
            print(
                f"K={K} M={M} B={B} C={C}: model swaps in 400 epochs {mean:.1f} ± {sd:.1f}"
                f" (churn pace {400 * C / B:.0f})"
            )
        for K, M, B, C in [(1, 1, 283, 260.5), (1, 1, 1000, 272.0), (2, 2, 283, 260.5)]:
            mean, sd = rate(K, M, B, C, carry_ties=True)
            print(f"proposal, K={K} M={M} B={B} C={C}: model swaps in 400 epochs {mean:.1f} ± {sd:.1f}")
    else:
        # Mainnet populations of the core-entry record: (bar, core entry churn)
        pops = [
            ("today, merged", 106, 165),
            ("Hegotá forecast", 283, 252),
            ("plateau", 794, 299),
            ("today at the 2,048 cap", 1892, 94),
        ]
        for name, B, C in pops:
            for K in (1, 2, 3, 4, 8):
                mean, _ = rate(K, K, B, C, epochs=4000, reps=20)
                prop, _ = rate(K, K, B, C, epochs=4000, reps=20, carry_ties=True)
                print(
                    f"{name}: bar {B}, churn {C}, K=M={K}: {mean / 4000:.3f} swaps an epoch"
                    f" against churn pace {C / B:.3f} ({mean / 4000 / (C / B):.0%});"
                    f" with the proposal {prop / 4000:.3f} ({prop / 4000 / (C / B):.0%})"
                )
