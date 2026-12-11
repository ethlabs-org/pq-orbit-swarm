"""
Inactivity-leak model of one validator in pq-orbit, in exact integer Gwei.

The epoch step below restates, for a single validator, what the spec at
ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667 does to it
at an epoch boundary: process_inactivity_updates (Altair) over
get_eligible_validator_indices (PQ), get_flag_index_deltas (PQ, orbit flag
deltas scaled by orbit_candidate_count // len(orbit)), get_inactivity_penalty_deltas
(Bellatrix quotient) and process_effective_balance_updates (Electra hysteresis).
spec_runs.py checks it against the pyspec at every epoch for every validator.

No dependency outside the Python standard library.
"""

from math import exp, lgamma, log

GWEI = 10**9
INCREMENT = 10**9
WEIGHTS = (15, 27, 14)  # source, target, head (PQ incentivization weights)
HEAD = 2
WEIGHT_DENOMINATOR = 64
BIAS = 4
RECOVERY = 16
QUOTIENT = 2**24  # INACTIVITY_PENALTY_QUOTIENT_BELLATRIX
EPOCHS_PER_DAY = 225
BASE_REWARD_FACTOR = 64


def isqrt(n):
    x, y = n, (n + 1) // 2
    while y < x:
        x, y = y, (y + n // y) // 2
    return x


def base_reward_per_increment(total_active_stake_gwei):
    return INCREMENT * BASE_REWARD_FACTOR // isqrt(total_active_stake_gwei)


def epoch_step(
    *,
    eb,
    bal,
    score,
    eligible,
    in_orbit,
    participated,
    leak,
    brpi,
    part_incr=0,
    active_incr=1,
    count=1,
    orbit_len=1,
):
    """
    One validator through one epoch boundary, before effective balance
    updates. ``participated`` means all three flags set (the runs set all or
    none). Returns (balance, score).
    """
    if not eligible:
        return bal, score
    # process_inactivity_updates
    if participated:
        score = max(score - 1, 0)
    else:
        score += BIAS
    if not leak:
        score = max(score - RECOVERY, 0)
    # get_flag_index_deltas, one flag at a time, scaled at the end for the orbit
    base_reward = eb // INCREMENT * brpi
    for flag, weight in enumerate(WEIGHTS):
        reward = penalty = 0
        if participated:
            if not leak:
                reward = base_reward * weight * part_incr // (active_incr * WEIGHT_DENOMINATOR)
        elif flag != HEAD:
            penalty = base_reward * weight // WEIGHT_DENOMINATOR
        if in_orbit:
            reward = reward * count // orbit_len
            penalty = penalty * count // orbit_len
        bal = max(bal + reward - penalty, 0)
    # get_inactivity_penalty_deltas
    if not participated:
        bal = max(bal - eb * score // (BIAS * QUOTIENT), 0)
    return bal, score


def effective_balance_update(eb, bal, max_eb):
    down = INCREMENT // 4 * 1  # HYSTERESIS_INCREMENT * HYSTERESIS_DOWNWARD_MULTIPLIER
    up = INCREMENT // 4 * 5  # HYSTERESIS_INCREMENT * HYSTERESIS_UPWARD_MULTIPLIER
    if bal + down < eb or eb + up < bal:
        return min(bal - bal % INCREMENT, max_eb)
    return eb


# ---------------------------------------------------------------------------
# Mainnet-size quantities


def core_offline_path(eb_eth, epochs, brpi):
    """
    An offline core validator from the first leak epoch on: balance after each
    epoch and its effective balance after that epoch's update, exact. Its
    score starts at 0 (no leak before).
    """
    eb = bal = eb_eth * GWEI
    score = 0
    out = []
    for _ in range(epochs):
        bal, score = epoch_step(
            eb=eb, bal=bal, score=score, eligible=True, in_orbit=False, participated=False,
            leak=True, brpi=brpi,
        )
        eb = effective_balance_update(eb, bal, eb_eth * GWEI)
        out.append((bal, eb))
    return out


def pool_offline_loss(eb_eth, n_draws, r_num, r_den, brpi):
    """
    Loss of an offline validator outside the core drawn ``n_draws`` times in a
    leak, at scale r = r_num // r_den (orbit_candidate_count over orbit size).
    Its balance moves only on draws; the loss is small enough that its
    effective balance does not move (checked by the caller's assertion).
    """
    eb = bal = eb_eth * GWEI
    score = 0
    for _ in range(n_draws):
        bal, score = epoch_step(
            eb=eb, bal=bal, score=score, eligible=True, in_orbit=True, participated=False,
            leak=True, brpi=brpi, count=r_num, orbit_len=r_den,
        )
    assert effective_balance_update(eb, bal, eb) == eb
    return eb - bal


def binom_pmf(n, k, p):
    if p in (0, 1):
        return float((p == 1) == (k == n))
    return exp(lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + k * log(p) + (n - k) * log(1 - p))


def binom_dist(n, p, eps=1e-15):
    """(k, pmf) pairs of Binomial(n, p) carrying all but ``eps`` of the mass."""
    mean = n * p
    sd = (n * p * (1 - p)) ** 0.5
    lo = max(0, int(mean - 12 * sd - 5))
    hi = min(n, int(mean + 12 * sd + 5))
    pairs = [(k, binom_pmf(n, k, p)) for k in range(lo, hi + 1)]
    return [(k, w) for k, w in pairs if w > eps]


def quantile(pairs_value_weight, q):
    pairs = sorted(pairs_value_weight)
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc >= q:
            return v
    return pairs[-1][0]


# ---------------------------------------------------------------------------
# Options for the orbit's leak (no spec code; models of the rules described in
# the record). Each returns the inactivity loss, as a fraction of effective
# balance, of an offline validator outside the core over a leak of N epochs,
# leaving out flag penalties (equal in expectation under every option) and the
# effective-balance decrease (below 0.25 ETH for 32 ETH, below 1% of the loss
# for larger balances over the horizons used).


def leak_fraction_status_quo(n):
    """n draws: the j-th charges 4j / 2^26."""
    return n * (n + 1) / 2 / QUOTIENT


def leak_fraction_scaled(n, r):
    """
    The rewards record's trial: a drawn miss raises the score by 4r and is
    charged r times its score less the extra raise, 4r(j-1) + 4.
    """
    return r * (r * n * (n - 1) / 2 + n) / QUOTIENT


def leak_fraction_core(n):
    return n * (n + 1) / 2 / QUOTIENT


def leak_fraction_sticky(first_draw, n_epochs):
    """
    Sticky miss: from its first drawn miss on, the validator is scored and
    charged every epoch as a core validator is, unscaled. ``first_draw`` is
    the 1-based epoch of the first draw, or None.
    """
    if first_draw is None or first_draw > n_epochs:
        return 0.0
    return leak_fraction_core(n_epochs - first_draw + 1)


def restoration_epochs(x, eb_eth, brpi, max_epochs=20000):
    """
    Epochs of leak until 3 * online >= 2 * (online + offline) for a core whose
    stake share x is offline, all at ``eb_eth``, every core validator the same
    size, with entry frozen. Exact per-validator path for the offline side.
    """
    path = core_offline_path(eb_eth, max_epochs, brpi)
    online = 1 - x
    for t, (_, eb) in enumerate(path, start=1):
        offline = x * eb / (eb_eth * GWEI)
        if 3 * online >= 2 * (online + offline):
            return t
    return None


def restoration_epochs_continuous(x):
    """1 - f = exp(-t^2 / 2^25) with f = 1 - (1 - x) / (2x), flag penalties left out."""
    keep = (1 - x) / (2 * x)
    return (-log(keep) * 2 * QUOTIENT) ** 0.5

