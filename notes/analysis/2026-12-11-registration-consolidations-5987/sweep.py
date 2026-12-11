"""Run with the generated 05eaf56ec pyspec and its test extras. Minimal preset."""

from eth_consensus_specs.heze import minimal as h
from eth_consensus_specs.pq import minimal as pq
from eth_consensus_specs.test.context import (
    get_copy_of_spec,
    spec_with_config_overrides,
)
from eth_consensus_specs.test.helpers.block import build_empty_block
from eth_consensus_specs.test.helpers.execution_payload import (
    commit_bid_to_execution_payload,
    sign_execution_payload_envelope,
)
from eth_consensus_specs.test.helpers.genesis import create_genesis_state
from eth_consensus_specs.test.helpers.keys import get_vrf_root, xmss_pubkeys
from eth_consensus_specs.test.helpers.state import state_transition_and_sign_block
from eth_consensus_specs.utils import xmss

G = 10**9
POOL, OTHER = b"P" * 20, b"S" * 20
F = int(h.SLOTS_PER_EPOCH)


def model(exact, preserve):
    p, _ = spec_with_config_overrides(get_copy_of_spec(pq), {"PQ_FORK_EPOCH": 1})
    draft_cap = p.get_upgrade_max_effective_balance
    draft_merge = p.process_validator_pq_registrations

    def cap(s, r):
        if 32 <= r.sweep_threshold <= 8192:
            return p.Gwei(int(r.sweep_threshold) * G)
        return draft_cap(s, r)

    def merge(s):
        old = [v.withdrawal_credentials for v in s.validators]
        draft_merge(s)
        for i, v in enumerate(s.validators):
            # Only restore canonical credentials when the decoded cap is unchanged.
            default = {1: 32, 2: 2048}.get(old[i][0])
            if (
                default
                and old[i][1:12] == bytes(11)
                and p.get_max_effective_balance(v) == default * G
            ):
                v.withdrawal_credentials = old[i]

    if exact:
        p.get_upgrade_max_effective_balance = cap
    if preserve:
        p.process_validator_pq_registrations = merge
    return p


def fixture(n, threshold, partial, cross, last_payload=False):
    # The first sixteen deposits fit in the Heze epoch. The last two wait for PQ.
    amounts = ([2048, 1945] if n == 2 else [2000] * n) + [32] * (64 - n)
    s = create_genesis_state(h, [b * G for b in amounts], 32 * G, builder_count=0)
    for i, v in enumerate(s.validators):
        address = OTHER if i == 1 and cross else POOL
        v.withdrawal_credentials = bytes([1 if i == 62 else 2]) + bytes(11) + address
        t = 0 if i < n else i
        h.process_validator_pq_registration_request(
            s,
            h.ValidatorPQRegistrationRequest(
                source_address=address,
                source_pubkey=v.pubkey,
                target_pubkey=s.validators[t].pubkey,
                pq_data=xmss_pubkeys[t] + get_vrf_root(t),
                sweep_threshold=threshold if t == 0 else 0,
            ),
        )
    assert len(s.validator_pq_registrations) == 64
    for i, amount in [(1, 7)] + [(63, 1)] * 15 + [(1, 7), (0, 11)]:
        v = s.validators[i]
        s.pending_deposits.append(
            h.PendingDeposit(
                pubkey=v.pubkey,
                amount=amount * G,
                withdrawal_credentials=v.withdrawal_credentials,
                slot=0,
            )
        )
    if partial:
        for i in [1, 0]:
            s.pending_partial_withdrawals.append(
                h.PendingPartialWithdrawal(
                    validator_index=i, amount=10 * G, withdrawable_epoch=1
                )
            )
    if last_payload:
        assert not block(h, s, F - 1, False)
    h.process_slots(s, F)
    assert [int(d.amount) for d in s.pending_deposits] == [7 * G, 11 * G]
    if not last_payload:
        assert s.balances[1] == (amounts[1] + 7) * G
    return s


def block(p, s, slot, full):
    b = build_empty_block(p, s, slot=slot)
    bid = b.body.signed_execution_payload_bid.message
    if full:
        bid.parent_block_hash = s.latest_execution_payload_bid.block_hash
    bid.block_hash = p.Hash32(slot.to_bytes(32, "little"))
    envelope = commit_bid_to_execution_payload(p, s, b)
    signed = state_transition_and_sign_block(p, s.copy(), b)
    p.state_transition(s, signed)
    envelope.beacon_block_root = p.hash_tree_root(signed.message)
    payload = sign_execution_payload_envelope(p, s, signed, envelope)
    p.verify_execution_payload_envelope(s, payload, p.EXECUTION_ENGINE)
    return [
        (int(w.validator_index), int(w.amount), bytes(w.address))
        for w in envelope.payload.withdrawals
    ]


