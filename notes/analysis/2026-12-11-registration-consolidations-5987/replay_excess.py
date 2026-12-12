"""Replay the 52 upward triggers from finalized slot 15851776 in minimal pyspec."""

import csv
import sys
from pathlib import Path

from eth_consensus_specs.heze import minimal as h
from eth_consensus_specs.test.helpers.genesis import create_genesis_state
from eth_consensus_specs.test.helpers.keys import get_vrf_root, xmss_pubkeys

if sys.argv[1:] == ["recommended"]:
    from recommended import minimal as p
else:
    from eth_consensus_specs.pq import minimal as p

G = 10**9
base = 32 * G
with Path(__file__).with_name("upward.csv").open() as f:
    rows = [(int(e), int(b)) for e, b in csv.reader(f)]
assert len(rows) == 52 and all(e == base for e, _ in rows)
# Synthetic boundary controls, excluded from the observed sums.
balances = (
    [b for _, b in rows]
    + [base + G, base + 5 * G // 4, base + 5 * G // 4 + 1]
    + [base] * 9
)
state = create_genesis_state(h, [base] * 64, base, builder_count=0)
address = b"P" * 20
for i, b in enumerate(balances):
    state.validators[i].withdrawal_credentials = b"\x01" + bytes(11) + address
    state.balances[i] = b

queued = state.copy()
for i in range(len(rows)):
    h.switch_to_compounding_validator(queued, i)
assert len(queued.pending_deposits) == len(rows)
assert sum(int(d.amount) for d in queued.pending_deposits) == 375378397079
assert all(queued.balances[i] == base for i in range(len(rows)))
h.process_effective_balance_updates(queued)
assert all(v.effective_balance == base for v in queued.validators)

for cap in (0, 32, 33, 34, 40, 64, 2048, 8192):
    pre = state.copy()
    for i, v in enumerate(pre.validators):
        h.process_validator_pq_registration_request(
            pre,
            h.ValidatorPQRegistrationRequest(
                source_address=address,
                source_pubkey=v.pubkey,
                target_pubkey=v.pubkey,
                pq_data=xmss_pubkeys[i] + get_vrf_root(i),
                sweep_threshold=cap,
            ),
        )
    assert len(pre.validator_pq_registrations) == 64
    h.process_slots(pre, h.SLOTS_PER_EPOCH)
    post = p.upgrade_to_pq(pre)
    assert not post.pending_deposits
    assert all(v.effective_balance == base for v in post.validators)
    assert list(post.balances) == balances
    draft = p.__name__.startswith("eth_consensus_specs.")
    limit = 8192 if draft else cap or 32
    for i, v in enumerate(post.validators):
        maximum = int(p.get_max_effective_balance(v))
        if i < len(rows):
            assert p.is_partially_withdrawable_validator(v, post.balances[i]) == (
                limit == 32
            )
        assert p.has_compounding_withdrawal_credential(v) == (draft or cap > 32)
        if draft and cap in (0, 32) and 52 <= i <= 54:
            assert maximum == [32, 33, 33][i - 52] * G
    # No blocks during F. Check the first PQ epoch transition, before any new attestation rewards.
    p.process_slots(post, 2 * p.SLOTS_PER_EPOCH)
    assert list(post.balances) == balances
    eb = [int(v.effective_balance) // G for v in post.validators]
    assert eb[:52] == [min(limit, b // G) for _, b in rows]
    assert eb[52:55] == [32, 32, min(limit, 33)]
    print(p.__name__, cap, sum(x - 32 for x in eb[:52]), "ETH")
