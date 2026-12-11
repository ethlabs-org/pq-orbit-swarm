"""Numbers for the light-client options on pq-orbit (ethlabs-org/consensus-specs pq-orbit @ fcf6be687).

Every input is a spec constant at that SHA or a figure from an earlier record, cited inline.
Run: python3 model.py   (standard library only; output in results.txt)
"""
from math import ceil, comb, log2

ETH = 1
SLOTS_PER_EPOCH = 32
EPOCHS_PER_DAY = 225
SLOTS_PER_DAY = SLOTS_PER_EPOCH * EPOCHS_PER_DAY

# Spec constants (pq-orbit fcf6be687 beacon-chain.md, Gloas churn functions, mainnet config)
XMSS_SIG = 1894            # XMSS_SIGNATURE_SIZE
XMSS_KEY = 36              # XMSSPubkey (Bytes36)
CORE_SIZE = 6144
ORBIT_SIZE = 2048
PTC_SIZE_PQ = 32
CHURN_LIMIT_QUOTIENT_GLOAS = 32768
CONSOLIDATION_CHURN_LIMIT_QUOTIENT = 65536
MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA = 128
MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS = 256
INDEXED_ATT_DATA = 128     # AttestationData: slot 8 + index 8 + root 32 + 2 checkpoints of 40
VALIDATOR_INDEX = 8

# Populations: core stake and T (attesting-set stake), in ETH.
# notes/analysis/2026-12-10-core-entry-and-churn.md, weak subjectivity table.
POPS = {
    "today's credentials (2,048 cap)": dict(core=12.25e6, T=12.34e6, ws_days=4.8),
    "Hegota forecast": dict(core=33.08e6, T=33.14e6, ws_days=5.1),
    "plateau": dict(core=39.21e6, T=39.30e6, ws_days=5.1),
}
# Signers needed for 2/3 of core stake, largest first.
# Hegota / plateau: validators at 8,192 ETH in the consolidation forecast behind the design
# overview (3,457 and 3,952); 2/3 of the core is reached inside that block. Core stake here is
# the design overview's (33.66M / 39.87M), the population those counts come from.
# Today's credentials: 6,216 validators >= 1,892 ETH hold 12.41M (registry at slot 15,841,664,
# upgrade-epoch-fork-choice-weights record), mean ~1,996 ETH.
SIGNERS_TWO_THIRDS = {
    "today's credentials (2,048 cap)": ceil(2 / 3 * 12.25e6 / 1996),
    "Hegota forecast": ceil(2 / 3 * 33.66e6 / 8192),
    "plateau": ceil(2 / 3 * 39.87e6 / 8192),
}
assert 3457 * 8192 >= 2 / 3 * 33.66e6 and 3952 * 8192 >= 2 / 3 * 39.87e6

REGISTRY = 2_422_032       # validators in the registry at slot 15,841,664; exited included


def churns(T):
    exit_ = max(MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA, T // CHURN_LIMIT_QUOTIENT_GLOAS)
    act = min(MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS, exit_)
    cons = T // CONSOLIDATION_CHURN_LIMIT_QUOTIENT
    entry = cons // 2
    return exit_, act, cons, entry


def binom_tail(n, p, k):
    """P(X >= k), X ~ Bin(n, p)."""
    return sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))


def progressive_branch_depth(index):
    """Hashes from a leaf of a ProgressiveList (EIP-7916) to its root, with the length mixin.
    Subtrees hold 1, 4, 16, ... leaves; subtree j (0-based) has depth 2j and sits j+1 levels
    down the spine."""
    start, j = 0, 0
    while start + 4**j <= index:
        start += 4**j
        j += 1
    return 2 * j + (j + 1) + 1


def multiproof_hashes(m, n_leaves_subtree_depth, spine):
    """Rough sibling count for m random leaves in one subtree of the given depth, plus a
    shared spine: each leaf needs the levels below where paths merge."""
    if m == 0:
        return 0
    return int(m * max(n_leaves_subtree_depth - log2(m), 1) + spine)


def kb(x):
    return f"{x / 1024:,.0f} KB" if x < 1024**2 else f"{x / 1024**2:,.1f} MB"


print("## 1. Core turnover (stake), from the churn limits\n")
print("| Population | Core entry churn a day | Worst case a day (all churn spent in the core, WS weights) | Share of core a day, entry only / worst | WS period |")
print("| --- | ---: | ---: | ---: | ---: |")
for name, p in POPS.items():
    e, a, c, n = churns(p["T"])
    entry_day = n * EPOCHS_PER_DAY
    worst_day = (e + a / 3 + c + n) * EPOCHS_PER_DAY
    print(f"| {name} | {entry_day/1e3:,.0f}k ETH | {worst_day/1e3:,.0f}k ETH | "
          f"{entry_day/p['core']:.2%} / {worst_day/p['core']:.2%} | {p['ws_days']} days |")

# Honest exits of today's seat holders: mean 0.037 seats an epoch over 90 days of mainnet
# (upgrade-epoch-fork-choice-weights record)
print(f"\nToday's seat holders leaving (mean 0.037 seats/epoch, 90 days): {0.037 * EPOCHS_PER_DAY:.1f} seats a day")

