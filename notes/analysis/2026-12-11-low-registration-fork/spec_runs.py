"""
Run pq-orbit's own upgrade on Heze states with partial registration, and check
model.py against it. Minimal preset.

Run from a clone of ethlabs-org/consensus-specs at
7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2 after `make build` (uv >= 0.13.4):

    .venv/bin/python <this folder>/spec_runs.py > <this folder>/spec_runs_output.txt

Setup. 512 validators built by population() below: a "pool" entity (120 x 32 ETH
0x01 and 10 x 2,048 ETH 0x02), a second large entity (30 x 32, 6 x 2,048), four
entities with 2 x 1,024 0x02 and 10 x 32 0x01 each, ten with one 512 ETH 0x02
and three 32 ETH 0x01 each, 0x02 singles of 64 to 1,984 ETH, 0x01 singles of
32 ETH, 8 validators with 0x00 credentials, and 6 singles that start exiting in
Heze at epoch 1. Config overrides as in the PQ tests: CORE_SIZE 48, ORBIT_SIZE
16 (mainnet's 3:1), UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY 2, so the sweep
run is short. No builders. The upgrade is at F = 4.

For each order of registration (model.registration_order: large entities first,
small first, consolidated validators first, random entities), each share of
stake (30, 50, 70%) and with and without key merges (model.merges_for), the
script:
1. adds Heze registrations (and consolidation entries) for the registered set,
   processes Heze to F's first slot, and calls the spec's upgrade_to_pq;
2. compares with model.fork(): registered stake, the core (size, cut, stake, and
   membership above the cut), the orbit's candidate count and size, the base
   reward per increment, the churns read from the attesting set's stake, which
   PTC seats of F and F+1 can vote, the proposers of F and F+1, and the exit and
   withdrawable epochs of every unregistered validator and merge source;
3. sets every attesting-set member's flags in F and F+1 and checks that F is
   justified at the end of F and finalized at the end of F+1; then reruns F with
   the largest entity's core validators silent and checks justification against
   the model's rule (2/3 of the core's stake);
4. runs process_withdrawals once per slot from F + 2 until the sweep has passed
   every record, and compares the payload count, and the full withdrawal of every
   unregistered validator with an address, with model.sweep_payloads.
Every mismatch is printed and counted; the last line gives the totals.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402

from eth_consensus_specs.heze import minimal as heze_base  # noqa: E402
from eth_consensus_specs.pq import minimal as pq_base  # noqa: E402
from eth_consensus_specs.test.context import get_copy_of_spec, spec_with_config_overrides  # noqa: E402
from eth_consensus_specs.test.helpers.genesis import create_genesis_state  # noqa: E402
from eth_consensus_specs.test.helpers.keys import get_vrf_root, xmss_pubkeys  # noqa: E402

ETH = 10**9
F = 4
CORE, ORBIT, DELAY = 48, 16, 2
FORKS = {
    f"{name}_FORK_EPOCH": 0
    for name in ("ALTAIR", "BELLATRIX", "CAPELLA", "DENEB", "ELECTRA", "FULU", "GLOAS", "HEZE")
}
heze, _ = spec_with_config_overrides(get_copy_of_spec(heze_base), FORKS)
pq, _ = spec_with_config_overrides(
    get_copy_of_spec(pq_base),
    {
        **FORKS,
        "PQ_FORK_EPOCH": F,
        "CORE_SIZE": CORE,
        "ORBIT_SIZE": ORBIT,
        "UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY": DELAY,
    },
)
P = dict(
    model.MAINNET,
    CORE_SIZE=CORE,
    ORBIT_SIZE=ORBIT,
    PTC_SIZE_PQ=int(pq.PTC_SIZE_PQ),
    MAX_WITHDRAWALS_PER_PAYLOAD=int(pq.MAX_WITHDRAWALS_PER_PAYLOAD),
    MAX_VALIDATORS_PER_WITHDRAWALS_SWEEP=int(pq.MAX_VALIDATORS_PER_WITHDRAWALS_SWEEP),
    UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY=DELAY,
    SLOTS_PER_EPOCH=int(pq.SLOTS_PER_EPOCH),
)
# Churn constants differ between presets: take them from the spec's config
for key in ("CHURN_LIMIT_QUOTIENT_GLOAS", "CONSOLIDATION_CHURN_LIMIT_QUOTIENT"):
    P[key] = int(getattr(pq.config, key))
for key in ("MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA", "MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS"):
    P[key] = int(getattr(pq.config, key)) // ETH
assert int(pq.MAX_EFFECTIVE_BALANCE_PQ) == P["MAX_EFFECTIVE_BALANCE_PQ"] * ETH
assert int(pq.BASE_REWARD_FACTOR) == P["BASE_REWARD_FACTOR"]
assert int(pq.config.PROPOSER_SCORE_BOOST) == P["PROPOSER_SCORE_BOOST"]

mismatches = 0


def check(label, spec_value, model_value):
    global mismatches
    if spec_value != model_value:
        mismatches += 1
        print(f"  MISMATCH {label}: spec {spec_value} model {model_value}")


def population():
    """(effective balance ETH, prefix, entity, exiting) per validator, 512 of them."""
    rng = random.Random(7)
    out = []
    entity = 0

    def add(n, eth, prefix, ent, exiting=0):
        for _ in range(n):
            out.append((eth, prefix, ent, exiting))

    add(120, 32, 1, entity)
    add(10, 2048, 2, entity)
    entity += 1
    add(30, 32, 1, entity)
    add(6, 2048, 2, entity)
    entity += 1
    for _ in range(4):
        add(2, 1024, 2, entity)
        add(10, 32, 1, entity)
        entity += 1
    for _ in range(10):
        add(1, 512, 2, entity)
        add(3, 32, 1, entity)
        entity += 1
    for _ in range(40):
        add(1, rng.choice([64, 96, 160, 300, 640, 1200, 1984]), 2, entity)
        entity += 1
    add(8, 32, 0, entity)  # 0x00: one entity
    entity += 1
    for i in range(512 - len(out)):
        add(1, 32, 1, entity, exiting=int(i < 6))
        entity += 1
    rng.shuffle(out)
    return out


POP = population()
ADDRESS = {}


def address_of(entity):
    return ADDRESS.setdefault(entity, bytes([0x10 + entity % 200, entity // 200]) + b"\x33" * 18)


def heze_state(registered, merges):
    state = create_genesis_state(
        spec=heze, validator_balances=[eth * ETH for eth, *_ in POP], activation_threshold=heze.MIN_ACTIVATION_BALANCE,
        builder_count=0,
    )
    for i, (eth, prefix, entity, exiting) in enumerate(POP):
        v = state.validators[i]
        if prefix == 0:
            v.withdrawal_credentials = heze.BLS_WITHDRAWAL_PREFIX + b"\x44" * 31
        else:
            pre = heze.ETH1_ADDRESS_WITHDRAWAL_PREFIX if prefix == 1 else heze.COMPOUNDING_WITHDRAWAL_PREFIX
            v.withdrawal_credentials = pre + b"\x00" * 11 + address_of(entity)
        v.effective_balance = eth * ETH
        state.balances[i] = eth * ETH
    heze.process_slots(state, heze.SLOTS_PER_EPOCH)
    for i, (*_, exiting) in enumerate(POP):
        if exiting:
            heze.initiate_validator_exit(state, i)
    for i in sorted(registered):
        if i in merges:
            pq_data = heze.PQ_CONSOLIDATION_PREFIX + state.validators[merges[i]].pubkey
        else:
            pq_data = xmss_pubkeys[i] + get_vrf_root(i)
        state.validator_pq_registrations.append(heze.ValidatorPQRegistration(validator_index=i, pq_data=pq_data))
    heze.process_slots(state, F * heze.SLOTS_PER_EPOCH)
    # Balances at the fork equal effective balances, as the model assumes
    for i in range(len(POP)):
        state.balances[i] = state.validators[i].effective_balance
    return state


def all_flags():
    flags = pq.ParticipationFlags(0)
    for index in range(len(pq.PARTICIPATION_FLAG_WEIGHTS)):
        flags = pq.add_flag(flags, index)
    return flags


def run_epoch(state, silent=frozenset()):
    epoch = int(pq.get_current_epoch(state))
    attesting = pq.get_attesting_set(state, epoch)
    for i in list(attesting.core) + list(attesting.orbit):
        if int(i) not in silent:
            state.current_epoch_participation[i] = all_flags()
    pq.process_slots(state, (epoch + 1) * int(pq.SLOTS_PER_EPOCH))


def one(order, share, merge):
    validators = [
        dict(pos=i, eff=eth, prefix=prefix, exiting=exiting, skim=0, entity=entity)
        for i, (eth, prefix, entity, exiting) in enumerate(POP)
    ]
    today = sum(v["eff"] for v in validators if not v["exiting"])
    units = model.registration_order(validators, order, seed=1)
    registered = model.register_until(validators, units, share, today)
    merges = model.merges_for(validators, registered) if merge else {}
    pre = heze_state(registered, merges)
    post = pq.upgrade_to_pq(pre.copy())
    m = model.fork(validators, registered, P, merges, seed=0)

    legacy = {i for i in range(len(POP)) if post.validators[i].pubkey == pq.compute_legacy_xmss_pubkey(pre.validators[i].pubkey)}
    sources = {s for s, t in merges.items() if t in registered}
    keyholders = set(registered) - sources
    check("key holders", set(range(len(POP))) - legacy, keyholders)

    active = [i for i in range(len(POP)) if pq.is_active_validator(post.validators[i], F)]
    s_reg = sum(int(post.validators[i].effective_balance) for i in active) // ETH
    check("registered stake", s_reg, m["registered_stake"])
    check("brpi", int(pq.get_base_reward_per_increment(post)), m["brpi"])

    aset = pq.get_attesting_set(post, F)
    core = [int(i) for i in aset.core]
    core_eff = sorted((int(post.validators[i].effective_balance) // ETH for i in core), reverse=True)
    check("core size", len(core), m["core_size"])
    check("core stake", sum(core_eff), m["core_stake"])
    check("core cut", core_eff[-1] if core_eff else 0, m["core_cut"])
    check("core above cut", {i for i in core if post.validators[i].effective_balance // ETH > m["core_cut"]},
          {i for i in m["core"] if m["eff"][i] > m["core_cut"]})
    check("orbit candidates", int(aset.orbit_candidate_count), m["orbit_candidates"])
    check("orbit size", len(aset.orbit), m["orbit_size"])
    next_set = pq.get_attesting_set(post, F + 1)
    check("F+1 keeps F's core", sorted(int(i) for i in next_set.core), sorted(core))

    t_eth = int(pq.get_total_active_balance(post)) // ETH
    churn = model.churns(t_eth, P)
    check("exit churn", int(pq.get_exit_churn_limit(post)) // ETH, churn["exit"])
    check("activation churn", int(pq.get_activation_churn_limit(post)) // ETH, churn["activation"])
    check("consolidation churn", int(pq.get_consolidation_churn_limit(post)) // ETH, churn["consolidation"])
    check("core entry churn", int(pq.get_core_entry_churn_limit(post)) // ETH, churn["core_entry"])

    # PTC seats of F and F+1 that can vote: the holder has a registered key
    seats = present = 0
    for slot in range(F * pq.SLOTS_PER_EPOCH, (F + 2) * pq.SLOTS_PER_EPOCH):
        for i in pq.get_ptc(post, slot):
            seats += 1
            present += int(int(i) in keyholders)
            check("seat present iff key holder", int(i) not in legacy, int(i) in keyholders)
    # The alternative the record proposes: draw F's and F+1's PTC from the
    # upgraded state with PQ's compute_ptc, as the upgrade already does for
    # proposers. Every seat then belongs to a key holder.
    if not m["halts"]:
        redrawn = [
            int(i)
            for slot in range(F * pq.SLOTS_PER_EPOCH, (F + 2) * pq.SLOTS_PER_EPOCH)
            for i in pq.compute_ptc(post, pq.Slot(slot))
        ]
        check("redrawn PTC seats all hold keys", all(i in keyholders for i in redrawn), True)
    proposers = [int(i) for i in post.proposer_lookahead]
    check("proposers of F and F+1 hold keys", all(i in keyholders for i in proposers), True)

    for i in range(len(POP)):
        v = post.validators[i]
        if i in sources:
            check(f"source {i} exit/withdrawable", (int(v.exit_epoch), int(v.withdrawable_epoch), int(post.balances[i])), (F, F, 0))
        elif i not in keyholders:
            want = min(int(pre.validators[i].withdrawable_epoch), F + DELAY)
            check(f"unregistered {i} exit/withdrawable", (int(v.exit_epoch), int(v.withdrawable_epoch)), (F, want))
    check("exit queue carried", int(post.earliest_exit_epoch), int(pre.earliest_exit_epoch))

    # Finality in F and F+1 with every key holder voting. An attesting set
    # smaller than SLOTS_PER_EPOCH leaves a slot without a committee, and
    # compute_ptc's assertion then fails the transition at the end of F.
    state = post.copy()
    try:
        run_epoch(state)
        halted = False
    except AssertionError:
        halted = True
    check("transition halts at the end of F", halted, m["halts"])
    if halted:
        print(
            f"{order:12} {share:.1f} merge={int(merge)} r={s_reg / today:.3f} keys={len(keyholders)} "
            f"core={len(core)} orbit={len(aset.orbit)}: end of F fails (attesting set below SLOTS_PER_EPOCH)"
        )
        return present, seats, m["ptc_present_share"]
    justified_f = int(state.current_justified_checkpoint.epoch) == F
    run_epoch(state)
    finalized_f = int(state.finalized_checkpoint.epoch) == F
    check("F justified at end of F", justified_f, True)
    check("F finalized at end of F+1", finalized_f, True)

    # The largest entity in the core silent in F
    by_entity = {}
    for i in core:
        by_entity[POP[i][2]] = by_entity.get(POP[i][2], 0) + int(post.validators[i].effective_balance)
    big = max(by_entity, key=by_entity.get)
    silent = {i for i in core if POP[i][2] == big}
    state = post.copy()
    run_epoch(state, silent)
    online = sum(core_eff) * ETH - by_entity[big]
    check("justified with largest entity silent", int(state.current_justified_checkpoint.epoch) == F,
          3 * online >= 2 * sum(core_eff) * ETH)
    big_share = by_entity[big] / (sum(core_eff) * ETH)

    # Sweep from F + DELAY: one pass over every record
    state = post.copy()
    pq.process_slots(state, (F + DELAY) * pq.SLOTS_PER_EPOCH)
    for i in keyholders:
        state.balances[i] = state.validators[i].effective_balance  # no skims ...
    skims = sorted(i for i in keyholders if i % 7 == 0 and post.validators[i].effective_balance == pq.get_max_effective_balance(post.validators[i]))
    for i in skims:
        state.balances[i] += ETH  # ... except these
    unreg_exec = sorted(i for i in range(len(POP)) if i not in registered and POP[i][1] != 0 and not (POP[i][3]))
    exiting_exec = sorted(i for i in range(len(POP)) if POP[i][3] and POP[i][1] != 0)
    start = int(state.next_withdrawal_validator_index)
    want_payloads = model.sweep_payloads(sorted(set(skims) | set(unreg_exec) | set(exiting_exec)), len(POP), P, start)
    advanced = payloads = 0
    slot = int(state.slot)
    while advanced < len(POP):
        state.latest_execution_payload_bid.block_hash = state.latest_block_hash
        before = int(state.next_withdrawal_validator_index)
        expected = pq.get_expected_withdrawals(state)
        pq.process_withdrawals(state)
        payloads += 1
        if len(expected.withdrawals) == P["MAX_WITHDRAWALS_PER_PAYLOAD"]:
            step = (int(expected.withdrawals[-1].validator_index) + 1 - before) % len(POP)
        else:
            step = min(P["MAX_VALIDATORS_PER_WITHDRAWALS_SWEEP"], len(POP))
        advanced += step or len(POP)
        slot += 1
        pq.process_slots(state, slot)
    check("sweep payloads for one pass", payloads, want_payloads)
    check("unregistered withdrawn in full", all(int(state.balances[i]) == 0 for i in unreg_exec + exiting_exec), True)
    check("0x00 not withdrawn", all(int(state.balances[i]) > 0 for i in range(len(POP)) if POP[i][1] == 0), True)

    print(
        f"{order:12} {share:.1f} merge={int(merge)} r={s_reg / today:.3f} keys={len(keyholders)} "
        f"core={len(core)} cut={core_eff[-1] if core_eff else 0} core_stake={sum(core_eff)} "
        f"orbit={len(aset.orbit)}/{int(aset.orbit_candidate_count)} T={t_eth} brpi={int(pq.get_base_reward_per_increment(post))} "
        f"exit_churn={churn['exit']} ptc_present={present}/{seats} model_q={m['ptc_present_share']:.3f} "
        f"largest_core_share={big_share:.3f} J(F)={int(justified_f)} Fin(F)={int(finalized_f)} "
        f"sweep={payloads}"
    )
    return present, seats, m["ptc_present_share"]


if __name__ == "__main__":
    totals = []
    for order in ("large", "small", "consolidated", "random"):
        for share in (0.3, 0.5, 0.7):
            for merge in (False, True):
                totals.append(one(order, share, merge))
    present = sum(t[0] for t in totals)
    seats = sum(t[1] for t in totals)
    expected = sum(t[2] * t[1] for t in totals)
    print(f"PTC seats of F and F+1 able to vote, all runs: {present} of {seats}; model expects {expected:.1f}")
    print(f"mismatches: {mismatches}")
