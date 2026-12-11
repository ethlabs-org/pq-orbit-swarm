"""Task #79: exact model of the vote-list cut at the upgrade (record decision 2).

Model as described in the record: each of 512 seats casts no vote with probability
1 - r (offline); an online seat votes "present"/yes with probability p (saw the
payload) and "no" with probability 1 - p. The 32 kept seats are seats 0-31 of the 512.

Verdicts (from the spec's functions):
  should_extend_payload on a list of n votes: timely (yes > n//2) AND margin (yes - no > n*40//100)
  should_build_on_full: builds on the full payload iff NOT (no >= n//2 + 1), i.e. no <= n//2
Keep judges F-1's last block on its 512-entry list; cut judges it on the first 32.

Exact: enumerate (yes, no) on the 32 kept seats; the 480 remaining seats give the
joint pmf of (A, N) by DP; combine.
"""
import numpy as np
from math import comb

def exact_disagreement(r, p):
    py, pn, pa = r * p, r * (1 - p), 1 - r
    # joint pmf of (A, N) over the 480 unkept seats: A = yes, N = no
    J = np.zeros((481, 481))
    J[0, 0] = 1.0
    for _ in range(480):
        nxt = pa * J
        nxt[1:, :] += py * J[:-1, :]
        nxt[:, 1:] += pn * J[:, :-1]
        J = nxt
    # joint pmf over the 32 kept seats: P(yes=a, no=b) for a + b <= 32
    K = np.zeros((33, 33))
    for a in range(33):
        for b in range(33 - a):
            K[a, b] = comb(32, a) * comb(32 - a, b) * py**a * pn**b * pa**(32 - a - b)

    def extend(a, b, n):
        return a > n // 2 and a - b > n * 40 // 100

    def build_full(a, b, n):
        return b <= n // 2  # no strict majority of "no"

    out = np.zeros(6)  # keep_ext, cut_ext, dif_ext, keep_full, cut_full, dif_full
    A_range = np.arange(481)
    for a in range(33):
        for b in range(33 - a):
            w = K[a, b]
            if w == 0.0:
                continue
            cut_ext = extend(a, b, 32)
            cut_full = build_full(a, b, 32)
            # keep/extend: need a + A > 256 and (a + A) - (b + N) > 204
            yes_needed = 256 - a
            marg_needed = 204 - a + b  # need A - N > marg_needed
            p_keep = 0.0
            for Av in range(max(yes_needed + 1, marg_needed + 1), 481):
                nmax = min(Av - marg_needed - 1, 480)
                if nmax >= 0:
                    p_keep += J[Av, : nmax + 1].sum()
            keep_ext = p_keep
            out[0] += w * keep_ext
            out[1] += w * cut_ext
            # exact XOR over the random verdicts: E[ 1{keep extends} xor 1{cut extends} ]
            out[2] += w * (keep_ext * (1 - cut_ext) + (1 - keep_ext) * cut_ext)
            # keep/build_full: need b + N <= 256
            p_keepf = J[:, : 256 - b + 1].sum() if 256 - b >= 0 else 0.0
            out[3] += w * p_keepf
            out[4] += w * cut_full
            out[5] += w * (p_keepf * (1 - cut_full) + (1 - p_keepf) * cut_full)
    return out

rows = [
    (0.95, 1.0), (0.95, 0.95), (0.95, 0.85), (0.95, 0.75), (0.95, 0.65),
    (0.95, 0.5), (0.8, 0.75), (0.6, 1.0), (0.6, 0.85),
]
record = {
    (0.95, 1.0):  (1, 1, "<1e-12", 1, 1, "<1e-12"),
    (0.95, 0.95): (1, 1, "9.2e-6", 1, 1, "<1e-12"),
    (0.95, 0.85): (1, 0.98, 0.021, 1, 1, "2.7e-7"),
    (0.95, 0.75): (0.98, 0.72, 0.28, 1, 1, "3.1e-4"),
    (0.95, 0.65): (0.0025, 0.26, 0.26, 1, 0.98, 0.016),
    (0.95, 0.5):  ("<1e-12", 0.011, 0.011, 0.88, 0.68, 0.33),
    (0.8, 0.75):  (0.51, 0.54, 0.42, 1, 1, "3.3e-5"),
    (0.6, 1.0):   (1, 0.84, 0.16, 1, 1, "<1e-12"),
    (0.6, 0.85):  (0.64, 0.45, 0.44, 1, 1, "2.5e-10"),
}
for r, p in rows:
    keep_ext, cut_ext, dif_ext, keep_full, cut_full, dif_full = exact_disagreement(r, p)
    rec = record[(r, p)]
    print(f"r={r} p={p}: EXT  keep={keep_ext:.4g} (rec {rec[0]})  cut={cut_ext:.4g} (rec {rec[1]})  dif={dif_ext:.4g} (rec {rec[2]})")
    print(f"            FULL keep={keep_full:.4g} (rec {rec[3]})  cut={cut_full:.4g} (rec {rec[4]})  dif={dif_full:.4g} (rec {rec[5]})")
