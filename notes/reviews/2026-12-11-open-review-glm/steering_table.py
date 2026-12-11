"""Exact binomial model of last-proposer schedule steering.

X_A, X_B ~ iid Binomial(32, p): the whale's slots in epoch e+2 under the two
mixes it chooses between as the last proposer of epoch e (publish its reveal
or withhold). It withholds only when the gain beats the lost block:
net slots = (X_B - X_A - 1)+. Value per withheld last slot = E[(Delta-1)+] * v,
v = 0.052 ETH (proposer reward + EL payment, as in the orbit-draw finding).
Annual = 82,125 epochs * p (chance of holding the last slot) * value.
"""
from math import comb

def pmf(n, p, k):
    return comb(n, k) * p**k * (1-p)**(n-k)

def gain(n=32):
    E = 0.0
    for a in range(n+1):
        pa = pmf(n, P, a)
        for b in range(n+1):
            d = b - a - 1
            if d > 0:
                E += d * pa * pmf(n, P, b)
    return E

EPOCHS_PER_YEAR = 82125
V = 0.052
print(f"{'share':>6} {'E[(D-1)+]':>10} {'ETH/withheld slot':>18} {'ETH/yr':>8} {'% of 3% yield':>13}")
for share in [0.05, 0.09, 0.12, 0.15, 0.25, 0.33]:
    P = share
    g = gain()
    val = g * V
    ann = EPOCHS_PER_YEAR * share * val
    yield_pct = ann / (share * 42.58e6 * 0.03)
    print(f"{share:>6.2f} {g:>10.4f} {val:>18.4f} {ann:>8.0f} {yield_pct:>12.3%}")
