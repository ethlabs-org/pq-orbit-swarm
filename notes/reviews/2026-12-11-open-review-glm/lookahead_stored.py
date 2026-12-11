"""The proposer schedule of epoch e+2 is derived from the mix of epoch e.

At the end of epoch e (state.slot still in e, where process_epoch runs),
process_proposer_lookahead fills the last window slot with
get_beacon_proposer_indices(state, e + MIN_SEED_LOOKAHEAD + 1), whose seed
get_seed reads randao_mixes[e]. Perturbing only that mix changes the freshly
computed schedule; perturbing neighbouring mixes does not. The last block of
epoch e carries a randao reveal that is XORed into that mix before the
boundary computation, so its proposer chooses between two schedules.
"""
import sys
sys.path.insert(0, '.')
from tests.core.pyspec.eth_consensus_specs.pq import minimal as spec

state = spec.BeaconState()
state.fork = spec.Fork(previous_version=spec.config.PQ_FORK_VERSION,
                       current_version=spec.config.PQ_FORK_VERSION, epoch=spec.Epoch(0))
state.genesis_validators_root = spec.Root(b'\x11'*32)
N = 128
balances = [spec.MAX_EFFECTIVE_BALANCE_PQ]*N
state.validators = spec.Validators(data=[spec.Validator(
    pubkey=spec.XMSSPubkey(bytes([i % 251])*36), vrf_root=spec.VRFRoot(b'\x00'*36),
    withdrawal_credentials=spec.COMPOUNDING_WITHDRAWAL_PREFIX+b'\x00'*31,
    effective_balance=spec.Gwei(balances[i]), slashed=False,
    activation_eligibility_epoch=spec.GENESIS_EPOCH, activation_epoch=spec.GENESIS_EPOCH,
    exit_epoch=spec.FAR_FUTURE_EPOCH, withdrawable_epoch=spec.FAR_FUTURE_EPOCH) for i in range(N)])
state.balances = spec.Balances(data=balances)
state.randao_mixes = spec.RandaoMixes(data=[spec.Bytes32(b'\x00'*32) for _ in range(spec.EPOCHS_PER_HISTORICAL_VECTOR)])
state.proposer_lookahead = spec.ProposerLookahead(data=[spec.ValidatorIndex(0)] * (spec.MIN_SEED_LOOKAHEAD + 1) * spec.SLOTS_PER_EPOCH)
state.slot = spec.Slot(spec.SLOTS_PER_EPOCH * 11 - 1)  # last slot of epoch 10, where process_epoch runs
T = spec.get_current_epoch(state)
assert T == 10
for e in range(T, T + 4):
    state.attesting_sets[e % spec.ATTESTING_SET_EPOCHS] = spec.compute_upgrade_attesting_set(state, spec.Epoch(e))

state.randao_mixes[T % spec.EPOCHS_PER_HISTORICAL_VECTOR] = spec.Bytes32(b'\x00'*32)  # epoch e withheld
withheld = list(spec.get_beacon_proposer_indices(state, spec.Epoch(T + 2)))
state.randao_mixes[T % spec.EPOCHS_PER_HISTORICAL_VECTOR] = spec.Bytes32(b'\xab'*32)  # epoch e's last block revealed
published = list(spec.get_beacon_proposer_indices(state, spec.Epoch(T + 2)))
print('withheld-reveal schedule for e+2:', [int(i) for i in withheld[:8]])
print('published-reveal schedule for e+2:', [int(i) for i in published[:8]])
print('the two branches differ:', withheld != published)
# The schedule for e+1 is already fixed and does not depend on mix(e): at the
# end of e it is read from the stored window, computed one epoch earlier.
