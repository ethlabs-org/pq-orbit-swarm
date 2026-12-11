"""Empirical check of last-proposer schedule steering under the pq-orbit spec.

Mirrors compute_proposer_indices: per-slot seed = sha256(epoch_seed + slot).
Two candidate epoch seeds (whale's two randao-mix choices) give two
independent 32-slot schedules. Registry: 96 max-balance validators (32 of
them the whale's) and 512 min-balance validators, the same class structure as
the 9,728-validator registry in the review at one sixteenth of the selection
cost; the whale's stake share is 0.327 and its share of the max-balance class
is 0.333. Model: X ~ Binomial(32, p), E[(Delta-1)+] = 1.042 at p = 0.327.
"""
import sys, random
sys.path.insert(0, '.')
from tests.core.pyspec.eth_consensus_specs.pq import minimal as spec

state = spec.BeaconState()
state.fork = spec.Fork(previous_version=spec.config.PQ_FORK_VERSION,
                       current_version=spec.config.PQ_FORK_VERSION, epoch=spec.Epoch(0))
state.genesis_validators_root = spec.Root(b'\x11'*32)
N_CORE, N_SMALL = 96, 512
WHALE = 32  # the whale owns validators 0..31, a third of the max-balance class
balances = [spec.MAX_EFFECTIVE_BALANCE_PQ]*N_CORE + [spec.MIN_ACTIVATION_BALANCE]*N_SMALL
state.validators = spec.Validators(data=[spec.Validator(
    pubkey=spec.XMSSPubkey(bytes([i % 251])*36), vrf_root=spec.VRFRoot(b'\x00'*36),
    withdrawal_credentials=spec.COMPOUNDING_WITHDRAWAL_PREFIX+b'\x00'*31,
    effective_balance=spec.Gwei(balances[i]), slashed=False,
    activation_eligibility_epoch=spec.GENESIS_EPOCH, activation_epoch=spec.GENESIS_EPOCH,
    exit_epoch=spec.FAR_FUTURE_EPOCH, withdrawable_epoch=spec.FAR_FUTURE_EPOCH)
    for i in range(len(balances))])
state.balances = spec.Balances(data=balances)
state.randao_mixes = spec.RandaoMixes(data=[spec.Bytes32(b'\x33'*32)]*spec.EPOCHS_PER_HISTORICAL_VECTOR)
state.slot = spec.Slot(0)
cands = spec.get_attesting_candidates(state, spec.Epoch(100))
START_SLOT = spec.compute_start_slot_at_epoch(spec.Epoch(2))

def schedule_count(seed):
    n = 0
    for s in range(32):
        slot_seed = spec.sha256(seed + spec.uint_to_bytes(spec.Uint64(START_SLOT + s)))
        if spec.compute_balance_weighted_selection(state, cands, slot_seed, spec.Uint64(1), True)[0] < WHALE:
            n += 1
    return n

random.seed(11)
TRIALS = 200
whale_slots = 0; total_slots = 0
gains = []
hist = [0]*33
for t in range(TRIALS):
    seed_a = spec.Bytes32(random.randbytes(32))
    seed_b = spec.Bytes32(random.randbytes(32))
    xa = schedule_count(seed_a)
    xb = schedule_count(seed_b)
    total_slots += 64
    whale_slots += xa + xb
    hist[xa] += 1
    gains.append(max(xb - xa - 1, 0))
p_hat = whale_slots / total_slots
e_gain = sum(gains) / TRIALS
print(f'per-slot whale selection probability p_hat = {p_hat:.4f}  (stake share 0.327)')
print(f'X_A histogram (0..32, nonzero): ' + ', '.join(f'{k}:{v}' for k,v in enumerate(hist) if v))
print(f'mean X_A = {sum(k*v for k,v in enumerate(hist))/TRIALS:.2f}  (Binomial(32, p_hat) mean = {32*p_hat:.2f})')
print(f'empirical E[(Delta-1)+] per withheld last slot = {e_gain:.4f}')
print(f'binomial model at p=0.327: E[(Delta-1)+] = 1.042')
ann = 82125 * p_hat * e_gain * 0.052
print(f'annual steering value at this share: {ann:.0f} ETH/yr')
