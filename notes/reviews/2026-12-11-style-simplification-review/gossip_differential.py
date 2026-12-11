"""
Uncommitted differential harness for the style-simplification review.

Runs each of the five PQ gossip validations on the same generated inputs through
the generated spec modules at the two SHAs, and asserts identical verdicts and
reasons. Each module builds its own genesis state and objects, so no type
crosses between the two worlds. The module paths come from the environment:
PQ_AFTER_SPEC and PQ_BEFORE_SPEC point at the generated pq spec files for the
after and before SHAs, of the preset being run. Not part of the test suite;
delete after running.
"""

import importlib.util
import os
from pathlib import Path

from eth_consensus_specs.test.context import (
    default_activation_threshold,
    default_balances,
    spec_state_test,
    with_phases,
)
from eth_consensus_specs.test.helpers.genesis import create_genesis_state
from eth_consensus_specs.test.helpers.attestations import (
    get_valid_attestation,
    to_single_attestation,
)
from eth_consensus_specs.test.helpers.block import (
    build_empty_block_for_next_slot,
    sign_block,
)
from eth_consensus_specs.test.helpers.constants import PQ
from eth_consensus_specs.test.helpers.fork_choice import (
    get_genesis_forkchoice_store_and_block,
)
from eth_consensus_specs.test.helpers.gloas.proposer_preferences import (
    build_signed_proposer_preferences,
)
from eth_consensus_specs.test.helpers.gossip import (
    get_seen,
    get_store_from_state,
    run_validate_gossip,
)
from eth_consensus_specs.test.helpers.keys import privkeys
from eth_consensus_specs.test.helpers.proposer_slashings import (
    get_valid_proposer_slashing,
)
from eth_consensus_specs.test.helpers.signatures import get_dummy_signature, sign
from eth_consensus_specs.test.helpers.state import (
    next_epoch,
    state_transition_and_sign_block,
)


def load_spec(env_var, name):
    path = Path(os.environ[env_var])
    module_spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def mirror_config(reference, module):
    """Apply the fixture's fork-epoch overrides (forks at or before PQ start at genesis)
    to ``module``'s own config, in ``module``'s own types."""
    overrides = {
        name: module.Epoch(int(value))
        for name, value in reference.config._asdict().items()
        if name.endswith("_FORK_EPOCH") and int(value) == int(reference.GENESIS_EPOCH)
    }
    module.config = module.config._replace(**overrides)


def genesis_state(spec):
    """A genesis state for ``spec``, built like the test fixture's own."""
    count = int(spec.SLOTS_PER_EPOCH) * 8
    return create_genesis_state(
        spec=spec,
        validator_balances=[spec.MAX_EFFECTIVE_BALANCE] * count,
        activation_threshold=default_activation_threshold(spec),
    )


def proposer_domain_root(spec, state, message):
    domain = spec.get_domain(
        state, spec.DOMAIN_BEACON_PROPOSER, spec.compute_epoch_at_slot(message.slot)
    )
    return spec.compute_signing_root(message, domain)


def one_block_store(spec, state):
    """A genesis store plus one validly signed block, whose root the PTC attests to."""
    store, anchor_block = get_genesis_forkchoice_store_and_block(spec, state)
    block = build_empty_block_for_next_slot(spec, state)
    signed_block = state_transition_and_sign_block(spec, state, block)
    block_root = signed_block.message.hash_tree_root()
    store.blocks[block_root] = signed_block.message
    store.block_states[block_root] = state.copy()
    return store, block_root


def advanced_store(spec, state, target_slot):
    """A genesis store advanced slot-by-slot to ``target_slot`` with empty blocks."""
    store, anchor_block = get_genesis_forkchoice_store_and_block(spec, state)
    while state.slot < target_slot:
        block = build_empty_block_for_next_slot(spec, state)
        signed_block = state_transition_and_sign_block(spec, state, block)
        block_root = signed_block.message.hash_tree_root()
        store.blocks[block_root] = signed_block.message
        store.block_states[block_root] = state.copy()
    return store


