"""
Model of what one proposer's choice of the last RANDAO mix of an epoch buys in
the orbit draw and the PTC of the epoch after next. Checked against the spec
runs of `randao.py`.

    python randao_model.py check RUN.jsonl   # compare with a randao.py run
    python randao_model.py mainnet           # mainnet tables

A proposer who holds the last k slots of epoch e can publish or withhold each
block; with VRF reveals the mix of e takes one of up to 2^k values. It knows
its own reveal, so it can compute both mixes before deciding. For the orbit
the model takes the last slot (k = 1) and the rule "withhold only when the
extra orbit pay exceeds the block's value", and reports its net expected value
per last slot held. For the PTC it reports the best of 2^k mixes.

Orbit: the staker's orbit seats are hypergeometric (2,048 drawn without
replacement from the orbit candidates, n_a of them the staker's). Each seat
pays, at full participation, one epoch of attestation rewards multiplied by
candidates / 2,048 (`get_flag_index_deltas`), plus the proposer's share for
including it, which goes to someone else.

PTC: `compute_ptc` walks the slot's committee in its shuffled order and
accepts each member with probability b / 8,192 until it has 32 seats. The
model simulates that walk on committees drawn from the core and orbit. Its
seat counts match Bin(32, v) with v the staker's share of attesting stake, as
the ptc-at-32 record found; `check` prints both against the spec runs. Thresholds: 10 of 32 "no" votes suffice to drop a timely payload
under the 40% margin when the staker also proposes the next block (see the
committee-security record), 17 of 32 is a strict majority.

Mainnet inputs, from earlier records (Hegotá forecast): 42.58M ETH active,
attestation flags pay 2.23% a year and proposals 0.32% a year at full
participation (rewards-and-issuance); 298,223 candidates outside the core,
bar 283 ETH (core-entry-and-churn). The execution value
of a block is not modelled; the cost of withholding is the consensus reward
plus whatever the block's payload was worth.
"""

import json
import math
import random
import sys

EPOCHS_PER_YEAR = 365.25 * 225
ORBIT_SIZE = 2048
PTC = 32
MAXEB = 8192


def hypergeom_pmf(N, K, n):
    lo, hi = max(0, n - (N - K)), min(n, K)

    def lc(a, b):
        return math.lgamma(a + 1) - math.lgamma(b + 1) - math.lgamma(a - b + 1)

    den = lc(N, n)
    return {x: math.exp(lc(K, x) + lc(N - K, n - x) - den) for x in range(lo, hi + 1)}


def max_gain(pmf, options):
    """E[max of `options` iid draws] - E[draw]."""
    xs = sorted(pmf)
    mean = sum(x * pmf[x] for x in xs)
    cdf = 0.0
    emax = 0.0
    prev = 0.0
    for x in xs:
        cdf += pmf[x]
        emax += x * (min(cdf, 1.0) ** options - prev)
        prev = min(cdf, 1.0) ** options
    return emax - mean, mean


def ptc_slot_seats(core, orbit, staker_core, staker_orbit, samples, rng):
    """
    Monte Carlo of `compute_ptc` for one slot: the slot's committee is
    len(core)/32 core members and len(orbit)/32 orbit members in shuffled order
    (drawn lazily, without replacement); the walk accepts each member with
    probability b / 8,192 until it has 32 seats, wrapping to the start.
    core and orbit are lists of effective balances, staker_* the positions the
    staker owns. Returns the staker's seat counts, one per sample.
    """
    cs, os_ = len(core) // 32, len(orbit) // 32
    out = []
    for _ in range(samples):
        members = []
        used_c, used_o = set(), set()
        rc, ro = cs, os_
        seats = mine = 0
        pos = 0
        while seats < PTC:
            if pos < len(members):
                b, m = members[pos]
            elif rc + ro > 0:
                if rng.random() * (rc + ro) < rc:
                    i = rng.randrange(len(core))
                    while i in used_c:
                        i = rng.randrange(len(core))
                    used_c.add(i)
                    b, m = core[i], i in staker_core
                    rc -= 1
                else:
                    i = rng.randrange(len(orbit))
                    while i in used_o:
                        i = rng.randrange(len(orbit))
                    used_o.add(i)
                    b, m = orbit[i], i in staker_orbit
                    ro -= 1
                members.append((b, m))
            else:
                pos = 0
                continue
            if rng.random() * MAXEB < b:
                seats += 1
                mine += m
            pos += 1
            if pos == cs + os_:
                pos = 0
        out.append(mine)
    return out


