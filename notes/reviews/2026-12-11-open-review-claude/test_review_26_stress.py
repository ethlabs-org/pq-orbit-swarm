"""
Stress tests for pq-orbit-swarm review task #26 at ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667.
Copy into tests/core/pyspec/eth_consensus_specs/test/pq/unittests/ and run
`make test fork=pq k=test_item_` (minimal preset). Evidence only, not for merging into consensus-specs.
"""

from eth_consensus_specs.test.context import (
    always_bls,
    spec_state_test,
    with_phases,
    with_presets,
)
from eth_consensus_specs.test.helpers.attestations import build_attestation_data
from eth_consensus_specs.test.helpers.constants import MINIMAL, PQ
from eth_consensus_specs.test.helpers.keys import privkeys, pubkeys
from eth_consensus_specs.test.helpers.signatures import XMSS_TEST_LEAF_INDEX, get_xmss_privkey
from eth_consensus_specs.test.helpers.state import next_epoch, next_slot
from eth_consensus_specs.utils import xmss


def _single_attester_attestation(spec, state, data, committee, attester, signature):
    bits = [index == attester for index in committee]
    return spec.Attestation(
        aggregation_bits=spec.AggregationBits(data=bits),
        data=data,
        signature=spec.XMSSSignatures(data=bytes(signature)),
        committee_bits=spec.CommitteeBits(
            data=[index == 0 for index in range(spec.MAX_COMMITTEES_PER_SLOT)]
        ),
    )


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
@always_bls
def test_item_a_signature_cache_keyed_by_pubkey_and_root(spec, state):
    """
    Two different valid signatures exist for one (pubkey, signing root), so a
    verification cache keyed by (pubkey, signing root) cannot tell a block's
    bytes apart. The spec rejects an attestation whose bytes are invalid; a node
    that skips verification because it already verified a signature for the same
    (pubkey, signing root) accepts it.
    """
    next_slot(spec, state)
    slot = state.slot
    data = build_attestation_data(spec, state, slot, 0)
    committee = spec.get_beacon_committee(state, slot, spec.CommitteeIndex(0))
    attester = committee[0]
    pubkey = state.validators[attester].pubkey
    domain = spec.get_domain(state, spec.DOMAIN_BEACON_ATTESTER, data.target.epoch)
    root = spec.compute_signing_root(data, domain)
    sk = get_xmss_privkey(privkeys[attester])

    # 1. Non-uniqueness: the same message signed at two leaves gives two
    # different byte strings, both valid.
    sig_a = spec.XMSSSignature(xmss.Sign(sk, XMSS_TEST_LEAF_INDEX, root))
    sig_b = spec.XMSSSignature(xmss.Sign(sk, XMSS_TEST_LEAF_INDEX + 1, root))
    assert sig_a != sig_b
    assert spec.xmss_verify(pubkey, root, sig_a)
    assert spec.xmss_verify(pubkey, root, sig_b)
    print("ITEM_A distinct valid signatures for one (pubkey, root):", sig_a != sig_b)

    # 2. A block attestation carrying corrupted bytes for that attester.
    bad = bytearray(bytes(sig_a))
    bad[-1] ^= 0xFF
    bad_sig = spec.XMSSSignature(bytes(bad))
    assert not spec.xmss_verify(pubkey, root, bad_sig)
    attestation = _single_attester_attestation(spec, state, data, committee, attester, bad_sig)

    next_slot(spec, state)
    parent_slot = spec.Slot(state.slot - 1)

    # Spec: the attestation, and so any block carrying it, is invalid.
    spec_state = state.copy()
    try:
        spec.process_attestation(spec_state, attestation, parent_slot)
        spec_accepts = True
    except AssertionError:
        spec_accepts = False
    assert not spec_accepts

    # A node that read validator.md's note as "skip when a signature for the
    # same public key and signing root was already verified" (here, sig_a from
    # gossip) accepts the same attestation.
    verified = {(bytes(pubkey), bytes(root))}
    real_verify = spec.xmss_verify

    def cached_verify(pk, message, signature):
        if (bytes(pk), bytes(message)) in verified:
            return True
        return real_verify(pk, message, signature)

    cached_state = state.copy()
    spec.xmss_verify = cached_verify
    try:
        spec.process_attestation(cached_state, attestation, parent_slot)
        cached_accepts = True
    except AssertionError:
        cached_accepts = False
    finally:
        spec.xmss_verify = real_verify
    assert cached_accepts
    assert spec.hash_tree_root(cached_state) != spec.hash_tree_root(state)
    print("ITEM_A spec accepts:", spec_accepts, "cached reading accepts:", cached_accepts)

    # 3. The same cache keyed by (pubkey, root, signature) rejects it.
    verified_full = {(bytes(pubkey), bytes(root), bytes(sig_a))}

    def full_cached_verify(pk, message, signature):
        if (bytes(pk), bytes(message), bytes(signature)) in verified_full:
            return True
        return real_verify(pk, message, signature)

    full_state = state.copy()
    spec.xmss_verify = full_cached_verify
    try:
        spec.process_attestation(full_state, attestation, parent_slot)
        full_accepts = True
    except AssertionError:
        full_accepts = False
    finally:
        spec.xmss_verify = real_verify
    assert not full_accepts
    print("ITEM_A cache keyed with the signature accepts:", full_accepts)
    yield "post", None


