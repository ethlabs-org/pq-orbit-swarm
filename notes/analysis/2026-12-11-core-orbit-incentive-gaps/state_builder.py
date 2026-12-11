"""Constructed PQ beacon states at mainnet stake, for running the spec's own reward code.

Run from a consensus-specs checkout at the record's SHA after `make build`, with its virtualenv's
python (see README.md). Nothing here re-implements reward arithmetic: the scripts call the spec.
"""
ETH = 10**9
TOKEN = [0]  # see use_token_cache_keys; build_state bumps it
EPOCHS_PER_YEAR = 365.25 * 225  # 82,181.25

# Populations from notes/analysis/2026-12-10-rewards-and-issuance.md (candidates outside the core)
# and notes/analysis/2026-12-10-maxeb-8192.md (core share of stake). Active stake 42.58M ETH.
TOTAL_STAKE_ETH = 42_580_000
POPULATIONS = {
    # name: (candidates outside the core C, core share of stake)
    "today": (662_821, 0.771),  # core share not published for this population; Hegota's is used
    "hegota": (298_223, 0.771),
    "plateau": (91_540, 0.913),
}


def compounding_credentials(spec, cap_eth):
    """0x02 credentials with the stored maximum (bytes 1-2, ETH, little-endian)."""
    return (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX
        + int(cap_eth).to_bytes(2, "little")
        + b"\x00" * 9
        + b"\x22" * 20
    )


def make_validator(spec, i, eth):
    if eth > 32:
        creds = compounding_credentials(spec, 8192)
    else:
        creds = spec.ETH1_ADDRESS_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x22" * 20
    return spec.Validator(
        pubkey=spec.XMSSPubkey(i.to_bytes(8, "little") + b"\x00" * 28),
        withdrawal_credentials=creds,
        activation_eligibility_epoch=spec.GENESIS_EPOCH,
        activation_epoch=spec.GENESIS_EPOCH,
        exit_epoch=spec.FAR_FUTURE_EPOCH,
        withdrawable_epoch=spec.FAR_FUTURE_EPOCH,
        effective_balance=eth * ETH,
    )


def core_balances(core_share):
    """6,144 core balances in ETH summing to core_share of the active stake, at most 8,192 each.

    The cut (smallest core balance) is 273 ETH, the Hegota forecast's; seats below the cap rise
    linearly from it.
    """
    target = core_share * TOTAL_STAKE_ETH
    seats, cap, low = 6144, 8192, 273
    for at_cap in range(seats, 0, -1):
        rest = seats - at_cap
        # linear from low to high over `rest` seats, average (low + high) / 2
        need = target - at_cap * cap
        if rest == 0:
            if need <= 0:
                continue
            break
        avg = need / rest
        if low <= avg <= (low + cap) / 2:
            high = 2 * avg - low
            step = (high - low) / max(rest - 1, 1)
            return [cap] * at_cap + [round(low + k * step) for k in range(rest)]
    raise ValueError("no core composition")


def build_state(spec, population="hegota", orbit_eth=None, epoch=10):
    """A state at the start of ``epoch`` holding:

    - the core: 6,144 validators (`core_balances`);
    - the orbit of the previous, current and next epoch: 2,048 validators with balances
      ``orbit_eth`` (default 2,038 at 32 ETH and 10 at 256 ETH);
    - filler validators of 8,192 ETH that carry the rest of the stake outside the core. They are
      active but in no attesting set; ``orbit_candidate_count`` is set to the population's C, so the
      orbit's scale is C / 2,048 as on mainnet.

    Returns (state, core, orbit, fillers) as index lists.
    """
    from eth_consensus_specs.test.helpers.genesis import create_genesis_state
    from eth_consensus_specs.utils import xmss

    xmss.xmss_active = False
    count_outside, core_share = POPULATIONS[population]
    core_eth = core_balances(core_share)
    if orbit_eth is None:
        orbit_eth = [32] * 2038 + [256] * 10
    assert len(orbit_eth) == spec.config.ORBIT_SIZE
    outside_eth = TOTAL_STAKE_ETH - sum(core_eth)
    filler_count = round((outside_eth - sum(orbit_eth)) / 8192)
    balances = core_eth + list(orbit_eth) + [8192] * filler_count

    state = create_genesis_state(spec, [32 * ETH] * 64, spec.MIN_ACTIVATION_BALANCE)
    state.validators = spec.Validators(
        data=[make_validator(spec, i, eth) for i, eth in enumerate(balances)]
    )
    n = len(balances)
    state.balances = spec.Balances(data=[eth * ETH for eth in balances])
    state.previous_epoch_participation = [spec.ParticipationFlags(0)] * n
    state.current_epoch_participation = [spec.ParticipationFlags(0)] * n
    state.inactivity_scores = [spec.Uint64(0)] * n

    core = list(range(len(core_eth)))
    orbit = list(range(len(core_eth), len(core_eth) + len(orbit_eth)))
    fillers = list(range(len(core_eth) + len(orbit_eth), n))

    state.slot = spec.compute_start_slot_at_epoch(epoch)
    for e in (epoch - 1, epoch, epoch + 1):
        state.attesting_sets[e % spec.ATTESTING_SET_EPOCHS] = spec.AttestingSet(
            epoch=e,
            core=spec.AttestingSetIndices(data=core),
            orbit=spec.AttestingSetIndices(data=orbit),
            orbit_candidate_count=spec.Uint64(count_outside),
        )
    # Finalized two epochs back: no inactivity leak
    root = spec.get_block_root(state, epoch - 2)
    state.finalized_checkpoint = spec.Checkpoint(epoch=epoch - 2, root=root)
    state.current_justified_checkpoint = spec.Checkpoint(epoch=epoch - 1, root=root)
    state.previous_justified_checkpoint = spec.Checkpoint(epoch=epoch - 2, root=root)
    TOKEN[0] += 1
    assert not spec.is_in_inactivity_leak(state)
    return state, core, orbit, fillers


def use_token_cache_keys(spec):
    """Make the pyspec's memoization cheap on large registries.

    The pyspec memoizes get_total_active_stake, get_base_reward and others under a key that hashes
    the whole validator registry on every call, which makes one epoch of rewards on ~9,400
    validators take hours. This keys those caches on the state object and a token instead; the
    caller bumps ``token[0]`` after changing validators or attesting sets. It also calls
    compute_balance_weighted_selection uncached. The functions computed are the spec's own;
    only when their results are reused changes.
    """
    token = TOKEN
    spec._registry_key = lambda state: (id(state), token[0])
    spec.compute_balance_weighted_selection = spec._compute_balance_weighted_selection
    return token


def all_flags(spec):
    flags = spec.ParticipationFlags(0)
    for flag_index in range(len(spec.PARTICIPATION_FLAG_WEIGHTS)):
        flags = spec.add_flag(flags, flag_index)
    return flags
