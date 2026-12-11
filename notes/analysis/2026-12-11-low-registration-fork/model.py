"""
Model of pq-orbit's upgrade with partial registration, at
ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2.
Standard library only. spec_runs.py checks every function here against the
pyspec's own upgrade on small Heze states; mainnet.py applies them to the
snapshot that extract.py writes.

A validator is a dict with keys:
  eff       effective balance in ETH (Heze caps it at 2,048)
  prefix    withdrawal credential prefix, 0, 1 or 2
  exiting   1 if it is already exiting in Heze (Heze removed its registration)
  skim      1 if its balance is above its maximum effective balance
  entity    entity id
  pos       its index in the full validator list (the sweep scans every record)
Registration is a set of positions; merge sources map a source position to a
target position.
"""

import math
import random

GWEI = 10**9
EPOCHS_PER_DAY = 225
EPOCHS_PER_YEAR = 225 * 365.25

# Mainnet values at the base SHA (configs/mainnet.yaml, presets/mainnet/*.yaml)
MAINNET = dict(
    CORE_SIZE=6144,
    ORBIT_SIZE=2048,
    PTC_SIZE_PQ=32,
    MAX_EFFECTIVE_BALANCE_PQ=8192,
    CHURN_LIMIT_QUOTIENT_GLOAS=32768,
    CONSOLIDATION_CHURN_LIMIT_QUOTIENT=65536,
    MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA=128,
    MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS=256,
    MAX_WITHDRAWALS_PER_PAYLOAD=16,
    MAX_VALIDATORS_PER_WITHDRAWALS_SWEEP=16384,
    UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY=16384,
    BASE_REWARD_FACTOR=64,
    PROPOSER_SCORE_BOOST=40,
    SLOTS_PER_EPOCH=32,
)


def isqrt(n):
    return math.isqrt(n)


# ---------------------------------------------------------------- the upgrade


def apply_merges(validators, registered, merges, p):
    """
    merge_consolidation_registrations at the fork: each source's balance moves
    to its target (one hop), the target's effective balance is set from its new
    balance up to MAX_EFFECTIVE_BALANCE_PQ, and the source exits with nothing.
    Returns new effective balances by position. Balances are taken as whole ETH
    at the effective balance (the model has no sub-ETH balances).
    """
    eff = {v["pos"]: v["eff"] for v in validators}
    excess = {}
    moved = {}
    for source, target in merges.items():
        if target not in registered:
            continue
        moved[target] = moved.get(target, 0) + eff[source]
        eff[source] = 0
    for target, amount in moved.items():
        total = eff[target] + amount
        eff[target] = min(total, p["MAX_EFFECTIVE_BALANCE_PQ"])
        excess[target] = total - eff[target]
    return eff, excess


def core_and_orbit(validators, registered, eff, p, seed=0):
    """
    compute_upgrade_attesting_set for the upgrade epoch: the core is the
    CORE_SIZE largest non-exiting registered validators by effective balance,
    ties broken uniformly at random (the spec hashes the epoch's orbit seed with
    the index); the orbit is ORBIT_SIZE drawn uniformly from the rest.
    """
    rng = random.Random(seed)
    candidates = [
        v["pos"] for v in validators if v["pos"] in registered and not v["exiting"] and eff[v["pos"]] > 0
    ]
    tiebreak = {pos: rng.random() for pos in candidates}
    ranked = sorted(candidates, key=lambda pos: (-eff[pos], tiebreak[pos]))
    core = ranked[: p["CORE_SIZE"]]
    rest = ranked[p["CORE_SIZE"] :]
    return core, rest


def nakamoto(entity_stake, thresholds=(1 / 3, 1 / 2, 2 / 3)):
    """Smallest number of entities whose stake exceeds each share of the total."""
    total = sum(entity_stake.values())
    stakes = sorted(entity_stake.values(), reverse=True)
    out = []
    for t in thresholds:
        acc = 0
        n = 0
        for s in stakes:
            acc += s
            n += 1
            if acc > t * total:
                break
        out.append(n)
    return out


def binom_cdf_below(n, prob, k):
    """P(X < k) for X ~ Binomial(n, prob)."""
    return sum(math.comb(n, i) * prob**i * (1 - prob) ** (n - i) for i in range(k))