def _epochs_until_topup_applied(spec, state, postponed_count):
    """
    Fill the deposit queue with ``postponed_count`` 1-ETH deposits that name an
    exited, not yet withdrawable validator by its BLS public key (its legacy
    key, as for a validator that did not register), then one 1-ETH top-up for an
    active validator. Return the number of epoch transitions until the top-up
    is applied.
    """
    epoch = spec.get_current_epoch(state)
    exited = spec.ValidatorIndex(len(state.validators) - 1)
    validator = state.validators[exited]
    validator.pubkey = spec.compute_legacy_xmss_pubkey(pubkeys[exited])
    validator.exit_epoch = epoch
    validator.withdrawable_epoch = epoch + spec.config.UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY

    amount = spec.Gwei(10**9)
    for _ in range(postponed_count):
        state.pending_deposits.append(
            spec.PendingDeposit(
                pubkey=pubkeys[exited],
                withdrawal_credentials=validator.withdrawal_credentials,
                amount=amount,
                signature=spec.Bytes96(),
                slot=spec.GENESIS_SLOT,
            )
        )
    honest = spec.ValidatorIndex(0)
    state.pending_deposits.append(
        spec.PendingDeposit(
            pubkey=spec.Bytes48(spec.XMSS_DEPOSIT_PREFIX + state.validators[honest].pubkey),
            withdrawal_credentials=state.validators[honest].withdrawal_credentials,
            amount=amount,
            signature=spec.Bytes96(),
            slot=spec.GENESIS_SLOT,
        )
    )
    epochs = 0
    while True:
        next_epoch(spec, state)
        epochs += 1
        # rewards and penalties also move balances, so look for the top-up in the queue
        still_queued = any(
            d.pubkey == spec.Bytes48(spec.XMSS_DEPOSIT_PREFIX + state.validators[honest].pubkey)
            for d in state.pending_deposits
        )
        if not still_queued:
            break
        assert epochs < 10 * (postponed_count // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 2)
    postponed_left = sum(1 for d in state.pending_deposits if d.pubkey == pubkeys[exited])
    assert postponed_left == postponed_count
    return epochs


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_item_b_postponed_deposits_delay_queue_control(spec, state):
    epochs = _epochs_until_topup_applied(spec, state, 0)
    print("ITEM_B postponed=0 epochs_until_topup=", epochs)
    assert epochs == 1
    yield "post", None


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_item_b_postponed_deposits_delay_queue_160(spec, state):
    epochs = _epochs_until_topup_applied(spec, state, 160)
    print("ITEM_B postponed=160 epochs_until_topup=", epochs)
    assert epochs == 160 // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 1
    yield "post", None


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_item_b_postponed_deposits_delay_queue_480(spec, state):
    epochs = _epochs_until_topup_applied(spec, state, 480)
    print("ITEM_B postponed=480 epochs_until_topup=", epochs)
    assert epochs == 480 // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 1
    yield "post", None
