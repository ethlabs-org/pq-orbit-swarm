"""The proposer's side, with the spec's own functions.

1. Inclusion reward: on the constructed Hegota-size state (state_builder.py), the spec's
   process_attestation includes every committee of one slot. It checks that the proposer earns
   8/56 of the flag rewards of the votes it includes, with an orbit vote counted at C/K times its
   base reward, and reports the reward per included vote by class.
2. Proposer draw: get_beacon_proposer_indices over 800 epochs (25,600 slots) on a registry of
   40 candidates in four balance classes, against selection in proportion to effective balance.
Writes proposer_reward.csv.
"""
import csv
import hashlib
import math

from eth_consensus_specs.pq import mainnet as spec
from eth_consensus_specs.test.helpers.attestations import build_attestation_data
from eth_consensus_specs.utils import xmss
from state_builder import TOKEN, ETH, build_state, make_validator, use_token_cache_keys

use_token_cache_keys(spec)


def inclusion():
    state, core, orbit, _ = build_state(spec, "hegota")
    epoch = spec.get_current_epoch(state)
    att_set = spec.get_attesting_set(state, epoch)
    C, K = int(att_set.orbit_candidate_count), len(att_set.orbit)
    orbit_set = set(orbit)
    slot = state.slot  # first slot of the epoch
    spec.process_slots(state, slot + 1)
    data = build_attestation_data(spec, state, slot, 0)
    committees = [
        spec.get_beacon_committee(state, slot, spec.CommitteeIndex(i))
        for i in range(spec.get_committee_count_per_slot(state, epoch))
    ]
    members = [index for committee in committees for index in committee]
    bits = spec.AggregationBits(data=[True] * len(members))
    committee_bits = spec.CommitteeBits(data=[i < len(committees) for i in range(spec.MAX_COMMITTEES_PER_SLOT)])
    attestation = spec.Attestation(
        aggregation_bits=bits,
        data=data,
        signature=spec.XMSSSignatures(data=xmss.STUB_SIGNATURE * len(members)),
        committee_bits=committee_bits,
    )
    proposer = spec.get_beacon_proposer_index(state)
    before = int(state.balances[proposer])
    base_sum = {"core": 0, "orbit": 0}
    attester_base_sum = {"core": 0, "orbit": 0}
    counts = {"core": 0, "orbit": 0}
    for index in members:
        kind = "orbit" if index in orbit_set else "core"
        counts[kind] += 1
        base_sum[kind] += int(spec.get_base_reward(state, index))
        attester_base_sum[kind] += int(spec.get_attester_base_reward(state, index, epoch))
    spec.process_attestation(state, attestation, spec.Slot(slot))
    reward = int(state.balances[proposer]) - before
    flags = [spec.has_flag(state.current_epoch_participation[members[0]], f) for f in range(3)]
    numerator = sum(attester_base_sum.values()) * 56
    expected = numerator // (56 * 64 // 8)
    rows = [{
        "part": "inclusion",
        "C_over_K": f"{C / K:.2f}",
        "core_votes": counts["core"],
        "orbit_votes": counts["orbit"],
        "flags_set": flags,
        "proposer_reward_gwei": reward,
        "expected_8_of_64_of_attester_base_gwei": expected,
        "core_base_sum_gwei": base_sum["core"],
        "orbit_base_sum_gwei": base_sum["orbit"],
        "orbit_attester_base_sum_gwei": attester_base_sum["orbit"],
        "orbit_scale_measured": f"{attester_base_sum['orbit'] / base_sum['orbit']:.4f}",
    }]
    return rows


def proposer_draw(epochs=800):
    xmss.xmss_active = False
    classes = [(32, 20), (256, 12), (2048, 6), (8192, 2)]
    state, _, _, _ = build_state(spec, "hegota")  # reuse its header and checkpoints
    balances = [eth for eth, n in classes for _ in range(n)]
    state.validators = spec.Validators(data=[make_validator(spec, i, eth) for i, eth in enumerate(balances)])
    state.balances = spec.Balances(data=[eth * ETH for eth in balances])
    TOKEN[0] += 1
    hits = [0] * len(balances)
    for e in range(epochs):
        state.randao_mixes[e % spec.EPOCHS_PER_HISTORICAL_VECTOR] = spec.Bytes32(hashlib.sha256(e.to_bytes(8, "little")).digest())
        for index in spec.get_beacon_proposer_indices(state, spec.Epoch(e + spec.MIN_SEED_LOOKAHEAD + 1)):
            hits[index] += 1
    total_slots = epochs * int(spec.SLOTS_PER_EPOCH)
    stake = sum(balances)
    rows, start = [], 0
    for eth, n in classes:
        got = sum(hits[start:start + n])
        p = eth * n / stake
        exp = total_slots * p
        sd = math.sqrt(total_slots * p * (1 - p))
        rows.append({
            "part": "proposer_draw",
            "class_eth": eth,
            "validators": n,
            "slots": total_slots,
            "proposals": got,
            "expected_by_stake": f"{exp:.1f}",
            "z": f"{(got - exp) / sd:.2f}",
            "per_eth_ratio": f"{got / exp:.4f}",
        })
        start += n
    return rows


def main():
    rows = inclusion()
    print(rows, flush=True)
    rows += proposer_draw()
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open("proposer_reward.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
