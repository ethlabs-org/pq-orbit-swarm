"""
Cross-family review evidence for pq-orbit-swarm task #65, against
ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e (branch pq-orbit).

Copy into tests/core/pyspec/eth_consensus_specs/test/pq/unittests/ and run
`make test fork=pq k=test_review_65_` (minimal preset). Evidence for the review
record only, not for merging into consensus-specs.
"""

from contextlib import contextmanager

from eth_consensus_specs.test.context import (
    spec_state_test,
    with_phases,
    with_presets,
)
from eth_consensus_specs.test.helpers.constants import MINIMAL, PQ
from eth_consensus_specs.test.helpers.keys import pubkeys
from eth_consensus_specs.test.helpers.state import next_epoch

ONE_ETH = 10**9


def _pending_deposit(spec, name_pubkey, withdrawal_credentials, amount):
    """
    A pending deposit naming ``name_pubkey`` (a BLS key or an XMSS key), from a
    finalized slot.
    """
    return spec.PendingDeposit(
        pubkey=spec.Bytes48(name_pubkey),
        withdrawal_credentials=withdrawal_credentials,
        amount=spec.Gwei(amount),
        signature=spec.Bytes96(),
        slot=spec.GENESIS_SLOT,
    )


def _exit_like_the_fork_leaves_it(spec, state, index):
    """
    Make validator ``index`` look like one the upgrade exited without a
    registration: legacy key, exited now, withdrawable 2**14 epochs later.
    """
    validator = state.validators[index]
    validator.pubkey = spec.compute_legacy_xmss_pubkey(pubkeys[index])
    epoch = spec.get_current_epoch(state)
    validator.exit_epoch = epoch
    validator.withdrawable_epoch = (
        epoch + spec.config.UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY
    )
    return validator


