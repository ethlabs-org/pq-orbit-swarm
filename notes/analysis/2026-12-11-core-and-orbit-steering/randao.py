"""
What the last RANDAO mix of epoch e moves in epoch e + 2, run on the spec
(mainnet preset).

    python randao.py MIXES [ORBIT_CANDIDATES] [F_CORE] [A_ORBIT] [TAG]

State: a full core of 4,030 validators at 8,192 ETH and 2,114 at 300-799 ETH
(no validator outside the core shares the cut's balance), and ORBIT_CANDIDATES validators at 32 ETH outside it. A
staker owns F_CORE of the 8,192-ETH validators and A_ORBIT of the 32-ETH ones,
picked at random. For each of MIXES alternative mixes of epoch e (as a proposer
at the end of e would produce by publishing or withholding), the script copies
the state, fixes the attesting set of e + 2 with `process_attesting_set_update`
and records, from the spec's own functions:

- the core of e + 2 (asserted identical across mixes: no outsider ties at the cut);
- the staker's orbit seats (`compute_orbit` through the update);
- the staker's PTC seats in each slot of e + 2 (`compute_ptc`).

Proposals are not computed: `get_beacon_proposer_indices` draws from all
candidates with its own seed, whatever the core and orbit, as in Gloas.

Prints one JSON line per mix, then a summary line.
"""

import json
import random
import sys

from harness import load_spec, make_state, mix, step

MIXES = int(sys.argv[1])
NO = int(sys.argv[2]) if len(sys.argv) > 2 else 40000
F_CORE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
A_ORBIT = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25
TAG = sys.argv[5] if len(sys.argv) > 5 else "randao"

spec = load_spec()
rng = random.Random(TAG)
ebs = [8192] * 4030 + [300 + (i % 500) for i in range(2114)] + [32] * NO
big = list(range(4030))
small = list(range(6144, 6144 + NO))
staker = set(rng.sample(big, round(F_CORE * len(big)))) | set(
    rng.sample(small, round(A_ORBIT * len(small)))
)
base = make_state(spec, ebs, seed_tag=(TAG, "init"))
# One update so the state holds e, e + 1 and the carried budget is settled
step(spec, base, mix((TAG, "warm")))

core_ref = None
rows = []
for r in range(MIXES):
    s = base.copy()
    target, info = step(spec, s, mix((TAG, r)))
    aset = spec.get_attesting_set(s, spec.Epoch(target))
    core = tuple(int(i) for i in aset.core)
    if core_ref is None:
        core_ref = core
    assert core == core_ref, "core moved with the mix"
    orbit = [int(i) for i in aset.orbit]
    ptc = []
    for k in range(spec.SLOTS_PER_EPOCH):
        slot = spec.Slot(target * spec.SLOTS_PER_EPOCH + k)
        members = [int(i) for i in spec.compute_ptc(s, slot)]
        ptc.append(sum(i in staker for i in members))
    row = dict(
        mix=r,
        orbit_seats=sum(i in staker for i in orbit),
        orbit_size=len(orbit),
        orbit_candidates=int(aset.orbit_candidate_count),
        ptc_seats=ptc,
    )
    rows.append(row)
    print(json.dumps(row), flush=True)

n_staker_orbit = sum(1 for i in small if i in staker)
print(
    json.dumps(
        dict(
            summary=True,
            mixes=MIXES,
            orbit_candidates=rows[0]["orbit_candidates"],
            staker_orbit_candidates=n_staker_orbit,
            staker_core_stake_share=round(
                sum(ebs[i] for i in core_ref if i in staker) / sum(ebs[i] for i in core_ref), 4
            ),
            core_identical_across_mixes=True,
        )
    )
)
