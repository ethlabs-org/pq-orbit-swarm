"""Model of validator.md's block-attestation ordering and the group cap of
group_single_attestations (pq-orbit b4a00e5ab). Data = (slot, name, attesters).
Signature and orbit budgets are not binding in these cases and are left out."""
MAX_ATTESTATIONS_PQ = 16

def tier(block_slot, slot):            # rule 2: previous slot, then source-timely (delay <= 5), then rest
    d = block_slot - slot
    return 0 if d == 1 else (1 if d <= 5 else 2)

def guide(block_slot, data):           # rules 2 and 3 as written
    return sorted(data, key=lambda x: (tier(block_slot, x[0]), -x[0], -x[2]))

def fix_a(block_slot, data):           # one group per waiting slot first, then the guide's order
    g = guide(block_slot, data); seen = set(); first = []; rest = []
    for x in g:
        (first if x[0] not in seen else rest).append(x); seen.add(x[0])
    return first + rest

def fix_b(block_slot, data):           # fix A, then the remaining data by attesters across slots
    g = guide(block_slot, data); seen = set(); first = []; rest = []
    for x in g:
        (first if x[0] not in seen else rest).append(x); seen.add(x[0])
    return first + sorted(rest, key=lambda x: -x[2])

def included(order):                   # the group cap: new data is skipped once 16 groups exist
    return order[:MAX_ATTESTATIONS_PQ]

def show(title, data, block_slot):
    print(title)
    for name, f in (("guide", guide), ("one group per slot first", fix_a), ("that, then rest by attesters", fix_b)):
        inc = included(f(block_slot, data))
        lost = [(x[1], x[2]) for x in data if x not in inc and not x[1].startswith("byz")]
        print(f"  {name:30s} honest votes dropped: {sum(n for _, n in lost):4d} {lost}")

s = 100
byz = [(s + 1, f"byz{i}", 1) for i in range(15)]
show("slot s+1 missed, block at s+2, honest votes unanimous per slot",
     [(s, "honest s", 192), (s + 1, "honest s+1", 192)] + byz, s + 2)
show("same, honest votes of each slot split over two data",
     [(s, "honest s a", 120), (s, "honest s b", 72), (s + 1, "honest s+1 a", 150), (s + 1, "honest s+1 b", 42)] + byz, s + 2)
import math
print("stall threshold p with (1-p)^2 < 2/3:", round(1 - math.sqrt(2/3), 4))
