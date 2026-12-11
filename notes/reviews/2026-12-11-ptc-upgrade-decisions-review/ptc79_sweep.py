"""Task #79: sweep the spec's own fork-choice functions over every split at 32 and 128.

Verifies, with the built pyspec at the base SHA:
  - theft (empty-building attacker stands) needs X >= 10 of 32, 39 of 128
  - griefing (proposer builds empty, attesters overrule) needs X >= 8 of 32, 27 of 128
  - majority-only stop needs X >= 16 of 32, 64 of 128
  - at the upgrade: 12 present votes pass nothing, 13-16 only the margin, 17 all three
"""
import itertools
import eth_consensus_specs.pq.mainnet as S
import eth_consensus_specs.gloas.mainnet as G

spec = S
ROOT = b"\x00" * 32
PARENT = b"\x01" * 32
BOOST = b"\x02" * 32

class Blk:
    def __init__(self, slot, parent):
        self.slot = slot
        self.parent_root = parent

class Store:
    def __init__(self, votes_t, votes_d):
        self.blocks = {ROOT: Blk(100, PARENT), PARENT: Blk(99, b"\x03" * 32)}
        self.payload_timeliness_vote = {ROOT: votes_t}
        self.payload_data_availability_vote = {ROOT: votes_d}
        self.payloads = {ROOT: object()}          # payload verified locally
        self.proposer_boost_root = BOOST          # boosted proposer backs the empty payload
        self.time = 0

# get_current_slot is called by should_extend_payload's assert: block.slot + 1 == current slot
S.get_current_slot = lambda store: 101
G.get_current_slot = lambda store: 101

# is_parent_node_full(store, boosted block): BOOST block's parent is PARENT whose payload
# is not verified -> treat as parent-node-full = False by removing BOOST from blocks?
# should_extend_payload's last disjunct: store.blocks[proposer_root].parent_root != root
# BOOST's parent is PARENT != ROOT -> True -> should_extend_payload returns True trivially!
# Fix: make the boosted block's parent the audited root, so that disjunct is False and
# is_parent_node_full decides. Give the boosted block a payload status path where its own
# timeliness check fails (its list is all None) -> is_parent_node_full returns False.
store_stub_boost = None

def make_store(votes):
    st = Store(list(votes), list(votes))
    # boosted block: parent is ROOT (the audited block), slot 101, with an untimely payload view
    boost_blk = Blk(101, ROOT)
    st.blocks[BOOST] = boost_blk
    st.blocks[ROOT].slot = 100
    st.payload_timeliness_vote[BOOST] = [None] * len(votes)  # untimely -> is_parent_node_full False
    st.payload_data_availability_vote[BOOST] = [None] * len(votes)
    st.payloads[BOOST] = object()
    return st

def parent_node_full(store, block):
    # Theft/griefing scenario: the boosted proposer built on the EMPTY payload of the
    # audited root, so its parent payload status is EMPTY and this disjunct is False.
    # should_extend_payload must then come from the majority and margin checks alone.
    return False

S.is_parent_node_full = parent_node_full
G.is_parent_node_full = parent_node_full

def sweep(n):
    theft_x = grief_x = maj_x = None
    margin_only = {}
    for X in range(n + 1):
        # THEFT: attacker's X "no", honest n-X "yes"; does the empty-building attacker stand?
        # attacker stands iff NOT should_extend_payload (with the boost backing the empty block)
        votes = [False] * X + [True] * (n - X)
        st = make_store(votes)
        extends = S.should_extend_payload(st, ROOT)
        if theft_x is None and not extends:
            theft_x = X
        # MAJORITY-ONLY: with the margin rule removed, X "no" against honest "yes" stop
        # a timely payload when the cast yes count fails: n-X <= n//2  ->  X >= n - n//2
        votes2 = [False] * X + [True] * (n - X)
        st2 = make_store(votes2)
        st2.payload_data_availability_vote[ROOT] = list(votes2)
        timely = G.payload_timeliness(st2, ROOT, True)
        if maj_x is None and not timely:
            maj_x = X
    # GRIEFING: attacker X tells proposer "no", others "yes"; honest h vote yes (to all).
    # proposer sees yes=h, no=n-h; builds empty iff no > n//2 (should_build_on_full path:
    # timely=False query counts no-votes: sum(vote==False) > n//2).
    # attesters see yes=h+X, no=n-h-X; overrule iff should_extend_payload.
    for X in range(n + 1):
        works = False
        for h in range(0, n - X + 1):
            proposer_votes = [True] * h + [False] * (n - h)
            # proposer builds empty iff "no" strict majority among cast votes: n-h > n//2
            builds_empty = (n - h) > n // 2
            attester_votes = [True] * (h + X) + [False] * (n - h - X)
            st3 = make_store(attester_votes)
            # attesters overrule the empty-builder when their fork choice extends the
            # full payload: should_extend_payload returns True on their view
            overruled = S.should_extend_payload(st3, ROOT)
            if builds_empty and overruled:
                works = True
        if grief_x is None and works:
            grief_x = X
    # UPGRADE: present members all voting timely, on a full 32-list (F/F+1 window)
    for present in range(n + 1):
        votes = [True] * present + [None] * (n - present)
        st4 = make_store(votes)
        st4.payload_data_availability_vote[ROOT] = list(votes)
        timely = G.payload_timeliness(st4, ROOT, True)
        avail = G.payload_data_availability(st4, ROOT, True)
        margin = S.has_payload_vote_margin(votes)
        passed = sum([timely, avail, margin])
        margin_only[present] = (passed, timely and avail, margin)
    return theft_x, grief_x, maj_x, margin_only

for n in (32, 128):
    t, g, mj, mo = sweep(n)
    print(f"n={n}: theft X>={t} (record 10/39), griefing X>={g} (record 8/27), majority-only X>={mj} (record 16/64)")
    if n == 32:
        for p in (12, 13, 16, 17):
            passed, maj, marg = mo[p]
            print(f"   present={p}: checks passed={passed}/3 (timely&avail={maj}, margin={marg})")