def _epochs_until_topup_applied(spec, state, postponed_count):
    """
    Fill the deposit queue with ``postponed_count`` one-ETH deposits that name an
    exited, not yet withdrawable validator by its BLS public key, then one
    one-ETH top-up for an active validator. Return how many epoch transitions
    run until the top-up leaves the queue.
    """
    exited = len(state.validators) - 1
    validator = _exit_like_the_fork_leaves_it(spec, state, exited)
    for _ in range(postponed_count):
        state.pending_deposits.append(
            _pending_deposit(spec, pubkeys[exited], validator.withdrawal_credentials, ONE_ETH)
        )
    honest = 0
    topup = _pending_deposit(
        spec,
        spec.XMSS_DEPOSIT_PREFIX + state.validators[honest].pubkey,
        state.validators[honest].withdrawal_credentials,
        ONE_ETH,
    )
    state.pending_deposits.append(topup)

    def topup_still_queued(state):
        return any(
            d.pubkey == topup.pubkey and d.amount == topup.amount for d in state.pending_deposits
        )

    epochs = 0
    while topup_still_queued(state):
        assert epochs < 4 * (postponed_count // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 4)
        next_epoch(spec, state)
        epochs += 1
    return epochs, exited, honest


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_review_65_stall_formula(spec, state):
    """
    On the unmodified spec, a top-up behind K one-ETH deposits for a validator
    the upgrade exited is applied after floor(K/16) + 1 epoch transitions, and
    all K deposits are still queued afterwards.
    """
    base = state.copy()
    results = {}
    for postponed_count in (0, 16, 160, 480):
        st = base.copy()
        epochs, exited, _honest = _epochs_until_topup_applied(spec, st, postponed_count)
        expected = postponed_count // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 1
        results[postponed_count] = epochs
        assert epochs == expected, (postponed_count, epochs, expected)
        if postponed_count > 0:
            # The clog never leaves: every one-ETH deposit for the exited
            # validator is still queued after the top-up was applied.
            still_queued = sum(1 for d in st.pending_deposits if d.pubkey == pubkeys[exited])
            assert still_queued == postponed_count, (postponed_count, still_queued)
    print("REVIEW_65 stall, K -> epochs until a later top-up is applied:", results)
    yield "post", None


@contextmanager
def _pending_deposits_fix(spec, narrow=False):
    """
    The finding's proposed fix, as a patch of ``process_pending_deposits``:
    apply a deposit at once, without churn, when its validator is unslashed,
    no longer active and not the source of a pending consolidation. With
    ``narrow`` the consolidation-source condition is dropped, which is the
    first form the refutation pass broke.
    """
    original = spec.process_pending_deposits

    def process_pending_deposits(state):
        current_epoch = spec.get_current_epoch(state)
        next_epoch = current_epoch + 1
        available_for_processing = (
            state.deposit_balance_to_consume + spec.get_activation_churn_limit(state)
        )
        processed_amount = spec.Gwei(0)
        next_deposit_index = 0
        deposits_to_postpone = []
        is_churn_limit_reached = False
        finalized_slot = spec.compute_start_slot_at_epoch(state.finalized_checkpoint.epoch)
        consolidation_sources = {
            consolidation.source_index for consolidation in state.pending_consolidations
        }

        for deposit in state.pending_deposits:
            if deposit.slot > finalized_slot:
                break
            if next_deposit_index >= spec.MAX_PENDING_DEPOSITS_PER_EPOCH:
                break

            pubkey = spec.compute_deposit_pubkey(deposit.pubkey)
            validator_pubkeys = [validator.pubkey for validator in state.validators]
            is_validator_exited = False
            is_validator_withdrawn = False
            validator_index = None
            if pubkey in validator_pubkeys:
                validator_index = spec.ValidatorIndex(validator_pubkeys.index(pubkey))
                validator = state.validators[validator_index]
                is_validator_exited = validator.exit_epoch < spec.FAR_FUTURE_EPOCH
                is_validator_withdrawn = validator.withdrawable_epoch < next_epoch

            if is_validator_withdrawn:
                spec.apply_pending_deposit(state, deposit)
            elif is_validator_exited:
                validator = state.validators[validator_index]
                if (
                    not validator.slashed
                    and validator.exit_epoch <= current_epoch
                    # The narrow fix drops the consolidation-source condition.
                    and (narrow or validator_index not in consolidation_sources)
                ):
                    # The proposed fix: credit at once, without churn.
                    spec.apply_pending_deposit(state, deposit)
                    next_deposit_index += 1
                    continue
                deposits_to_postpone.append(deposit)
            else:
                is_churn_limit_reached = (
                    processed_amount + deposit.amount > available_for_processing
                )
                if is_churn_limit_reached:
                    break
                processed_amount += deposit.amount
                spec.apply_pending_deposit(state, deposit)

            next_deposit_index += 1

        state.pending_deposits = state.pending_deposits[next_deposit_index:] + deposits_to_postpone
        if is_churn_limit_reached:
            state.deposit_balance_to_consume = available_for_processing - processed_amount
        else:
            state.deposit_balance_to_consume = spec.Gwei(0)

    spec.process_pending_deposits = process_pending_deposits
    try:
        yield
    finally:
        spec.process_pending_deposits = original


def _bypass_setup(spec, base):
    st = base.copy()
    source, target = 0, 1
    source_validator = st.validators[source]
    source_validator.withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x05" * 20
    )
    source_validator.effective_balance = 32 * ONE_ETH
    st.balances[source] = 32 * ONE_ETH
    epoch = spec.get_current_epoch(st)
    source_validator.exit_epoch = epoch
    source_validator.withdrawable_epoch = epoch + 2
    target_validator = st.validators[target]
    target_validator.withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x06" * 20
    )
    st.pending_consolidations.append(
        spec.PendingConsolidation(
            source_index=spec.ValidatorIndex(source), target_index=spec.ValidatorIndex(target)
        )
    )
    st.pending_deposits.append(
        _pending_deposit(
            spec,
            spec.XMSS_DEPOSIT_PREFIX + source_validator.pubkey,
            source_validator.withdrawal_credentials,
            2015 * ONE_ETH,
        )
    )
    return st, source, target


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_review_65_narrow_fix_bypass(spec, state):
    """
    The narrow fix (credit at once whenever the validator is unslashed and no
    longer active) lets a top-up ride a pending consolidation into the active
    target: 2,047 ETH reach the target in one move where the unpatched spec
    moves the source's original effective balance and leaves the top-up on the
    exited source. No churn was consumed for either deposit.
    """
    def setup(base):
        return _bypass_setup(spec, base)

    churn = spec.get_activation_churn_limit(state)
    print("REVIEW_65 activation churn limit per epoch (minimal, default state):", churn // ONE_ETH, "ETH")

    # The unpatched spec: the top-up waits until the source is withdrawable, is
    # applied there, and stays on the source because the consolidation moved
    # min(balance, effective_balance) with the effective balance it had.
    spec_st, source, target = setup(state)
    for _ in range(4):
        next_epoch(spec, spec_st)
    spec_target_gain = int(spec_st.balances[target]) - int(state.balances[target])
    spec_source_left = int(spec_st.balances[source])
    # The state sits in an inactivity leak (no attestations, no blocks), so
    # active validators drift by up to about 1 ETH over four epochs here.
    assert abs(spec_target_gain - 32 * ONE_ETH) < 2 * ONE_ETH, spec_target_gain
    assert abs(spec_source_left - 2015 * ONE_ETH) < 2 * ONE_ETH, spec_source_left

    # The narrow fix: the top-up is credited at once, the effective balance
    # catches up, and the consolidation moves everything into the target.
    fix_st, source, target = setup(state)
    with _pending_deposits_fix(spec, narrow=True):
        for _ in range(4):
            next_epoch(spec, fix_st)
    fix_target_gain = int(fix_st.balances[target]) - int(state.balances[target])
    assert abs(fix_target_gain - (32 + 2015) * ONE_ETH) < 2 * ONE_ETH, fix_target_gain
    assert int(fix_st.balances[source]) < ONE_ETH // 10, fix_st.balances[source]
    assert fix_target_gain > churn
    print(
        "REVIEW_65 narrow fix: target gains",
        fix_target_gain // ONE_ETH,
        "ETH without churn; unpatched spec moves",
        spec_target_gain // ONE_ETH,
        "ETH and leaves",
        spec_source_left // ONE_ETH,
        "ETH on the exited source",
    )
    yield "post", None


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_review_65_fix_closes_stall(spec, state):
    """
    Under the proposed fix the same backlog is applied, not cycled: the queue
    drains (16 deposits a epoch), and a top-up that arrives after the drain is
    applied in one epoch. On the unmodified spec the backlog is still queued
    after the same number of epochs and keeps delaying every later deposit.
    """
    base = state.copy()
    K = 160
    epochs_fix, _exited = _run_backlog_scenario(spec, base, K, under_fix=True)
    # The top-up waited the same floor(K/16)+1 while the backlog drained.
    assert epochs_fix == K // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 1
    # A fresh top-up after the drain is immediate.
    fresh_epochs, _honest = _fresh_topup_after_drain(spec, base, K)
    assert fresh_epochs == 1
    print("REVIEW_65 fix: backlog drained in", epochs_fix, "epochs, fresh top-up applied in", fresh_epochs)

    # Unpatched control: after the same epochs, the backlog is still queued.
    control = base.copy()
    backlog_epochs, exited, honest = _epochs_until_topup_applied(spec, control, K)
    assert backlog_epochs == K // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 1
    still_there = sum(1 for d in control.pending_deposits if d.pubkey == pubkeys[exited])
    assert still_there == K
    # And a fresh top-up appended now waits behind the whole backlog again.
    fresh = _pending_deposit(
        spec,
        spec.XMSS_DEPOSIT_PREFIX + control.validators[honest].pubkey,
        control.validators[honest].withdrawal_credentials,
        ONE_ETH,
    )
    control.pending_deposits.append(fresh)
    next_epoch(spec, control)
    assert any(
        d.pubkey == fresh.pubkey and d.amount == ONE_ETH for d in control.pending_deposits
    )
    print("REVIEW_65 unpatched: backlog of", K, "still queued and a fresh top-up still waits")
    yield "post", None


def _run_backlog_scenario(spec, base, K, under_fix):
    """
    K one-ETH deposits for a validator the upgrade exited, then a one-ETH top-up
    for an active validator, run under the fix if ``under_fix``. Returns the
    epochs until the top-up is applied and the epoch it took.
    """
    st = base.copy()
    exited = len(st.validators) - 1
    validator = _exit_like_the_fork_leaves_it(spec, st, exited)
    pre_exited_balance = st.balances[exited]
    for _ in range(K):
        st.pending_deposits.append(
            _pending_deposit(spec, pubkeys[exited], validator.withdrawal_credentials, ONE_ETH)
        )
    honest = 0
    topup = _pending_deposit(
        spec,
        spec.XMSS_DEPOSIT_PREFIX + st.validators[honest].pubkey,
        st.validators[honest].withdrawal_credentials,
        ONE_ETH,
    )
    st.pending_deposits.append(topup)

    def topup_still_queued(st):
        return any(d.pubkey == topup.pubkey for d in st.pending_deposits)

    epochs = 0
    patch = _pending_deposits_fix(spec) if under_fix else _noop_patch(spec)
    with patch:
        while topup_still_queued(st):
            assert epochs < 4 * (K // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 4)
            next_epoch(spec, st)
            epochs += 1
    # The credited deposits are all applied; small reward-and-penalty drift is
    # fine over a dozen epochs.
    assert st.balances[exited] >= pre_exited_balance + K * ONE_ETH - ONE_ETH // 10
    assert len(st.pending_deposits) == 0
    return epochs, exited


def _fresh_topup_after_drain(spec, base, K):
    """
    After the backlog of K deposits has drained under the fix, one more top-up
    for an active validator.
    """
    st = base.copy()
    exited = len(st.validators) - 1
    validator = _exit_like_the_fork_leaves_it(spec, st, exited)
    for _ in range(K):
        st.pending_deposits.append(
            _pending_deposit(spec, pubkeys[exited], validator.withdrawal_credentials, ONE_ETH)
        )
    honest = 0
    with _pending_deposits_fix(spec):
        for _ in range(K // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 1):
            next_epoch(spec, st)
        assert len(st.pending_deposits) == 0
        fresh = _pending_deposit(
            spec,
            spec.XMSS_DEPOSIT_PREFIX + st.validators[honest].pubkey,
            st.validators[honest].withdrawal_credentials,
            ONE_ETH,
        )
        st.pending_deposits.append(fresh)
        epochs = 0
        while any(d.pubkey == fresh.pubkey for d in st.pending_deposits):
            assert epochs < 4
            next_epoch(spec, st)
            epochs += 1
    return epochs, honest


@contextmanager
def _noop_patch(spec):
    yield


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_review_65_fix_fresh_bls_key(spec, state):
    """
    The shorter form: a deposit naming a fresh BLS key creates a validator that
    is exited at once. Under the proposed fix, a second deposit naming the same
    key in the same epoch is credited at once; on the unmodified spec it is
    postponed for the 256 epochs to withdrawability.
    """
    index = len(state.validators)
    credentials = spec.ETH1_ADDRESS_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x07" * 20
    first = _pending_deposit(spec, pubkeys[index], credentials, ONE_ETH)
    second = _pending_deposit(spec, pubkeys[index], credentials, ONE_ETH)

    # Unpatched: the second deposit is postponed.
    st = state.copy()
    st.pending_deposits.append(first)
    st.pending_deposits.append(second)
    next_epoch(spec, st)
    assert len(st.validators) == index + 1
    assert st.balances[index] == ONE_ETH
    assert len(st.pending_deposits) == 1
    assert st.pending_deposits[0].pubkey == spec.Bytes48(pubkeys[index])

    # Fixed: both applied in the same epoch.
    st = state.copy()
    st.pending_deposits.append(first)
    st.pending_deposits.append(second)
    with _pending_deposits_fix(spec):
        next_epoch(spec, st)
    assert len(st.validators) == index + 1
    assert st.balances[index] == 2 * ONE_ETH
    assert len(st.pending_deposits) == 0
    print("REVIEW_65 fix: second deposit to a fresh BLS key applied the same epoch")
    yield "post", None


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_review_65_fix_consolidation_source_postponed(spec, state):
    """
    The full fix keeps Electra's behaviour when the exited validator is the
    source of a pending consolidation: the deposit is postponed, as today.
    """
    st = state.copy()
    source, target = 0, 1
    st.validators[source].effective_balance = 32 * ONE_ETH
    st.balances[source] = 32 * ONE_ETH
    epoch = spec.get_current_epoch(st)
    st.validators[source].exit_epoch = epoch
    st.validators[source].withdrawable_epoch = epoch + 2
    st.validators[target].withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x06" * 20
    )
    st.pending_consolidations.append(
        spec.PendingConsolidation(
            source_index=spec.ValidatorIndex(source), target_index=spec.ValidatorIndex(target)
        )
    )
    deposit = _pending_deposit(
        spec,
        spec.XMSS_DEPOSIT_PREFIX + st.validators[source].pubkey,
        st.validators[source].withdrawal_credentials,
        ONE_ETH,
    )
    st.pending_deposits.append(deposit)
    pre_target = st.balances[target]
    with _pending_deposits_fix(spec):
        next_epoch(spec, st)
    assert st.balances[source] == 32 * ONE_ETH
    assert st.balances[target] == pre_target
    assert any(d.pubkey == deposit.pubkey for d in st.pending_deposits)
    print("REVIEW_65 fix: deposit for a pending consolidation source is postponed, as today")
    yield "post", None


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_review_65_fix_slashed_postponed(spec, state):
    """
    The full fix keeps Electra's behaviour for a slashed validator: the deposit
    is postponed until withdrawability, as today.
    """
    st = state.copy()
    index = 0
    validator = st.validators[index]
    epoch = spec.get_current_epoch(st)
    validator.slashed = True
    validator.exit_epoch = epoch
    validator.withdrawable_epoch = epoch + 8192
    deposit = _pending_deposit(
        spec,
        spec.XMSS_DEPOSIT_PREFIX + validator.pubkey,
        validator.withdrawal_credentials,
        ONE_ETH,
    )
    st.pending_deposits.append(deposit)
    pre_balance = st.balances[index]
    with _pending_deposits_fix(spec):
        next_epoch(spec, st)
    assert st.balances[index] == pre_balance
    assert any(d.pubkey == deposit.pubkey for d in st.pending_deposits)
    print("REVIEW_65 fix: deposit for a slashed validator is postponed, as today")
    yield "post", None


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_review_65_exited_validator_cannot_become_consolidation_source(spec, state):
    """
    A consolidation request naming a validator that is no longer active, or
    whose exit has been initiated, is ignored. A validator that the fix credited
    a deposit to can therefore never become a consolidation source later. The
    same request from an unexited, active source is accepted (control), so the
    refusals above are about the exit, not the request's shape.
    """
    from eth_consensus_specs.test.helpers.pq.attesting_set import (
        advance_past_shard_committee_period,
    )

    # An already exited source is ignored.
    st = state.copy()
    advance_past_shard_committee_period(spec, st)
    exited = len(st.validators) - 1
    validator = _exit_like_the_fork_leaves_it(spec, st, exited)
    active = 0
    st.validators[active].withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x06" * 20
    )
    pre_count = len(st.pending_consolidations)
    spec.process_consolidation_request(
        st,
        spec.ConsolidationRequest(
            source_pubkey=spec.Bytes48(spec.XMSS_DEPOSIT_PREFIX + validator.pubkey),
            source_address=validator.withdrawal_credentials[12:],
            target_pubkey=spec.Bytes48(spec.XMSS_DEPOSIT_PREFIX + st.validators[active].pubkey),
        ),
    )
    assert len(st.pending_consolidations) == pre_count

    # A source whose exit is initiated but not yet effective is ignored too.
    st2 = state.copy()
    advance_past_shard_committee_period(spec, st2)
    st2.validators[0].withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x06" * 20
    )
    st2.validators[0].exit_epoch = spec.get_current_epoch(st2) + 5
    spec.process_consolidation_request(
        st2,
        spec.ConsolidationRequest(
            source_pubkey=spec.Bytes48(spec.XMSS_DEPOSIT_PREFIX + st2.validators[0].pubkey),
            source_address=st2.validators[0].withdrawal_credentials[12:],
            target_pubkey=spec.Bytes48(spec.XMSS_DEPOSIT_PREFIX + st2.validators[1].pubkey),
        ),
    )
    assert len(st2.pending_consolidations) == 0

    # Control: the same request from an unexited, active source is accepted.
    st3 = state.copy()
    advance_past_shard_committee_period(spec, st3)
    st3.validators[0].withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x06" * 20
    )
    st3.validators[1].withdrawal_credentials = (
        spec.COMPOUNDING_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x07" * 20
    )
    spec.process_consolidation_request(
        st3,
        spec.ConsolidationRequest(
            source_pubkey=spec.Bytes48(spec.XMSS_DEPOSIT_PREFIX + st3.validators[0].pubkey),
            source_address=st3.validators[0].withdrawal_credentials[12:],
            target_pubkey=spec.Bytes48(spec.XMSS_DEPOSIT_PREFIX + st3.validators[1].pubkey),
        ),
    )
    assert len(st3.pending_consolidations) == 1
    print("REVIEW_65: consolidation requests ignore exited sources (control accepts)")
    yield "post", None


