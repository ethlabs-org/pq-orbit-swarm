"""How far balance-weighted proposer selection departs from proportional, exactly.

compute_balance_weighted_selection walks the candidates in one shuffled order (a permutation, so no
candidate repeats within a pass) and accepts candidate j with probability p_j = b_j / 8,192 (exact for
whole-ETH balances). Candidate i is picked when it is accepted and none before it in the order was:

    P(i) = p_i * E[ prod over the candidates before i of (1 - p_j) ]

which differs from p_i / sum(p) because i is never among the candidates before itself.

1. The 40-candidate registry of proposer_reward.py: exact P(i) by elementary symmetric polynomials over
   the other candidates, to compare with the spec run's counts. A pass that holds an 8,192-ETH candidate
   always ends in an acceptance, so one pass is exact.
2. Mainnet size (Hegota forecast: the core of state_builder.py and 298,223 candidates of 32.7 ETH
   average outside it): continuous positions, P(i) = p_i * integral_0^1 prod_{j != i} (1 - p_j u) du.
Writes proposer_bias.csv. Rerun: python3 proposer_bias.py (numpy needed).
"""
import csv
import math

import numpy as np

CAP = 8192


def exact_small(balances):
    p = [b / CAP for b in balances]
    n = len(p)
    out = []
    for i in range(n):
        q = [1 - p[j] for j in range(n) if j != i]
        e = [1.0] + [0.0] * (n - 1)  # e[k]: sum over k-subsets of the product of q
        for x in q:
            for k in range(len(e) - 1, 0, -1):
                e[k] += e[k - 1] * x
        avg = sum(e[k] / math.comb(n - 1, k) for k in range(n)) / n
        out.append(p[i] * avg)
    return out


def mainnet():
    import state_builder as sb  # core composition only; no spec needed

    core = sb.core_balances(0.771)
    outside_n, outside_eth = 298_223, sb.TOTAL_STAKE_ETH - sum(core)
    values, counts = np.unique(np.array(core) / CAP, return_counts=True)
    p_out = outside_eth / outside_n / CAP
    total_p = (values * counts).sum() + outside_n * p_out
    u = np.linspace(0, 40 / total_p, 20_001)
    log_all = (np.log1p(-np.outer(u, values)) * counts).sum(axis=1) + outside_n * np.log1p(-p_out * u)
    rows = []
    for label, b in (("8,192 ETH (core)", 8192), ("273 ETH (core, cut)", 273), ("32 ETH (outside)", 32)):
        pi = b / CAP
        integrand = np.exp(log_all - np.log1p(-pi * u))
        prob = pi * np.trapezoid(integrand, u)
        rows.append({"case": "mainnet hegota", "class_eth": b, "per_eth_vs_proportional": f"{prob / (pi / total_p):.6f}"})
    return rows, total_p


def main():
    classes = [(32, 20), (256, 12), (2048, 6), (8192, 2)]
    balances = [b for b, n in classes for _ in range(n)]
    probs = exact_small(balances)
    stake = sum(balances)
    rows, start = [], 0
    for b, n in classes:
        pr = sum(probs[start:start + n])
        rows.append({"case": "40-candidate registry", "class_eth": b,
                     "per_eth_vs_proportional": f"{pr / (b * n / stake):.4f}",
                     "expected_proposals_in_25600_slots": f"{pr * 25600:.1f}"})
        start += n
    m, total_p = mainnet()
    rows += m
    with open("proposer_bias.csv", "w", newline="") as f:
        keys = ["case", "class_eth", "per_eth_vs_proportional", "expected_proposals_in_25600_slots"]
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print("sum of acceptance probabilities at mainnet size:", round(total_p, 1))


if __name__ == "__main__":
    main()