print("\n## 2. Bytes and verifications of one certificate that 2/3 of the core voted for a checkpoint\n")
per_signer = XMSS_SIG + VALIDATOR_INDEX
print("| Population | Signers for 2/3 of core stake | Raw certificate | XMSS verifications (26-43 us each) |")
print("| --- | ---: | ---: | ---: |")
for name, n in SIGNERS_TWO_THIRDS.items():
    raw = n * per_signer + SLOTS_PER_EPOCH * INDEXED_ATT_DATA
    print(f"| {name} | {n:,} | {kb(raw)} | {n:,} ({n*26e-6:.2f}-{n*43e-6:.2f} s) |")

print("\n## 3. Holding the core: bootstrap and refresh\n")
depth = progressive_branch_depth(REGISTRY)
print(f"Branch from a validator record at index ~{REGISTRY:,} to the registry root: {depth} hashes ({depth*32} B)")
# Subtree that holds index ~2.4M: depth 22 (4^11 leaves); spine above it ~12 levels.
sub_depth, spine = 22, 12
record = XMSS_KEY + 8 + 6 * 32  # key, effective balance, siblings inside the Validator container
for m in (CORE_SIZE, 200, 50, 10):
    h = multiproof_hashes(m, sub_depth, spine)
    total = h * 32 + m * (record + VALIDATOR_INDEX)
    label = "bootstrap (whole core)" if m == CORE_SIZE else f"refresh with {m} new members"
    print(f"- {label}: ~{kb(total)} (multiproof {h:,} hashes)")
print(f"- core keys held by the client: {CORE_SIZE} x {XMSS_KEY} B = {kb(CORE_SIZE*XMSS_KEY)}; "
      f"with indices and balances {kb(CORE_SIZE*(XMSS_KEY+16))}")

print("\n## 4. Sampled certificates: k core members drawn by stake with the client's own randomness\n")
print("P(a fake checkpoint passes) for an adversary holding share f of core stake, accept if >= t*k sampled sigs are valid:\n")
print("| k | t | f = 1/3 | f = 0.40 | f = 0.50 | honest miss at h = 0.95 | at h = 0.80 | at h = 0.67 | bytes |")
print("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
for k in (64, 128, 256):
    for t in (0.5, 0.6, 2 / 3):
        need = ceil(t * k)
        fake = [binom_tail(k, f, need) for f in (1 / 3, 0.40, 0.50)]
        miss = [1 - binom_tail(k, h, need) for h in (0.95, 0.80, 0.67)]
        b = k * (per_signer + INDEXED_ATT_DATA)
        print(f"| {k} | {t:.2f} | {fake[0]:.1e} | {fake[1]:.1e} | {fake[2]:.1e} | "
              f"{miss[0]:.1e} | {miss[1]:.1e} | {miss[2]:.1e} | {kb(b)} |")

print("\n## 5. Today's sync committee and the PTC, for comparison\n")
for f in (1 / 3, 0.40, 0.50):
    sc = binom_tail(512, f, 342)
    ptc = binom_tail(PTC_SIZE_PQ, f, 17)
    print(f"- f = {f:.2f}: sync committee >= 342 of 512: {sc:.1e} a period; "
          f"PTC >= 17 of 32: {ptc:.2%} of slots = {ptc*SLOTS_PER_DAY:,.0f} slots a day")

print("\n## 6. Light-client bytes a day\n")
cert_heg = SIGNERS_TWO_THIRDS["Hegota forecast"] * per_signer + SLOTS_PER_EPOCH * INDEXED_ATT_DATA
cert_today = SIGNERS_TWO_THIRDS["today's credentials (2,048 cap)"] * per_signer + SLOTS_PER_EPOCH * INDEXED_ATT_DATA
samp128 = 128 * (per_signer + INDEXED_ATT_DATA)
leanvm = 205 * 1024        # leanVM README baseline: 1,300 sigs -> 204.4 KiB, ~constant in count
refresh = 140 * 1024       # ~200 new members, section 3
rows = [
    ("Today's sync committee", 25 * 1024 + 0.6 * 1024, 0.6 * 1024 * EPOCHS_PER_DAY, 0.3 * 1024 * SLOTS_PER_DAY),
    ("Core, raw certificate", cert_heg + refresh, cert_heg * EPOCHS_PER_DAY, None),
    ("Core, sampled k=128", samp128 + refresh, samp128 * EPOCHS_PER_DAY, None),
    ("Core, leanVM/zk proof of the certificate", leanvm + refresh, leanvm * EPOCHS_PER_DAY, None),
    ("Epoch committee of 512 signing a checkpoint", 342 * per_signer + 18 * 1024, 342 * per_signer * EPOCHS_PER_DAY, None),
    ("PTC, 32 consecutive slot majorities", 32 * 17 * (per_signer + 80), 32 * 17 * (per_signer + 80) * EPOCHS_PER_DAY, None),
    ("Proposer signatures, every block", None, None, SLOTS_PER_DAY * (XMSS_SIG + 300)),
]
print("| Option | One check a day | Finality every epoch | Every slot |")
print("| --- | ---: | ---: | ---: |")
for name, once, epoch, slot in rows:
    f = lambda x: "-" if x is None else kb(x)
    print(f"| {name} | {f(once)} | {f(epoch)} | {f(slot)} |")
print(f"\n(Raw certificate at today's credentials: {kb(cert_today)} a check.)")
