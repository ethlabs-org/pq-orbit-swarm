"""
Timing of balance changes and exits against the core's entry budget, run on
the spec (mainnet preset).

    python entry_timing.py SCENARIO [EPOCHS]

Common state: a full core of 4,030 validators at 8,192 ETH and 2,114 at
300-799 ETH (the bar: the last-ranked member holds 300 ETH); outside the core,
QUEUE = 40 "queued" validators raised to 400 ETH just before the first
update (so they start outside the core), which outrank the bar and wait for
budget, a staker's validator X at 32 ETH, and 2,300 validators at 32 ETH.

Scenarios (epoch numbers count updates from the start):

- base: nothing else happens; the queue enters at the churn pace.
- block: at update 10, X's effective balance becomes 8,192 ETH (a
  consolidation into it, or a deposit), so X ranks first among the entrants.
- block_exit: as block, and at update 30, before the budget reaches 8,192 ETH,
  X initiates its exit (`exit_epoch` set), so it is no longer an entrant.
- handoff: a staker's core member at 8,192 ETH reaches its exit epoch at
  update 10, and its outside validator X is raised to 8,192 ETH at update 8.
- displace: at update 10, 30 staker validators outside the core (at 32 ETH)
  are raised to 301 ETH; the queue is empty in this scenario.

Prints one JSON line per update: budget, carry, entrants by group, and the
validators that left the core, then a summary. Asserts on every update that
the effective balance entering is at most the budget.
"""

import json
import sys

from harness import ETH, load_spec, make_state, mix, step

SCENARIO = sys.argv[1]
EPOCHS = int(sys.argv[2]) if len(sys.argv) > 2 else 60

spec = load_spec()
QUEUE = 0 if SCENARIO == "displace" else 40
STAKER_SMALL = 30 if SCENARIO == "displace" else 0
ebs = (
    [8192] * 4030
    + [300 + (i % 500) for i in range(2114)]
    + [32] * QUEUE  # raised to 400 ETH before the first update
    + [32]  # X
    + [32] * STAKER_SMALL
    + [32] * 2300
)
queue = set(range(6144, 6144 + QUEUE))
X = 6144 + QUEUE
small = set(range(X + 1, X + 1 + STAKER_SMALL))
EXITING_CORE = 0  # a core member at 8,192 ETH, for handoff
state = make_state(spec, ebs, seed_tag=(SCENARIO, "init"))
start = int(spec.get_current_epoch(state))


def set_eb(i, eth):
    state.validators[i].effective_balance = eth * ETH
    state.balances[i] = eth * ETH


def group(i):
    if i in queue:
        return "queue"
    if i == X:
        return "X"
    if i in small:
        return "staker_301"
    if i < 4030:
        return "core_8192"
    if i < 6144:
        return "core_bar"
    return "other"


rows = []
for i in queue:
    set_eb(i, 400)
for t in range(EPOCHS):
    if SCENARIO in ("block", "block_exit") and t == 10:
        set_eb(X, 8192)
    if SCENARIO == "block_exit" and t == 30:
        state.validators[X].exit_epoch = spec.Epoch(start + t + 300)
        state.validators[X].withdrawable_epoch = spec.Epoch(start + t + 556)
    if SCENARIO == "handoff":
        if t == 8:
            set_eb(X, 8192)
        if t == 0:
            # Exit epoch equal to the target epoch of update 10: no longer a
            # candidate there
            state.validators[EXITING_CORE].exit_epoch = spec.Epoch(start + 10 + 2)
            state.validators[EXITING_CORE].withdrawable_epoch = spec.Epoch(start + 10 + 258)
    if SCENARIO == "displace" and t == 10:
        for i in small:
            set_eb(i, 301)
    target, info = step(spec, state, mix((SCENARIO, t)))
    assert info["entered_balance"] <= info["budget"]
    entered = {}
    for i in info["entered"]:
        entered[group(i)] = entered.get(group(i), 0) + 1
    left = {}
    for i in info["left"]:
        left[group(i)] = left.get(group(i), 0) + 1
    row = dict(
        t=t,
        budget=round(info["budget"] / ETH, 1),
        carry=round(info["carry_out"] / ETH, 1),
        churn=round(info["churn"] / ETH, 1),
        entered=entered,
        entered_eth=round(info["entered_balance"] / ETH, 1),
        left=left,
    )
    rows.append(row)
    print(json.dumps(row), flush=True)

queue_entries = [sum(r["entered"].get("queue", 0) for r in rows if r["t"] == t) for t in range(EPOCHS)]
x_entry = [r["t"] for r in rows if "X" in r["entered"]]
gaps = []
last = None
for t, n in enumerate(queue_entries):
    if n:
        if last is not None:
            gaps.append(t - last)
        last = t
print(
    json.dumps(
        dict(
            summary=True,
            scenario=SCENARIO,
            churn=rows[0]["churn"],
            queue_entered=sum(queue_entries),
            longest_gap_between_queue_entries=max(gaps) if gaps else None,
            max_queue_entries_in_one_update=max(queue_entries),
            x_entered_at=x_entry,
            staker_301_entered=sum(r["entered"].get("staker_301", 0) for r in rows),
            core_bar_left=sum(r["left"].get("core_bar", 0) for r in rows),
            max_entered_eth_in_one_update=max(r["entered_eth"] for r in rows),
        )
    )
)
