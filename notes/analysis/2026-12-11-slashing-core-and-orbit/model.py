"""
What slashing costs one validator on pq-orbit, restated from the spec at
ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2 in integer Gwei.

Each function restates one spec rule without calling the spec, so that
spec_runs.py can check the restatement against the pyspec and mainnet.py can
use it at mainnet sizes:

- flag_penalty: what get_flag_index_deltas charges a slashed validator in one
  epoch (source and target penalties; no head penalty; orbit members scaled by
  orbit_candidate_count over the orbit size, each flag on its own).
- eb_update: process_effective_balance_updates (Electra hysteresis).
- exit_epochs: compute_exit_epoch_and_update_churn (Gloas) for a batch of exits.
- withdrawable / processing_epoch / in_window: slash_validator's withdrawable
  epoch and the epoch at which process_slashings reads the slashings vector.
- correlation: process_slashings (Electra) for one validator.
Outside an inactivity leak a slashed validator's inactivity score returns to 0
every epoch, so it pays no inactivity penalty; that is all this module needs.
"""

ETH = 10**9
INC = ETH
WEIGHT_DENOMINATOR = 64
SOURCE_WEIGHT, TARGET_WEIGHT = 15, 27
MIN_SLASHING_PENALTY_QUOTIENT = 4096
MULTIPLIER = 3
HYSTERESIS_INCREMENT = INC // 4
DOWNWARD = HYSTERESIS_INCREMENT * 1
UPWARD = HYSTERESIS_INCREMENT * 5


def isqrt(n):
    x, y = n, (n + 1) // 2
    while y < x:
        x, y = y, (y + n // y) // 2
    return x


def base_reward_per_increment(total_active_stake_gwei, base_reward_factor=64):
    return INC * base_reward_factor // isqrt(total_active_stake_gwei)


def flag_penalty(eb, brpi, orbit_count=None, orbit_len=None):
    """Penalty of one epoch for an eligible validator without flags."""
    base = eb // INC * brpi
    src = base * SOURCE_WEIGHT // WEIGHT_DENOMINATOR
    tgt = base * TARGET_WEIGHT // WEIGHT_DENOMINATOR
    if orbit_count is not None:
        src = src * orbit_count // orbit_len
        tgt = tgt * orbit_count // orbit_len
    return src + tgt


def initial_penalty(eb):
    return eb // MIN_SLASHING_PENALTY_QUOTIENT


def eb_update(eb, bal, max_eb):
    if bal + DOWNWARD < eb or eb + UPWARD < bal:
        return min(bal - bal % INC, max_eb)
    return eb


def exit_churn(total, quotient, min_churn):
    churn = max(min_churn, total // quotient)
    return churn - churn % INC


def exit_epochs(balances, current_epoch, churn, earliest_exit_epoch=0, to_consume=0, max_seed_lookahead=4):
    """Exit epochs of validators that initiate exits in this order, all in current_epoch."""
    out = []
    for b in balances:
        earliest = max(earliest_exit_epoch, current_epoch + 1 + max_seed_lookahead)
        if earliest_exit_epoch < earliest:
            to_consume = churn
        if b > to_consume:
            extra = (b - to_consume - 1) // churn + 1
            earliest += extra
            to_consume += extra * churn
        to_consume -= b
        earliest_exit_epoch = earliest
        out.append(earliest)
    return out, earliest_exit_epoch, to_consume


def withdrawable(exit_epoch, slash_epoch, delay, vector):
    return max(exit_epoch + delay, slash_epoch + vector)


def processing_epoch(withdrawable_epoch, vector):
    return withdrawable_epoch - vector // 2


def in_window(slash_epoch, p, vector):
    """Whether the slashings vector still holds slash_epoch's entry when process_slashings runs at p."""
    return p - slash_epoch <= vector - 1


def last_exit_in_window(slash_epoch, delay, vector):
    """Latest exit epoch whose correlation penalty still sees its own slashing."""
    return slash_epoch + 3 * vector // 2 - delay - 1


def correlation(eb, slashed_sum, total):
    adjusted = min(slashed_sum * MULTIPLIER, total)
    return adjusted // (total // INC) * (eb // INC)
