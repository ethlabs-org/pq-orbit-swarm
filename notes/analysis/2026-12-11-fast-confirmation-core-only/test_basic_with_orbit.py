"""
The three flows of test/phase0/fast_confirmation/test_basic.py on a state with
a core smaller than the registry and a non-empty orbit.

Not part of the test suite. It was run in ethlabs-org/consensus-specs on
work/119-fcr-tests at bb2445fe44d05d246ba07bb12842cb3329d627cb, and again at
cb55393e95929f733db4288e9d16b5bbc451bd6c (a merge of pq-orbit at
81116d48b8ff0fa50ff4d19b22045c64d5df71d3), whose test changes do not touch what
this file uses. To rerun: copy this file to
tests/core/pyspec/eth_consensus_specs/test/pq/fast_confirmation/ (with an empty
__init__.py) and run

    make test fork=pq k=test_basic_with_orbit

Result of that command: 3 passed.
"""

from eth_consensus_specs.test.context import (
    MINIMAL,
    never_bls,
    spec_configured_state_test,
    with_phases,
    with_presets,
)
from eth_consensus_specs.test.helpers.constants import PQ
from eth_consensus_specs.test.helpers.fast_confirmation import FCRTest

CORE = 48
ORBIT = 8
SIZES = {"CORE_SIZE": CORE, "ORBIT_SIZE": ORBIT}


def check_sets(spec, store, fcr_test):
    """
    From epoch 2 the head state seats CORE core and ORBIT orbit validators, and
    fork choice counts the core only.
    """
    head_state = store.block_states[fcr_test.head_root()]
    epoch = spec.get_current_epoch(head_state)
    attesting_set = spec.get_attesting_set(head_state, epoch)
    # The test state is built before the sizes are overridden, so its sets of
    # epochs 0 and 1 seat every validator in the core
    if epoch >= 2:
        assert len(attesting_set.core) == CORE
        assert len(attesting_set.orbit) == ORBIT
    else:
        assert len(attesting_set.core) == len(head_state.validators)
        assert len(attesting_set.orbit) == 0
    assert spec.get_fork_choice_indices(head_state) == set(attesting_set.core)
    return attesting_set


def check_orbit_votes_weigh_nothing(spec, store, fcr_store, fcr_test, attesting_set):
    """
    The support of the head, as the rule reads it, is the stake of the core
    validators of the observed justified state that voted for it; orbit voters
    with a stored vote for it add nothing. Return the number of such voters.
    """
    balance_source = spec.get_current_balance_source(fcr_store)
    voters = spec.get_fork_choice_indices(balance_source)
    root = fcr_test.head_root()
    node = spec.get_node_for_root(root)
    counted = 0
    orbit_voted = 0
    for index, message in store.latest_messages.items():
        if not spec.is_ancestor(store, spec.get_supported_node(store, message), node):
            continue
        if index in voters:
            counted += int(balance_source.validators[index].effective_balance)
        else:
            orbit_voted += 1
    assert spec.get_attestation_score(store, node, balance_source) == counted
    return orbit_voted


@with_phases([PQ])
@spec_configured_state_test(SIZES, activate_at_genesis=True)
@with_presets([MINIMAL], reason="too slow")
@never_bls
def test_basic_with_orbit_fast_confirm_epochs(spec, state):
    fcr_test = FCRTest(spec, seed=1)
    store, fcr_store = fcr_test.initialize(state)
    orbit_voted = 0
    for _ in range(4 * spec.SLOTS_PER_EPOCH):
        fcr_test.next_slot_with_block_and_fast_confirmation(participation_rate=100)
        # Ensure head is confirmed
        assert fcr_store.confirmed_root == fcr_test.head_root()
        attesting_set = check_sets(spec, store, fcr_test)
        orbit_voted += check_orbit_votes_weigh_nothing(
            spec, store, fcr_store, fcr_test, attesting_set
        )
    # Orbit members did vote for the blocks checked
    assert orbit_voted > 0
    yield "steps", "meta", len(fcr_test.test_steps)


@with_phases([PQ])
@spec_configured_state_test(SIZES, activate_at_genesis=True)
@with_presets([MINIMAL], reason="too slow")
@never_bls
def test_basic_with_orbit_low_participation(spec, state):
    fcr_test = FCRTest(spec, seed=1)
    store, fcr_store = fcr_test.initialize(state)
    for _ in range(3 * spec.SLOTS_PER_EPOCH):
        fcr_test.next_slot_with_block_and_fast_confirmation(participation_rate=90)
        # Ensure confirmed block is being advanced
        assert spec.get_block_epoch(store, fcr_store.confirmed_root) + 1 >= fcr_test.current_epoch()
        check_sets(spec, store, fcr_test)
    yield "steps", "meta", len(fcr_test.test_steps)


@with_phases([PQ])
@spec_configured_state_test(SIZES, activate_at_genesis=True)
@with_presets([MINIMAL], reason="too slow")
@never_bls
def test_basic_with_orbit_asynchrony_at_epoch_boundary(spec, state):
    fcr_test = FCRTest(spec, seed=1)
    store, fcr_store = fcr_test.initialize(state)

    # Move closer to epoch boundary
    while fcr_test.current_slot() < spec.SLOTS_PER_EPOCH - 2:
        fcr_test.next_slot_with_block_and_fast_confirmation(participation_rate=100)
        # Ensure confirmed block is being advanced
        assert fcr_store.confirmed_root == fcr_test.head_root()

    # Run for a few slots with asynchrony
    while fcr_test.current_slot() < spec.SLOTS_PER_EPOCH + 2:
        fcr_test.next_slot_with_block_and_fast_confirmation(participation_rate=75)
        # Confirmed block is behind the head
        assert fcr_store.confirmed_root != fcr_test.head_root()

    # Restore participation and run for an epoch
    for _ in range(spec.SLOTS_PER_EPOCH):
        fcr_test.next_slot_with_block_and_fast_confirmation(participation_rate=100)
        # Ensure confirmed block is being advanced
        assert spec.get_block_epoch(store, fcr_store.confirmed_root) + 1 >= fcr_test.current_epoch()

    # After asynchrony followed by a period of good participation FCR provides 1-slot delay
    fcr_test.next_slot_with_block_and_fast_confirmation(participation_rate=100)
    assert fcr_store.confirmed_root == fcr_test.head_root()
    check_sets(spec, store, fcr_test)
    yield "steps", "meta", len(fcr_test.test_steps)
