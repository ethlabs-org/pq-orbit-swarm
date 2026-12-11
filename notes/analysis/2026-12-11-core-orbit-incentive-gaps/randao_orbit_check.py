"""The last proposer of an epoch chooses between two orbits: a spec run.

Minimal preset, CORE_SIZE = 16, ORBIT_SIZE = 32, 2,048 candidates outside the core (C/K = 64). At
the end of each of 300 epochs, the spec's process_attesting_set_update fixes the attesting set of
the epoch after next twice: once with the epoch's RANDAO mix as it stands without the last block,
once with a mix differing by a random 32-byte value, standing in for the last block's reveal (PQ's
process_randao hashes the reveal into the mix; only the mix's unpredictability matters here). An entity owns 512 of the candidates outside the core. The script counts the
entity's orbit seats under each mix and compares the spread of the difference with the model in
yield_model.py: two independent draws, so variance 2 N (K/C)(1 - K/C)(C - N)/(C - 1).
Writes randao_orbit_check.csv.
"""
import csv
import hashlib
import math
import statistics

from eth_consensus_specs.pq import minimal as base_spec
from eth_consensus_specs.test.context import get_copy_of_spec, spec_with_config_overrides
from eth_consensus_specs.test.helpers.genesis import create_genesis_state
from eth_consensus_specs.utils import xmss
from state_builder import ETH, compounding_credentials

CORE, ORBIT, OUTSIDE, ENTITY, PAIRS = 16, 32, 2048, 512, 300
spec, _ = spec_with_config_overrides(get_copy_of_spec(base_spec), {"CORE_SIZE": CORE, "ORBIT_SIZE": ORBIT})


def main():
    xmss.xmss_active = False
    balances = [8192] * CORE + [32] * OUTSIDE
    state = create_genesis_state(spec, [eth * ETH for eth in balances[:64]], spec.MIN_ACTIVATION_BALANCE)
    validators = []
    for i, eth in enumerate(balances):
        creds = compounding_credentials(spec, 8192) if eth > 32 else (
            spec.ETH1_ADDRESS_WITHDRAWAL_PREFIX + b"\x00" * 11 + b"\x22" * 20)
        validators.append(spec.Validator(
            pubkey=spec.XMSSPubkey(i.to_bytes(8, "little") + b"\x00" * 28), withdrawal_credentials=creds,
            activation_eligibility_epoch=0, activation_epoch=0, exit_epoch=spec.FAR_FUTURE_EPOCH,
            withdrawable_epoch=spec.FAR_FUTURE_EPOCH, effective_balance=eth * ETH))
    state.validators = spec.Validators(data=validators)
    state.balances = spec.Balances(data=[eth * ETH for eth in balances])
    n = len(balances)
    state.previous_epoch_participation = [spec.ParticipationFlags(0)] * n
    state.current_epoch_participation = [spec.ParticipationFlags(0)] * n
    state.inactivity_scores = [spec.Uint64(0)] * n
    core = list(range(CORE))
    candidates = spec.get_attesting_candidates(state, 0)
    for e in (0, 1):
        state.attesting_sets[e % spec.ATTESTING_SET_EPOCHS] = spec.compute_attesting_set(state, spec.Epoch(e), core, candidates)
    entity = set(range(CORE, CORE + ENTITY))
    epoch = spec.get_current_epoch(state)
    diffs, seats = [], []
    for k in range(PAIRS):
        mix = spec.Bytes32(hashlib.sha256(b"mix" + k.to_bytes(8, "little")).digest())
        reveal = hashlib.sha256(b"reveal" + k.to_bytes(8, "little")).digest()
        counts = []
        for m in (mix, spec.Bytes32(bytes(a ^ b for a, b in zip(mix, reveal)))):
            state.randao_mixes[epoch % spec.EPOCHS_PER_HISTORICAL_VECTOR] = m
            spec.process_attesting_set_update(state)
            att = spec.get_attesting_set(state, spec.Epoch(epoch + spec.MIN_SEED_LOOKAHEAD + 1))
            assert list(att.core) == core and int(att.orbit_candidate_count) == OUTSIDE
            counts.append(sum(1 for i in att.orbit if i in entity))
        seats += counts
        diffs.append(counts[1] - counts[0])
    p = ORBIT / OUTSIDE
    model_sd = math.sqrt(2 * ENTITY * p * (1 - p) * (OUTSIDE - ENTITY) / (OUTSIDE - 1))
    row = {
        "pairs": PAIRS, "C": OUTSIDE, "K": ORBIT, "entity_validators": ENTITY,
        "mean_seats": f"{statistics.fmean(seats):.3f}", "expected_seats": f"{ENTITY * p:.3f}",
        "sd_of_difference": f"{statistics.pstdev(diffs):.3f}", "model_sd_of_difference": f"{model_sd:.3f}",
        "share_of_pairs_differing": f"{sum(d != 0 for d in diffs) / PAIRS:.3f}",
        "mean_best_of_two_minus_one": f"{statistics.fmean(abs(d) / 2 for d in diffs):.3f}",
        "model_best_of_two_minus_one": f"{model_sd / math.sqrt(2 * math.pi):.3f}",
    }
    print(row)
    with open("randao_orbit_check.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        w.writeheader()
        w.writerow(row)


if __name__ == "__main__":
    main()