def run(
    n, threshold, exact=False, preserve=False, partial=False, cross=False, delay=False
):
    p = model(exact, preserve)
    pre = fixture(n, threshold, partial, cross)
    total = (4000 if n == 2 else 2000 * n + 7) * G
    original = [v.withdrawal_credentials for v in pre.validators]
    s = p.upgrade_to_pq(pre.copy())
    assert s.balances[0] == total and all(s.balances[i] == 0 for i in range(1, n))
    assert sum(map(int, s.balances)) == sum(map(int, pre.balances))
    requested = threshold if 32 <= threshold <= 8192 else 2048
    limit = requested * G
    if not (exact and requested == threshold) and total - limit > G:
        limit = min(total, 8192 * G)
    assert p.get_max_effective_balance(s.validators[0]) == limit
    assert s.validators[0].effective_balance == min(limit, total)
    assert [
        s.validators[i].withdrawal_credentials == original[i] for i in (62, 63)
    ] == [preserve] * 2
    for i, default in [(62, 32), (63, 2048)]:
        assert p.get_max_effective_balance(s.validators[i]) == default * G
    switch = p.ConsolidationRequest(
        source_address=POOL,
        source_pubkey=p.XMSS_DEPOSIT_PREFIX + s.validators[62].pubkey,
        target_pubkey=p.XMSS_DEPOSIT_PREFIX + s.validators[62].pubkey,
    )
    assert p.is_valid_switch_to_compounding_request(s, switch) == preserve
    changed = s.validators[0].withdrawal_credentials != original[0]
    assert changed == (not preserve or limit != 2048 * G)
    assert not block(p, s, F + 1, False) and s.balances[0] == total
    if delay:
        # Skip the full-parent opportunity until both carried deposits have settled.
        paid = block(p, s, 2 * F, True)
        assert paid == [(0, total + 11 * G - limit, POOL), (1, 7 * G, OTHER)]
        assert not s.pending_deposits and s.balances[0] == limit and s.balances[1] == 0
        print("delayed", limit // G, [a // G for _, a, _ in paid])
        return
    first = block(p, s, F + 2, True)
    amounts = [10 * G] if partial else []
    remaining = total - sum(amounts)
    if remaining > limit:
        amounts.append(remaining - limit)
    assert first == [(0, a, POOL) for a in amounts], first
    assert not s.pending_partial_withdrawals
    after = total - sum(amounts)
    assert s.balances[0] == after and s.balances[1] == 0
    assert s.validators[0].effective_balance == min(limit, total)
    # Three other windows, then the cursor returns to the pool after the epoch.
    for slot in (F + 3, F + 4, F + 5):
        assert not block(p, s, slot, True)
    assert s.next_withdrawal_validator_index == 0
    second = block(p, s, 2 * F, True)
    assert not s.pending_deposits
    excess = max(0, after + 11 * G - limit)
    expected = ([(0, excess, POOL)] if excess else []) + [
        (1, 7 * G, OTHER if cross else POOL)
    ]
    assert second == expected, (second, expected)
    assert s.balances[0] == after + 11 * G - excess and s.balances[1] == 0
    assert int(s.balances[0]) + sum(a for _, a, _ in first + second) == total + 18 * G
    print(
        n,
        threshold,
        exact,
        preserve,
        partial,
        cross,
        "cap",
        limit // G,
        "first",
        [a // G for _, a, _ in first],
        "second",
        [a // G for _, a, _ in second],
        "retained",
        int(s.balances[0]) // G,
        "changed",
        changed,
        flush=True,
    )


def hysteresis(extra):
    p = model(False, False)
    pre = fixture(2, 4001, False, False)
    pre.pending_deposits[1].amount = 5 * G // 4 + extra
    s = p.upgrade_to_pq(pre)
    assert not block(p, s, F + 1, False)
    paid = block(p, s, 2 * F, True)
    assert s.validators[0].effective_balance == (4001 if extra else 4000) * G
    assert s.balances[0] == 4001 * G + (0 if extra else G // 4)
    assert paid == ([(0, G // 4 + extra, POOL)] if extra else []) + [(1, 7 * G, POOL)]
    print("hysteresis", extra, [a for _, a, _ in paid])


def full_parent(exact):
    p = model(exact, exact)
    pre = fixture(2, 2048, False, True, last_payload=True)
    # Include the last sync committee penalties before measuring the transfer.
    amount = int(pre.balances[0]) + int(pre.balances[1])
    s = p.upgrade_to_pq(pre)
    assert s.balances[0] == amount and not s.balances[1]
    cap = 2048 * G if exact else amount // G * G
    paid = block(p, s, F + 1, True)
    assert paid == ([(0, amount - cap, POOL)] if amount > cap else [])
    assert s.balances[0] == cap
    print("full Heze parent, Gwei", exact, amount, cap, amount - cap)


if __name__ == "__main__":
    assert xmss.xmss_active
    full_parent(False)
    full_parent(True)
    hysteresis(0)
    hysteresis(1)
    run(2, 2048)
    run(2, 2048, True)
    run(2, 2048, False, True)
    run(2, 2048, True, True)
    run(2, 2048, False, False, True, True)
    run(2, 2048, True, True, True, True)
    run(2, 0, True, True)
    run(2, 65535, True, True)
    run(2, 3999)
    run(2, 3998)
    run(2, 4001)
    run(2, 2048, cross=True, delay=True)
    run(2, 2048, exact=True, preserve=True, cross=True, delay=True)
    run(2, 32, True, True)
    run(2, 8192, True, True)
    run(50, 2048)
    run(50, 2048, True, True)