@with_phases([PQ])
@with_presets([MINIMAL])
@spec_state_test
def test_review_65_sweep_picks_up_credited_balance(spec, state):
    """
    Where the credited balance goes: an exited validator with execution
    credentials is partially withdrawable as soon as its balance exceeds its
    effective-balance cap, and fully withdrawable at its withdrawable epoch, so
    the credited deposits reach the withdrawal address through the sweep.
    """
    st = state.copy()
    exited = len(st.validators) - 1
    validator = _exit_like_the_fork_leaves_it(spec, st, exited)
    # 0x01 credentials: cap MIN_ACTIVATION_BALANCE (32 ETH on minimal).
    validator.withdrawal_credentials = spec.ETH1_ADDRESS_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x07" * 20
    for _ in range(160):
        st.pending_deposits.append(
            _pending_deposit(spec, pubkeys[exited], validator.withdrawal_credentials, ONE_ETH)
        )
    with _pending_deposits_fix(spec):
        # 16 credited per epoch, so 160 deposits take 10 plus one to clear.
        for _ in range(160 // spec.MAX_PENDING_DEPOSITS_PER_EPOCH + 1):
            next_epoch(spec, st)
    assert len(st.pending_deposits) == 0
    # All 160 deposits are credited (minus small penalty drift over 11 epochs).
    assert st.balances[exited] >= 32 * ONE_ETH + 160 * ONE_ETH - ONE_ETH // 10
    assert spec.is_partially_withdrawable_validator(validator, st.balances[exited])
    withdrawable_epoch = validator.withdrawable_epoch
    assert spec.is_fully_withdrawable_validator(
        validator, st.balances[exited], withdrawable_epoch
    )
    assert not spec.is_fully_withdrawable_validator(
        validator, st.balances[exited], spec.get_current_epoch(st)
    )
    print("REVIEW_65: credited balance is swept to the withdrawal address (partial now, full at withdrawable)")
    yield "post", None