def tails(seats, thresholds):
    return {t: sum(x >= t for x in seats) / len(seats) for t in thresholds}


def check(path):
    rows = [json.loads(line) for line in open(path) if line.startswith("{")]
    runs = [r for r in rows if "orbit_seats" in r]
    summ = [r for r in rows if r.get("summary")][0]
    NO = summ["orbit_candidates"]
    na = summ["staker_orbit_candidates"]
    pmf = hypergeom_pmf(NO, na, ORBIT_SIZE)
    mean = sum(x * p for x, p in pmf.items())
    var = sum((x - mean) ** 2 * p for x, p in pmf.items())
    seats = [r["orbit_seats"] for r in runs]
    m = sum(seats) / len(seats)
    v = sum((s - m) ** 2 for s in seats) / (len(seats) - 1)
    print(f"orbit seats over {len(seats)} mixes: spec mean {m:.1f} var {v:.1f}; model mean {mean:.1f} var {var:.1f}")
    # PTC: the randao.py state (staker: a quarter of the 8,192-ETH members and
    # the same share of orbit seats as of orbit candidates)
    rng = random.Random(3)
    core = [8192] * 4030 + [300 + (i % 500) for i in range(2114)]
    staker_core = set(range(round(0.25 * 4030)))
    orbit = [32] * 2048
    staker_orbit = set(range(round(na / NO * 2048)))
    model = ptc_slot_seats(core, orbit, staker_core, staker_orbit, 100000, rng)
    mt = tails(model, [10, 13, 17])
    pm = sum(model) / len(model)
    pv = sum((x - pm) ** 2 for x in model) / (len(model) - 1)
    slots = [s for r in runs for s in r["ptc_seats"]]
    sm = sum(slots) / len(slots)
    sv = sum((s - sm) ** 2 for s in slots) / (len(slots) - 1)
    print(f"PTC seats per slot over {len(slots)} slots: spec mean {sm:.2f} var {sv:.2f}; walk model mean {pm:.2f} var {pv:.2f}")
    v = sm / PTC
    print(f"  Bin(32, {v:.4f}) from the spec mean: var {PTC * v * (1 - v):.2f}")
    for t in (10, 13, 17):
        emp = sum(s >= t for s in slots) / len(slots)
        bt = sum(math.comb(PTC, k) * v**k * (1 - v) ** (PTC - k) for k in range(t, PTC + 1))
        print(f"  P(seats >= {t}): spec {emp:.4f}; walk model {mt[t]:.4f}; Bin {bt:.4f}")
    # Best of 2 and of 4 mixes, from the runs themselves
    for opts in (2, 4):
        groups = [runs[i : i + opts] for i in range(0, len(runs) - opts + 1, opts)]
        for t in (10, 13):
            single = sum(any(s >= t for s in r["ptc_seats"]) for r in runs) / len(runs)
            best = sum(any(any(s >= t for s in r["ptc_seats"]) for r in g) for g in groups) / len(groups)
            print(
                f"  epochs with a slot of >= {t} seats: 1 mix {single:.3f}; best of {opts} mixes {best:.3f}"
                f" (model 1-(1-p)^{opts}: {1 - (1 - single) ** opts:.3f})"
            )
        og = [max(r["orbit_seats"] for r in g) - m for g in groups]
        mg, _ = max_gain(pmf, opts)
        print(f"  orbit gain, best of {opts}: spec {sum(og) / len(og):.1f} seats; model {mg:.1f}")