def ptc_message(spec, state, slot, beacon_block_root, validator_index):
    data = spec.PayloadAttestationData(
        beacon_block_root=beacon_block_root,
        slot=slot,
        payload_present=True,
        blob_data_available=True,
    )
    message = spec.PayloadAttestationMessage(
        validator_index=spec.ValidatorIndex(validator_index),
        data=data,
        signature=get_dummy_signature(spec),
    )
    domain = spec.get_domain(state, spec.DOMAIN_PTC_ATTESTER, spec.compute_epoch_at_slot(slot))
    signing_root = spec.compute_signing_root(data, domain)
    message.signature = sign(spec, privkeys[validator_index], signing_root)
    return message


def scenario(spec, state):
    """Build each gossip scenario with ``spec``'s own types and run its validations.

    Returns a list of (label, [verdicts]) where verdicts are (result, reason)
    tuples, one per call: a duplicate case runs its validation twice on one
    ``Seen``.
    """
    cases = []

    # validate_beacon_block_gossip
    store, anchor_block = get_genesis_forkchoice_store_and_block(spec, state)
    block = build_empty_block_for_next_slot(spec, state)
    block.body.signed_execution_payload_bid.message.parent_block_hash = state.latest_block_hash
    assert not spec.is_parent_node_full(store, block)
    signed_block = sign_block(spec, state, block, proposer_index=block.proposer_index)
    current_time_ms = spec.compute_time_at_slot_ms(
        store.genesis_time_ms, signed_block.message.slot
    )
    cases.append((
        "block valid", "valid",
        dict(seen=get_seen(spec), store=store, signed_beacon_block=signed_block,
             current_time_ms=current_time_ms + 500), False,
    ))
    dummy_block = spec.SignedBeaconBlock(
        message=signed_block.message, signature=get_dummy_signature(spec)
    )
    cases.append((
        "block dummy signature", "reject",
        dict(seen=get_seen(spec), store=store, signed_beacon_block=dummy_block,
             current_time_ms=current_time_ms + 500), False,
    ))
    other = (int(block.proposer_index) + 1) % len(state.validators)
    wrong_block = spec.SignedBeaconBlock(
        message=signed_block.message,
        signature=sign(spec, privkeys[other], proposer_domain_root(spec, state, block)),
    )
    cases.append((
        "block wrong signer", "reject",
        dict(seen=get_seen(spec), store=store, signed_beacon_block=wrong_block,
             current_time_ms=current_time_ms + 500), False,
    ))
    cases.append((
        "block duplicate", "ignore",
        dict(seen=get_seen(spec), store=store, signed_beacon_block=signed_block,
             current_time_ms=current_time_ms + 500), True,
    ))

    # validate_proposer_slashing_gossip
    proposer_slashing = get_valid_proposer_slashing(spec, state, signed_1=True, signed_2=True)
    cases.append((
        "slashing valid", "valid",
        dict(seen=get_seen(spec), store=store, proposer_slashing=proposer_slashing), False,
    ))
    dummy_slash = proposer_slashing.copy()
    dummy_slash.signed_header_2.signature = get_dummy_signature(spec)
    cases.append((
        "slashing dummy signature", "reject",
        dict(seen=get_seen(spec), store=store, proposer_slashing=dummy_slash), False,
    ))
    slashed_index = int(proposer_slashing.signed_header_1.message.proposer_index)
    wrong_slash = proposer_slashing.copy()
    wrong_slash.signed_header_2.signature = sign(
        spec,
        privkeys[(slashed_index + 1) % len(state.validators)],
        proposer_domain_root(spec, state, wrong_slash.signed_header_1.message),
    )
    cases.append((
        "slashing wrong signer", "reject",
        dict(seen=get_seen(spec), store=store, proposer_slashing=wrong_slash), False,
    ))
    cases.append((
        "slashing duplicate", "ignore",
        dict(seen=get_seen(spec), store=store, proposer_slashing=proposer_slashing), True,
    ))

    # validate_beacon_attestation_gossip
    att_state = state.copy()
    next_epoch(spec, att_state)
    att_store, _ = get_store_from_state(spec, att_state)
    head_root = spec.get_head(att_store).root
    future = att_state.copy()
    spec.process_slots(future, future.slot + 2 * spec.SLOTS_PER_EPOCH)
    attestation = to_single_attestation(
        spec,
        future,
        get_valid_attestation(spec, future, beacon_block_root=head_root, signed=False),
    )
    committees_per_slot = spec.get_committee_count_per_slot(
        future, attestation.data.target.epoch
    )
    subnet_id = spec.compute_subnet_for_attestation(
        committees_per_slot, attestation.data.slot, attestation.committee_index
    )
    att_time = (
        spec.compute_time_at_slot_ms(att_store.genesis_time_ms, attestation.data.slot) + 500
    )
    att_kwargs = dict(
        store=att_store, attestation=attestation,
        current_time_ms=att_time, subnet_id=subnet_id, block_payload_statuses={},
    )
    cases.append(("attestation valid", "valid", dict(seen=get_seen(spec), **att_kwargs), False))
    dummy_att = attestation.copy()
    dummy_att.signature = get_dummy_signature(spec)
    cases.append((
        "attestation dummy signature", "reject",
        dict(seen=get_seen(spec), **{**att_kwargs, "attestation": dummy_att}), False,
    ))
    committee = spec.get_beacon_committee(
        future, attestation.data.slot, attestation.committee_index
    )
    att_domain = spec.get_domain(
        att_state, spec.DOMAIN_BEACON_ATTESTER, attestation.data.target.epoch
    )
    wrong_att = attestation.copy()
    wrong_att.signature = sign(
        spec, privkeys[int(committee[1])], spec.compute_signing_root(attestation.data, att_domain)
    )
    cases.append((
        "attestation wrong signer", "reject",
        dict(seen=get_seen(spec), **{**att_kwargs, "attestation": wrong_att}), False,
    ))
    outsider = next(i for i in range(len(state.validators)) if i not in committee)
    stray_att = attestation.copy()
    stray_att.attester_index = spec.ValidatorIndex(outsider)
    cases.append((
        "attestation non-committee attester", "reject",
        dict(seen=get_seen(spec), **{**att_kwargs, "attestation": stray_att}), False,
    ))
    cases.append(("attestation duplicate", "ignore", dict(seen=get_seen(spec), **att_kwargs), True))

    # validate_payload_attestation_message_gossip
    ptc_state = state.copy()
    ptc_store, block_root = one_block_store(spec, ptc_state)
    ptc = spec.get_ptc(ptc_state, ptc_state.slot)
    ptc_time = spec.compute_time_at_slot_ms(ptc_store.genesis_time_ms, ptc_state.slot)
    message = ptc_message(spec, ptc_state, ptc_state.slot, block_root, int(ptc[0]))
    ptc_kwargs = dict(
        store=ptc_store, payload_attestation_message=message, current_time_ms=ptc_time
    )
    cases.append(("ptc message valid", "valid", dict(seen=get_seen(spec), **ptc_kwargs), False))
    dummy_ptc = message.copy()
    dummy_ptc.signature = get_dummy_signature(spec)
    cases.append((
        "ptc message dummy signature", "reject",
        dict(seen=get_seen(spec), **{**ptc_kwargs, "payload_attestation_message": dummy_ptc}), False,
    ))
    wrong_ptc = message.copy()
    other_signer = next(i for i in range(len(state.validators)) if i != int(ptc[0]))
    wrong_ptc.signature = sign(
        spec,
        privkeys[other_signer],
        spec.compute_signing_root(
            message.data,
            spec.get_domain(
                ptc_state, spec.DOMAIN_PTC_ATTESTER, spec.compute_epoch_at_slot(ptc_state.slot)
            ),
        ),
    )
    cases.append((
        "ptc message wrong signer", "reject",
        dict(seen=get_seen(spec), **{**ptc_kwargs, "payload_attestation_message": wrong_ptc}), False,
    ))
    outsider_ptc = next(i for i in range(len(state.validators)) if i not in ptc)
    stray_ptc = ptc_message(spec, ptc_state, ptc_state.slot, block_root, outsider_ptc)
    cases.append((
        "ptc message non-ptc validator", "reject",
        dict(seen=get_seen(spec), **{**ptc_kwargs, "payload_attestation_message": stray_ptc}), False,
    ))
    cases.append(("ptc message duplicate", "ignore", dict(seen=get_seen(spec), **ptc_kwargs), True))

    # validate_proposer_preferences_gossip
    prefs_state = state.copy()
    target_slot = spec.compute_start_slot_at_epoch(spec.Epoch(spec.MIN_SEED_LOOKAHEAD + 1))
    prefs_store = advanced_store(spec, prefs_state, target_slot)
    signed_prefs = build_signed_proposer_preferences(spec, prefs_state)
    prefs_time = spec.compute_time_at_slot_ms(prefs_store.genesis_time_ms, prefs_state.slot) + 100
    prefs_kwargs = dict(
        store=prefs_store, signed_proposer_preferences=signed_prefs, current_time_ms=prefs_time
    )
    cases.append(("preferences valid", "valid", dict(seen=get_seen(spec), **prefs_kwargs), False))
    dummy_prefs = signed_prefs.copy()
    dummy_prefs.signature = get_dummy_signature(spec)
    cases.append((
        "preferences dummy signature", "reject",
        dict(seen=get_seen(spec), **{**prefs_kwargs, "signed_proposer_preferences": dummy_prefs}),
        False,
    ))
    wrong_prefs = signed_prefs.copy()
    wrong_prefs.signature = sign(
        spec,
        privkeys[(int(wrong_prefs.message.validator_index) + 1) % len(prefs_state.validators)],
        spec.compute_signing_root(
            wrong_prefs.message,
            spec.compute_domain(
                spec.DOMAIN_PROPOSER_PREFERENCES,
                spec.compute_fork_version(
                    spec.compute_epoch_at_slot(wrong_prefs.message.proposal_slot)
                ),
                prefs_state.genesis_validators_root,
            ),
        ),
    )
    cases.append((
        "preferences wrong signer", "reject",
        dict(seen=get_seen(spec), **{**prefs_kwargs, "signed_proposer_preferences": wrong_prefs}),
        False,
    ))
    cases.append((
        "preferences duplicate", "ignore", dict(seen=get_seen(spec), **prefs_kwargs), True,
    ))

    results = []
    for label, expected, kwargs, run_twice in cases:
        verdicts = []
        for _ in range(2 if run_twice else 1):
            verdicts.append(run_validate_gossip(spec, **kwargs))
        results.append((label, expected, verdicts))
    return results


@with_phases([PQ])
@spec_state_test
def test_differential_gossip_validations(spec, state):
    after = load_spec("PQ_AFTER_SPEC", "pq_after")
    before = load_spec("PQ_BEFORE_SPEC", "pq_before")
    mirror_config(spec, after)
    mirror_config(spec, before)

    after_results = scenario(after, genesis_state(after))
    before_results = scenario(before, genesis_state(before))

    assert len(after_results) == len(before_results)
    for (a_label, a_expected, a_verdicts), (b_label, _, b_verdicts) in zip(
        after_results, before_results, strict=True
    ):
        assert a_label == b_label, f"scenario order diverged: {a_label} vs {b_label}"
        assert a_verdicts == b_verdicts, (
            f"{a_label}: after={a_verdicts} before={b_verdicts}"
        )
        assert a_verdicts[-1][0] == a_expected, f"{a_label}: got {a_verdicts}, expected {a_expected}"

    print("\n=== DIFFERENTIAL RESULTS (verdicts identical for after and before) ===")
    for label, expected, verdicts in after_results:
        print(f"{label}: {verdicts}")
    print(f"=== {len(after_results)} cases, every after/before pair identical ===")
    yield "post", None
