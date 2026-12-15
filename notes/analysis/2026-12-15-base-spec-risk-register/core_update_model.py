"""Randomized pre-check of properties P2/P3 on a verbatim copy of
compute_core_indices_and_update_churn (pq-orbit ff59f2288, beacon-chain.md).
Only the state accessors are stubbed. Not a pyspec run."""
import hashlib, random, math
from dataclasses import dataclass

FAR = 2**64 - 1
ETH = 10**9
MAXEB = 2048 * ETH

@dataclass
class V:
    effective_balance: int
    activation_epoch: int
    exit_epoch: int
    slashed: bool

class State:
    pass

def is_active_validator(v, epoch):
    return v.activation_epoch <= epoch < v.exit_epoch

def get_attesting_candidates(state, epoch):
    return [i for i, v in enumerate(state.validators) if is_active_validator(v, epoch) and not v.slashed]

def get_core_rank(state, epoch, index):
    seed = state.seeds[epoch]
    return (MAXEB - state.validators[index].effective_balance,
            int.from_bytes(hashlib.sha256(seed + index.to_bytes(8, 'little')).digest()[0:8], 'little'),
            index)

def compute_core(state, epoch, CORE_SIZE, trace):
    previous_core = state.core[epoch - 1]
    core = {index for index in previous_core if is_active_validator(state.validators[index], epoch)}
    if state.leak and len(core) > 0:
        trace.update(leak=True)
        return [index for index in previous_core if index in core]
    budget = state.core_entry_balance + state.churn
    candidates = get_attesting_candidates(state, epoch)
    eligible = core.union(index for index in candidates if state.validators[index].exit_epoch == FAR)
    target = sorted(eligible, key=lambda index: get_core_rank(state, epoch, index))[:CORE_SIZE]
    entrants = [index for index in target if index not in core]
    staying = sorted(core, key=lambda index: get_core_rank(state, epoch, index))
    admitted = []
    displaced = []
    spent = 0
    for index in entrants:
        cost = state.validators[index].effective_balance
        displaces = len(staying) + len(admitted) >= CORE_SIZE
        if displaces:
            cost += 2 * state.validators[staying[-1]].effective_balance
        if cost > budget:
            break
        if displaces:
            displaced.append(staying.pop())
        admitted.append(index)
        budget -= cost
        spent += cost
    opening = state.core_entry_balance
    state.core_entry_balance = budget if len(admitted) < len(entrants) else 0
    trace.update(leak=False, target=target, entrants=entrants, admitted=admitted, displaced=displaced,
                 spent=spent, opening=opening, core_before=core)
    return sorted(staying + admitted, key=lambda index: get_core_rank(state, epoch, index))

def run(seed):
    rnd = random.Random(seed)
    CORE_SIZE = rnd.choice([1, 2, 4, 8, 16])
    n = rnd.randint(1, 60)
    bal_choices = rnd.choice([[2048], [32, 2048], [32, 33, 64, 1000, 2048], [32]])
    st = State()
    st.validators = [V(rnd.choice(bal_choices) * ETH, 0, FAR, False) for _ in range(n)]
    st.core_entry_balance = 0
    st.churn = rnd.choice([128, 256, 386, 512]) * ETH
    st.seeds = {}
    st.leak = False
    # initial core: top CORE_SIZE as initialize_attesting_sets does
    st.seeds[0] = rnd.randbytes(32)
    elig = [i for i in get_attesting_candidates(st, 0) if st.validators[i].exit_epoch == FAR]
    st.core = {0: sorted(elig, key=lambda i: get_core_rank(st, 0, i))[:CORE_SIZE]}
    bound = math.ceil(3 * MAXEB / st.churn)
    waiting_streak = 0
    max_streak = 0
    for epoch in range(1, 400):
        st.seeds[epoch] = rnd.randbytes(32)
        # random lifecycle events
        for _ in range(rnd.randint(0, 2)):
            r = rnd.random()
            if r < 0.25:
                st.validators.append(V(rnd.choice(bal_choices) * ETH, epoch + rnd.randint(0, 3), FAR, False))
            elif r < 0.5 and st.validators:
                v = rnd.choice(st.validators)
                if v.exit_epoch == FAR:
                    v.exit_epoch = epoch + rnd.randint(1, 6)
            elif r < 0.6 and st.validators:
                v = rnd.choice(st.validators)
                if not v.slashed:
                    v.slashed = True
                    if v.exit_epoch == FAR:
                        v.exit_epoch = epoch + rnd.randint(1, 30)
            elif r < 0.8 and st.validators:
                v = rnd.choice(st.validators)
                v.effective_balance = rnd.choice(bal_choices) * ETH
        st.leak = rnd.random() < 0.1
        st.churn = rnd.choice([128, 256, 386, 512]) * ETH if rnd.random() < 0.1 else st.churn
        bound = max(bound, math.ceil(3 * MAXEB / st.churn))
        t = {}
        new = compute_core(st, epoch, CORE_SIZE, t)
        st.core[epoch] = new
        eb = lambda i: st.validators[i].effective_balance
        rank = lambda i: get_core_rank(st, epoch, i)
        assert len(new) == len(set(new)), "dup"
        assert len(new) <= max(CORE_SIZE, len(st.core[epoch - 1])), "size"
        assert all(is_active_validator(st.validators[i], epoch) for i in new), "inactive member"
        if t['leak']:
            assert set(new) <= set(st.core[epoch - 1])
            continue
        tgt = set(t['target'])
        assert not (set(t['displaced']) & tgt), "displaced member in target"
        for a in t['admitted']:
            for d in t['displaced']:
                assert rank(a) < rank(d), "entrant does not outrank displaced"
                assert eb(a) >= eb(d), "entrant smaller than displaced"
        assert all(not st.validators[a].slashed and st.validators[a].exit_epoch == FAR for a in t['admitted'])
        if len(t['admitted']) == len(t['entrants']):
            assert set(new) == tgt, "walk finished but core != target"
        # spend inequality and carry bound
        assert sum(eb(a) for a in t['admitted']) + 2 * sum(eb(d) for d in t['displaced']) <= t['spent']
        assert t['spent'] + st.core_entry_balance <= t['opening'] + st.churn
        assert st.core_entry_balance < 3 * MAXEB, "carry bound"
        # leavers: inactive at epoch or displaced
        for i in set(st.core[epoch - 1]) - set(new):
            assert (not is_active_validator(st.validators[i], epoch)) or i in t['displaced']
        # progress
        if t['entrants'] and not t['admitted']:
            waiting_streak += 1
        else:
            waiting_streak = 0
        max_streak = max(max_streak, waiting_streak)
        assert waiting_streak < bound, f"no admission for {waiting_streak} non-leak updates, bound {bound}"
    return max_streak, bound

worst = 0
for s in range(3000):
    m, b = run(s)
    worst = max(worst, m)
print("ok: 3000 runs; longest no-admission streak with an entrant waiting:", worst)
