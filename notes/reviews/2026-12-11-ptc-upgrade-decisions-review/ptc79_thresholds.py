"""Task #79: rederive PTC thresholds and the upgrade-epoch rates from arithmetic.

Rules at the base (from the spec, as cited in the record):
  margin m = n * 40 // 100              (PQ has_payload_vote_margin: yes - no > m)
  timely / availability: yes > n // 2   (Gloas payload_timeliness, _data_availability)
  honest proposer builds on empty iff "no" is a strict majority (should_build_on_full)
Theft: attacker's X members vote "no", honest n-X vote "yes". Empty block stands iff (n-X)-X <= m.
Griefing: X members tell the next honest proposer "no" and everyone else "yes".
  Proposer sees yes=h, no=n-h, builds empty iff n-h > h  (h <= n - n//2 - 1).
  Attesters see yes=h+X, no=n-h-X, overrule iff 2(h+X)-n > m  (h >= floor((n+m)/2)+1-X).
"""
import math
from math import comb
def binom_cdf(k, n, p):
    return sum(comb(n, i) * p**i * (1-p)**(n-i) for i in range(k+1))
def binom_sf(k, n, p):
    return sum(comb(n, i) * p**i * (1-p)**(n-i) for i in range(k+1, n+1))

print("=== thresholds ===")
for n in (32, 128):
    m = n * 40 // 100
    theft = math.ceil((n - m) / 2)                       # n - 2X <= m from here
    hmax = n - n // 2 - 1                                # proposer builds empty iff h <= this
    hmin_at_X = lambda X: (n + m) // 2 + 1 - X           # attesters overrule from this h up
    grief = next(X for X in range(n) if hmin_at_X(X) <= hmax)
    window = hmax - hmin_at_X(grief) + 1
    print(f"n={n}: m={m}  theft X>={theft}  griefing X>={grief}  (h window at X={grief}: {window} value(s), X-7 at 32)")
    print(f"   majority-only stop X>={n - n//2}   margin alone passes at {m+1} present, majority needs {n//2+1}, all three {max(m, n//2)+1}")

print("\n=== other margins (record section 5) ===")
for pct in (35, 30, 25, 20):
    for n in (32,):
        m = n * pct // 100
        theft = math.ceil((n - m) / 2)
        hmax = n - n // 2 - 1
        grief = next(X for X in range(n) if (n + m) // 2 + 1 - X <= hmax)
        print(f"margin {pct}% at {n}: theft X>={theft}, griefing X>={grief}")

print("\n=== theft/griefing odds, Bin(32, alpha) (record tables 3-4, equal-shares column) ===")
for a in (0.10, 0.20, 0.25, 1/3):
    print(f"alpha={a:.3f}: theft P(X>=10)={binom_sf(9, 32, a):.4g}  (record 8.1e-4/0.090/0.26/0.66)   "
          f"grief P(X>=8)={binom_sf(7, 32, a):.3g}  (record 1%/30%/57%/88%)")

print("\n=== upgrade epochs: P(Bin(32, 1-q) <= k) per slot, q = unregistered stake ===")
rows = [  # (q, record below-13, record below-17)
    (0.008, "<1e-12", "<1e-12"), (0.061, "<1e-12", "8.6e-12"), (0.10, "<1e-12", "1.3e-08"),
    (0.20, "1.9e-07", "1.5e-04"), (0.278, "4.4e-05", "0.63%"), (0.30, "1.4e-04", "1.4%"),
    (0.327, "5.2e-04", "3.2%"), (0.40, "0.84%", "16.5%"), (0.50, "10.8%", "57.0%"),
]
for q, rec13, rec17 in rows:
    p13 = binom_cdf(12, 32, 1 - q)
    p17 = binom_cdf(16, 32, 1 - q)
    print(f"q={q:5.1%}: below-13={p13:.2e} (record {rec13})   below-17={p17:.4%} (record {rec17})   "
          f"over 64 slots: {64*p17:.2f} expected, P(>=1)={1 - (1 - p17)**64:.2%}")
