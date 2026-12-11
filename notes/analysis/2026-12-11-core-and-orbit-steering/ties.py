"""
Tied validators at the core's cut, run on the spec (mainnet preset).

    python ties.py K M B EPOCHS [SEED] [spec|carry_ties]

Builds a state with a full core: 4,030 validators at 8,192 ETH, 2,114 - K
validators spread over B+1 .. B+500 ETH, K validators at exactly B ETH, and
outside the core M more validators at B ETH plus 2,300 at 32 ETH (orbit
candidates). The K + M validators at B are tied; nobody outside the core
outranks them. Effective balances stay fixed; each epoch gets a fresh RANDAO
mix. The script runs EPOCHS updates with `process_attesting_set_update` and
prints one JSON line: core entry churn, number of entries (swaps), epochs in
which the carried budget was dropped to zero while a tied entrant waited,
the share of target epochs each tied validator spent in the core, and the
mean length of completed spells in and out of the core. With `carry_ties` the
run replaces `update_core` with the record's proposal (marked in the code; not
the spec).
"""

import json
import math
import sys

from harness import ETH, core_of, load_spec, make_state, mix, step

K, M, B, EPOCHS = (int(x) for x in sys.argv[1:5])
SEED = sys.argv[5] if len(sys.argv) > 5 else "ties"
VARIANT = sys.argv[6] if len(sys.argv) > 6 else "spec"

spec = load_spec()
if VARIANT == "carry_ties":
    # Not the spec: the proposal in the record. When the walk ends because
    # the next ranked entrant does not outrank the incumbent it faces but
    # ties with it on effective balance, keep the unspent budget, up to that
    # entrant's balance, instead of dropping it.
    def update_core(state, epoch, candidates):
        previous_core = spec.get_attesting_set(state, spec.Epoch(epoch - 1)).core
        candidate_set = set(candidates)
        staying_core = [index for index in previous_core if index in candidate_set]
        budget = spec.get_core_entry_budget(state, previous_core, staying_core)
        if spec.is_core_entry_frozen(state, staying_core):
            entrants = []
            carried_budget = budget
        else:
            ranked = spec.get_core_entrants(state, epoch, set(staying_core), candidates)
            qualified = spec.get_qualified_core_entrants(state, epoch, staying_core, ranked)
            entrants, carried_budget = spec.compute_funded_core_entrants(state, qualified, budget)
            free_seats = max(0, spec.config.CORE_SIZE - len(staying_core))
            j = len(qualified) - free_seats
            if len(entrants) == len(qualified) and len(qualified) < len(ranked) and j >= 0:
                staying_by_rank = sorted(
                    staying_core,
                    key=lambda index: spec.get_core_rank(state, epoch, index),
                    reverse=True,
                )
                nxt = ranked[len(qualified)]
                eb = state.validators[nxt].effective_balance
                if j < len(staying_by_rank) and eb == state.validators[staying_by_rank[j]].effective_balance:
                    spent = sum(state.validators[i].effective_balance for i in entrants)
                    carried_budget = spec.Gwei(min(budget - spent, eb))
        displaced = spec.get_displaced_core_validators(state, epoch, staying_core, len(entrants))
        state.core_entry_balance = carried_budget
        return spec.compute_updated_core(staying_core, entrants, displaced)

    spec.update_core = update_core
above = [B + 1 + (i % 500) for i in range(2114 - K)]
ebs = [8192] * 4030 + above + [B] * K + [B] * M + [32] * 2300
tied = list(range(4030 + len(above), 4030 + len(above) + K + M))
state = make_state(spec, ebs, seed_tag=(SEED, "init"))

swaps = 0
dropped = 0
in_core = {i: 0 for i in tied}
churn = None
history = []
# Completed spells (consecutive target epochs in or out of the core) of tied validators
was_in = {i: i in core_of(spec, state, int(spec.get_current_epoch(state)) + 1) for i in tied}
run_len = {i: None for i in tied}  # None until the first change: spells cut by the start are not counted
spells_in = []
spells_out = []
for t in range(EPOCHS):
    target, info = step(spec, state, mix((SEED, t)))
    churn = info["churn"]
    swaps += len(info["entered"])
    assert info["entered_balance"] <= info["budget"]
    for i in info["entered"]:
        assert i in tied
    # A carry was dropped if the budget before the walk was positive, nothing
    # entered, and nothing was carried
    if not info["entered"] and info["carry_out"] == 0 and info["budget"] > 0:
        dropped += 1
    core = core_of(spec, state, target)
    for i in tied:
        in_core[i] += i in core
        now = i in core
        if now != was_in[i]:
            if run_len[i] is not None:
                (spells_in if was_in[i] else spells_out).append(run_len[i])
            run_len[i] = 0
            was_in[i] = now
        if run_len[i] is not None:
            run_len[i] += 1
    history.append((info["budget"] // ETH, info["carry_out"] // ETH, len(info["entered"])))

shares = sorted(round(v / EPOCHS, 3) for v in in_core.values())
print(
    json.dumps(
        dict(
            K=K,
            M=M,
            B=B,
            epochs=EPOCHS,
            churn_eth=churn / ETH,
            epochs_per_entry_at_churn=math.ceil(B * ETH / churn),
            swaps=swaps,
            swaps_per_epoch=round(swaps / EPOCHS, 4),
            churn_pace=round(churn / (B * ETH), 4),
            carry_dropped_epochs=dropped,
            tied_core_share_min=shares[0],
            tied_core_share_max=shares[-1],
            variant=VARIANT,
            completed_spells_in=len(spells_in),
            mean_spell_in=round(sum(spells_in) / len(spells_in), 1) if spells_in else None,
            completed_spells_out=len(spells_out),
            mean_spell_out=round(sum(spells_out) / len(spells_out), 1) if spells_out else None,
            first_40=history[:40],
        )
    )
)