def churns(attesting_stake_eth, p):
    """Gloas churn limits, read from the attesting set's stake T (get_total_active_balance in PQ)."""
    t = attesting_stake_eth
    exit_churn = max(p["MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA"], t // p["CHURN_LIMIT_QUOTIENT_GLOAS"])
    activation = min(p["MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS"], exit_churn)
    consolidation = t // p["CONSOLIDATION_CHURN_LIMIT_QUOTIENT"]
    return dict(
        exit=exit_churn, activation=activation, consolidation=consolidation, core_entry=consolidation // 2
    )


def base_reward_per_increment(stake_eth, p=MAINNET):
    """get_base_reward_per_increment over all active stake S, Gwei per ETH per epoch."""
    return GWEI * p["BASE_REWARD_FACTOR"] // isqrt(stake_eff_gwei(stake_eth))


def stake_eff_gwei(stake_eth):
    return max(stake_eth, 1) * GWEI


def sweep_payloads(positions, record_count, p, start=0):
    """
    Payloads for the validator sweep to pass every record once from ``start``,
    with a withdrawal at each position in ``positions`` (sorted): each payload
    scans up to MAX_VALIDATORS_PER_WITHDRAWALS_SWEEP records and stops at
    MAX_WITHDRAWALS_PER_PAYLOAD withdrawals (no builder or pending partial
    withdrawals ahead of it).
    """
    import bisect

    limit_w = p["MAX_WITHDRAWALS_PER_PAYLOAD"]
    limit_v = p["MAX_VALIDATORS_PER_WITHDRAWALS_SWEEP"]
    shifted = sorted((x - start) % record_count for x in positions)
    pos = 0
    payloads = 0
    while pos < record_count:
        k = bisect.bisect_left(shifted, pos)
        window_end = min(pos + limit_v, record_count)
        found = bisect.bisect_left(shifted, window_end) - k
        payloads += 1
        if found >= limit_w:
            pos = shifted[k + limit_w - 1] + 1
        else:
            pos = window_end
    return payloads


# ---------------------------------------------------------------- one fork


def fork(validators, registered, p=MAINNET, merges=None, seed=0, record_count=None):
    """
    Everything the record reports for one registration outcome at the fork.
    ``registered`` holds the positions with a key registration; ``merges`` maps
    source positions (consolidation entries) to targets.
    """
    merges = merges or {}
    reg = set(registered)
    eff, excess = apply_merges(validators, reg, merges, p)
    sources = {s for s, t in merges.items() if t in reg}
    stays = reg - sources
    core, rest = core_and_orbit(validators, stays, eff, p, seed)
    by_pos = {v["pos"]: v for v in validators}

    heze_stake = sum(v["eff"] for v in validators)  # Heze's active set, exiting included
    s_reg = sum(eff[pos] for pos in stays if not by_pos[pos]["exiting"])
    core_stake = sum(eff[pos] for pos in core)
    orbit_size = min(p["ORBIT_SIZE"], len(rest))
    rest_stake = sum(eff[pos] for pos in rest)
    orbit_expected = rest_stake * orbit_size / len(rest) if rest else 0
    t_stake = core_stake + orbit_expected

    entity_core = {}
    for pos in core:
        e = by_pos[pos]["entity"]
        entity_core[e] = entity_core.get(e, 0) + eff[pos]
    largest_entity, largest_stake = max(entity_core.items(), key=lambda kv: kv[1]) if entity_core else (None, 0)

    # PTC of F and F+1, drawn by Heze over its active set weighted by effective
    # balance: a seat can vote only if its holder kept an XMSS key (not
    # unregistered, not exiting, not a merge source)
    present_stake = sum(by_pos[pos]["eff"] for pos in stays if not by_pos[pos]["exiting"])
    q_present = present_stake / heze_stake
    n = p["PTC_SIZE_PQ"]
    below_majority = binom_cdf_below(n, q_present, n // 2 + 1)
    margin = n * p["PROPOSER_SCORE_BOOST"] // 100
    below_margin = binom_cdf_below(n, q_present, margin + 1)

    out = dict(
        registered_stake=s_reg,
        registered_validators=len([x for x in stays if not by_pos[x]["exiting"]]),
        core_size=len(core),
        core_cut=min(eff[pos] for pos in core) if core else 0,
        core_stake=core_stake,
        core_share_of_registered=core_stake / s_reg if s_reg else 0,
        accountable_safety=core_stake / 3,
        nakamoto=nakamoto(entity_core),
        largest_entity=largest_entity,
        largest_entity_core_share=largest_stake / core_stake if core_stake else 0,
        orbit_candidates=len(rest),
        orbit_size=orbit_size,
        draw_interval_epochs=len(rest) / orbit_size if orbit_size else 0,
        attesting_stake=t_stake,
        churn=churns(int(t_stake), p),
        brpi=base_reward_per_increment(s_reg, p),
        ptc_present_share=q_present,
        ptc_below_majority_per_slot=below_majority,
        ptc_below_margin_per_slot=below_margin,
        unregistered_exec=[
            v["pos"] for v in validators if v["pos"] not in reg and v["prefix"] != 0 and not v["exiting"]
        ],
        unregistered_stake=sum(v["eff"] for v in validators if v["pos"] not in reg and not v["exiting"]),
        bls_locked_stake=sum(v["eff"] for v in validators if v["prefix"] == 0 and not v["exiting"]),
        # Fewer attesting validators than slots leaves a slot without a
        # committee: compute_ptc then fails its assertion at the epoch's end
        halts=len(core) + orbit_size < p["SLOTS_PER_EPOCH"],
        core=core,
        eff=eff,
    )
    if record_count is not None:
        # Registered validators above their maximum are skimmed once a pass;
        # unregistered ones with an address are withdrawn in full in the pass
        # that reaches them after F + UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY
        skims = {pos for pos in stays if by_pos[pos]["skim"] or excess.get(pos, 0) > 0}
        out["sweep_payloads_baseline"] = sweep_payloads(sorted(skims), record_count, p)
        out["sweep_payloads_release"] = sweep_payloads(
            sorted(skims | set(out["unregistered_exec"])), record_count, p
        )
    return out


# ---------------------------------------------------------------- who registers


def registration_order(validators, order, seed=0):
    """
    Units in the order they register. A unit is a list of positions: a whole
    entity, or one validator for "consolidated first". 0x00 and exiting
    validators never register.
    """
    rng = random.Random(seed)
    eligible = [v for v in validators if v["prefix"] != 0 and not v["exiting"]]
    if order == "consolidated":
        tiebreak = {v["pos"]: rng.random() for v in eligible}
        ranked = sorted(eligible, key=lambda v: (-v["eff"], tiebreak[v["pos"]]))
        return [[v["pos"]] for v in ranked]
    entities = {}
    for v in eligible:
        entities.setdefault(v["entity"], []).append(v)
    tiebreak = {e: rng.random() for e in entities}
    stake = {e: sum(v["eff"] for v in vs) for e, vs in entities.items()}
    if order == "large":
        keys = sorted(entities, key=lambda e: (-stake[e], tiebreak[e]))
    elif order == "small":
        keys = sorted(entities, key=lambda e: (stake[e], tiebreak[e]))
    elif order == "random":
        keys = sorted(entities, key=lambda e: tiebreak[e])
    else:
        raise ValueError(order)
    return [[v["pos"] for v in entities[e]] for e in keys]


def register_until(validators, units, share, today_stake):
    """
    Register units in order until their stake reaches ``share`` of today's
    stake; the last unit registers only as many of its validators (in index
    order) as it takes to get there.
    """
    by_pos = {v["pos"]: v for v in validators}
    registered = set()
    acc = 0
    for unit in units:
        for pos in unit:
            if acc >= share * today_stake:
                return registered
            registered.add(pos)
            acc += by_pos[pos]["eff"]
    return registered


def merges_for(validators, registered):
    """
    Every registered entity with a 0x02 validator merges all its other
    registered validators into 8,192-ETH targets at the fork: targets are its
    0x02 validators, largest first, and sources fill each target to 8,192.
    """
    by_entity = {}
    for v in validators:
        if v["pos"] in registered and not v["exiting"] and v["prefix"] != 0:
            by_entity.setdefault(v["entity"], []).append(v)
    merges = {}
    for vs in by_entity.values():
        targets = sorted([v for v in vs if v["prefix"] == 2], key=lambda v: -v["eff"])
        if not targets:
            continue
        sources = sorted([v for v in vs], key=lambda v: v["eff"])
        used = set()
        for target in targets:
            if target["pos"] in used:
                continue
            used.add(target["pos"])
            room = 8192 - target["eff"]
            while sources and room > 0:
                s = sources[0]
                if s["pos"] in used:
                    sources.pop(0)
                    continue
                if s["eff"] > room:
                    break
                sources.pop(0)
                used.add(s["pos"])
                merges[s["pos"]] = target["pos"]
                room -= s["eff"]
    return merges
