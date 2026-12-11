"""
Check the harness against full state transitions.

Minimal preset, CORE_SIZE 48, ORBIT_SIZE 8, consolidation churn quotient 64
(so the core takes about one 32-ETH entrant every few epochs). A genesis state
of 96 validators is moved to 0x02 credentials with an 8,192-ETH stored cap;
every few epochs some validators' balances are raised or lowered, so effective
balances move through `process_effective_balance_updates`, and ties at 32 and
33 ETH sit at the cut. The chain runs with `next_epoch` (full `process_epoch`,
empty slots); finality is set one epoch behind before each transition so no
leak freezes the core.

In parallel a copy of the state is advanced only with the harness `step`, fed
each epoch with the effective balances and the mix that the full transition
produced. The script asserts that the attesting set of every target epoch and
`core_entry_balance` are identical, and prints how many core changes it
compared.
"""

import random

from harness import ETH, load_spec, step
from eth_consensus_specs.test.helpers.genesis import create_genesis_state
from eth_consensus_specs.test.helpers.state import next_epoch

spec = load_spec(
    "minimal", CORE_SIZE=48, ORBIT_SIZE=8, CONSOLIDATION_CHURN_LIMIT_QUOTIENT=64
)
N = 96
rng = random.Random(7)

full = create_genesis_state(spec, [32 * ETH] * N, 32 * ETH)
cred = b"\x02" + (8192).to_bytes(2, "little") + b"\x00" * 29
for i in range(N):
    full.validators[i].withdrawal_credentials = cred
    full.balances[i] = (32 + rng.choice([0, 0, 0, 1, 1, 2, 5, 40])) * ETH + ETH // 2

for _ in range(2):
    full.finalized_checkpoint = spec.Checkpoint(epoch=max(0, int(spec.get_current_epoch(full)) - 1))
    next_epoch(spec, full)

# The genesis helper seats every validator; cut the held sets to CORE_SIZE as
# the upgrade does (first CORE_SIZE of `get_core_entrants` with an empty core)
for e in (spec.get_current_epoch(full), spec.get_current_epoch(full) + 1):
    cands = spec.get_attesting_candidates(full, e)
    core = spec.get_core_entrants(full, e, set(), cands)[: spec.config.CORE_SIZE]
    full.attesting_sets[e % spec.ATTESTING_SET_EPOCHS] = spec.compute_attesting_set(
        full, e, sorted(core), cands
    )

# Harness copy: same state, advanced by `step` only
model = full.copy()
# Position both at the last slot of their epoch
spec.process_slots(full, full.slot + spec.SLOTS_PER_EPOCH - 1)
model.slot = full.slot

changes = 0
for k in range(40):
    if k % 3 == 0:
        for i in rng.sample(range(N), 6):
            full.balances[i] = max(
                32 * ETH, full.balances[i] + rng.choice([-2, 1, 1, 2, 3]) * ETH
            )
    full.finalized_checkpoint = spec.Checkpoint(epoch=spec.get_current_epoch(full) - 1)
    e = spec.get_current_epoch(full)
    spec.process_slots(full, full.slot + 1)  # runs process_epoch for epoch e
    target = e + 2
    # Feed the harness the effective balances and the mix the full transition used
    for i in range(N):
        model.validators[i].effective_balance = full.validators[i].effective_balance
    _, info = step(spec, model, full.randao_mixes[e % spec.EPOCHS_PER_HISTORICAL_VECTOR])
    a = spec.get_attesting_set(full, target)
    b = spec.get_attesting_set(model, target)
    assert a == b, (k, target)
    assert full.core_entry_balance == model.core_entry_balance, k
    changes += len(info["entered"])
    # Move the full chain to the last slot of its new epoch
    spec.process_slots(full, full.slot + spec.SLOTS_PER_EPOCH - 1)
    assert model.slot == full.slot

print(f"40 epochs compared: attesting sets and carry identical; {changes} core entries")