def mainnet():
    active = 42.58e6
    att_rate = 0.0223 / EPOCHS_PER_YEAR  # per ETH and epoch
    block_cl = 0.0032 * active / (EPOCHS_PER_YEAR * 32)
    NO = 298223
    scale = NO / ORBIT_SIZE
    print(f"consensus reward of one block: {block_cl:.4f} ETH; orbit pay multiplier {scale:.1f}")
    print("Orbit: the proposer of an epoch's last slot computes both mixes (it knows its own reveal) and")
    print("withholds only when the extra orbit pay exceeds what the block is worth (consensus reward + payload V)")
    cases = [
        ("10% of candidates, 32 ETH", round(0.10 * NO), 32),
        ("25% of candidates, 32 ETH", round(0.25 * NO), 32),
        ("1/3 of candidates, 32 ETH", round(NO / 3), 32),
        ("100k ETH at 281 ETH", round(100e3 / 281), 281),
        ("1M ETH at 281 ETH", round(1e6 / 281), 281),
        ("3M ETH at 281 ETH", round(3e6 / 281), 281),
    ]
    for name, na, b in cases:
        pmf = hypergeom_pmf(NO, na, ORBIT_SIZE)
        seat = b * att_rate * scale
        g, mean = max_gain(pmf, 2)
        # Distribution of (seats if withheld) - (seats if published), iid draws
        diff = {}
        for x, px in pmf.items():
            for y, py in pmf.items():
                if px * py > 1e-15:
                    diff[x - y] = diff.get(x - y, 0.0) + px * py
        parts = []
        for V in (0.0, 0.05):
            cost = block_cl + V
            p_w = sum(p for d, p in diff.items() if d * seat > cost)
            ev = sum(p * (d * seat - cost) for d, p in diff.items() if d * seat > cost)
            parts.append(f"V={V}: withholds {p_w:.3f} of the time, net {ev:.5f} ETH")
        stake = na * b
        # The staker holds the last slot of an epoch about stake / active of the time
        per_year = EPOCHS_PER_YEAR * stake / active
        ev0 = sum(p * (d * seat - block_cl) for d, p in diff.items() if d * seat > block_cl)
        print(
            f"  {name}: mean {mean:.1f} seats, a seat pays {seat:.5f} ETH, best of 2 +{g:.1f} seats;"
            f" per last slot held: " + "; ".join(parts)
            + f"; a year at V=0 {ev0 * per_year:.1f} ETH on {stake / 1e3:.0f}k ETH ({ev0 * per_year / stake:.4%})"
        )
    print("PTC of one epoch (32 slots): staker with share f of core stake in 8,192-ETH validators, spread orbit share f")
    rng = random.Random(5)
    core = [MAXEB] * 3900 + [283 + (i % 518) for i in range(2244)]
    print(f"  Hegotá core modelled as 3,900 validators at 8,192 ETH and 2,244 at 283-800 ETH ({sum(core) / 1e6:.2f}M ETH)")
    core_stake = sum(core)
    orbit = [32] * ORBIT_SIZE
    for f in (0.10, 0.20, 0.25, 1 / 3):
        n_big = round(f * core_stake / MAXEB)
        seats = ptc_slot_seats(
            core, orbit, set(range(n_big)), set(range(round(f * ORBIT_SIZE))), 100000, rng
        )
        tl = tails(seats, [10, 17])
        parts = []
        for t in (10, 17):
            ep = 1 - (1 - tl[t]) ** 32
            parts.append(
                f">= {t}: per slot {tl[t]:.2e}, epoch has one {ep:.3f}, best of 2 {1 - (1 - ep) ** 2:.3f},"
                f" best of 4 {1 - (1 - ep) ** 4:.3f}"
            )
        print(f"  f={f:.2f} (mean {sum(seats) / len(seats):.1f} seats): " + "; ".join(parts))
        # Payload drops need the staker's PTC seats at slot s and its proposal
        # at s + 1. Count such slots in an epoch (proposals drawn by stake share
        # f, independent of the PTC, as they use another seed), and the best of
        # 2^k mixes.

        def epoch_events():
            return sum(rng.choice(seats) >= 10 and rng.random() < f for _ in range(32))

        draws = [epoch_events() for _ in range(20000)]
        mean = sum(draws) / len(draws)
        best = {}
        for opts in (2, 4):
            groups = [draws[i : i + opts] for i in range(0, len(draws), opts)]
            best[opts] = sum(max(g) for g in groups) / len(groups)
        print(
            f"    slots with >= 10 PTC seats and the next proposal: {mean:.2f} an epoch;"
            f" best of 2 mixes {best[2]:.2f}, of 4 {best[4]:.2f}"
        )


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check(sys.argv[2])
    else:
        mainnet()
