"""
Shared harness: build a pq BeaconState by hand and advance its attesting sets
one epoch at a time with the spec's own `process_attesting_set_update`.

Run from a consensus-specs checkout at
ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667 after
`make build`, with that checkout's virtual environment:

    <consensus-specs>/.venv/bin/python <script>.py

What the harness does and does not do:

- Effective balances are set directly by the scenario (top-ups, withdrawals,
  consolidations are modelled as their effect on effective balance at a given
  epoch). Rewards and penalties do not move them.
- Exits are modelled by setting `exit_epoch` (and `withdrawable_epoch`).
- Each epoch the scenario supplies the RANDAO mix of the current epoch; the
  harness writes it where `get_seed` reads it for the epoch after next, calls
  `process_attesting_set_update`, and moves the state to the next epoch.
- Finality is kept one epoch behind, so no inactivity leak.

`xcheck.py` checks that this gives the same attesting sets and carried budget
as full `process_epoch` transitions on the minimal preset.
"""

import hashlib

ETH = 10**9


def load_spec(preset="mainnet", **config):
    if preset == "mainnet":
        from eth_consensus_specs.pq import mainnet as spec
    else:
        from eth_consensus_specs.pq import minimal as spec
    if config:
        spec.config = spec.config._replace(**config)
    return spec


def mix(tag):
    return hashlib.sha256(repr(tag).encode()).digest()


def make_validator(spec, index, eb_eth):
    return spec.Validator(
        pubkey=spec.XMSSPubkey(index.to_bytes(8, "little") + b"\x00" * 28),
        vrf_root=spec.VRFRoot(),
        withdrawal_credentials=spec.Bytes32(b"\x02" + b"\x00" * 31),
        effective_balance=int(eb_eth * ETH),
        slashed=False,
        activation_eligibility_epoch=0,
        activation_epoch=0,
        exit_epoch=spec.FAR_FUTURE_EPOCH,
        withdrawable_epoch=spec.FAR_FUTURE_EPOCH,
    )


def make_state(spec, ebs_eth, epoch=16, seed_tag="init"):
    """
    A state at the last slot of ``epoch`` whose validators hold ``ebs_eth``
    (effective balance in ETH, whole numbers), all active. The attesting sets
    of ``epoch`` and ``epoch + 1`` are set as the upgrade sets them
    (`get_core_entrants` with an empty core, the first CORE_SIZE), so the
    first update starts from a full core.
    """
    state = spec.BeaconState()
    state.slot = epoch * spec.SLOTS_PER_EPOCH + spec.SLOTS_PER_EPOCH - 1
    state.validators = [make_validator(spec, i, b) for i, b in enumerate(ebs_eth)]
    state.balances = [int(b * ETH) for b in ebs_eth]
    state.finalized_checkpoint = spec.Checkpoint(epoch=epoch - 1)
    epoch = int(epoch)
    for e in range(epoch - 3, epoch + 2):
        state.randao_mixes[e % spec.EPOCHS_PER_HISTORICAL_VECTOR] = mix((seed_tag, e))
    for e in (spec.Epoch(epoch), spec.Epoch(epoch + 1)):
        cands = spec.get_attesting_candidates(state, e)
        core = spec.get_core_entrants(state, e, set(), cands)[: spec.config.CORE_SIZE]
        state.attesting_sets[e % spec.ATTESTING_SET_EPOCHS] = spec.compute_attesting_set(
            state, e, sorted(core), cands
        )
    return state


def current_epoch(spec, state):
    return int(spec.get_current_epoch(state))


def step(spec, state, mix_bytes):
    """
    End the current epoch e: write e's mix, fix the attesting set of e + 2 with
    the spec, move to the last slot of e + 1. Returns (target epoch, info).
    """
    e = current_epoch(spec, state)
    state.randao_mixes[e % spec.EPOCHS_PER_HISTORICAL_VECTOR] = mix_bytes
    target = spec.Epoch(e + spec.MIN_SEED_LOOKAHEAD + 1)
    carry_in = int(state.core_entry_balance)
    prev_core = list(spec.get_attesting_set(state, spec.Epoch(target - 1)).core)
    churn = int(spec.get_core_entry_churn_limit(state))
    cands = spec.get_attesting_candidates(state, target)
    cset = set(cands)
    staying = [i for i in prev_core if i in cset]
    budget = int(spec.get_core_entry_budget(state, prev_core, staying))
    spec.process_attesting_set_update(state)
    new_core = list(spec.get_attesting_set(state, target).core)
    entered = sorted(set(new_core) - set(prev_core))
    left = sorted(set(prev_core) - set(new_core))
    info = dict(
        target=int(target),
        carry_in=carry_in,
        churn=churn,
        budget=budget,
        carry_out=int(state.core_entry_balance),
        entered=entered,
        left=left,
        entered_balance=sum(int(state.validators[i].effective_balance) for i in entered),
    )
    state.slot += spec.SLOTS_PER_EPOCH
    state.finalized_checkpoint = spec.Checkpoint(epoch=current_epoch(spec, state) - 1)
    return int(target), info


def core_of(spec, state, epoch):
    return set(int(i) for i in spec.get_attesting_set(state, spec.Epoch(epoch)).core)


def orbit_of(spec, state, epoch):
    return set(int(i) for i in spec.get_attesting_set(state, spec.Epoch(epoch)).orbit)
