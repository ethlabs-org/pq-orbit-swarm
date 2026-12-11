"""
A group-level model of the core through long inactivity leaks and recovery, for mainnet sizes.

It re-implements, per group of identical validators, the rules of
ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667 that move the core during
a leak: justification over the core (`process_justification_and_finalization`,
`weigh_justification_and_finalization`, totals floored at one increment by `get_total_balance`),
inactivity scores and penalties, missed source and target penalties, flag rewards outside a leak,
effective-balance hysteresis, ejection at EJECTION_BALANCE through the exit queue
(`compute_exit_epoch_and_update_churn`), and `update_core` (`is_core_entry_frozen`,
`get_core_entry_budget`, `get_qualified_core_entrants`, `compute_funded_core_entrants`,
`get_displaced_core_validators`), plus `compute_weak_subjectivity_period`.

Simplifications (stated in the record):
- Validators outside the core are grouped by balance; their balances do not change. The orbit's
  stake is its expectation, ORBIT_SIZE times the mean effective balance outside the core, and
  every orbit member is online unless its group is marked offline, in which case its score and
  penalties apply in expectation (drawn with probability ORBIT_SIZE / candidates outside).
- Ties in effective balance are broken by group order (the spec uses a per-epoch hash); an entrant
  tied with the last-ranked member does not displace it.
- No proposals, deposits, consolidations or withdrawals. Proposer rewards are left out.

Run: python3 leak_model.py validate     # the four pyspec scenarios, minimal constants
     python3 leak_model.py mainnet      # the mainnet tables of the record
No dependencies beyond the standard library.
"""

import math
import sys
from dataclasses import dataclass, replace

ETH = 10**9
INC = ETH
FAR = 2**64 - 1
EPOCHS_PER_DAY = 225

MAINNET = dict(
    CORE_SIZE=6144,
    ORBIT_SIZE=2048,
    CHURN_LIMIT_QUOTIENT_GLOAS=32768,
    MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA=128 * ETH,
    MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS=256 * ETH,
    CONSOLIDATION_CHURN_LIMIT_QUOTIENT=65536,
)
MINIMAL = dict(
    CORE_SIZE=16,
    ORBIT_SIZE=8,
    CHURN_LIMIT_QUOTIENT_GLOAS=16,
    MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA=64 * ETH,
    MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS=128 * ETH,
    CONSOLIDATION_CHURN_LIMIT_QUOTIENT=32,
)
COMMON = dict(
    MAX_EFFECTIVE_BALANCE_PQ=8192 * ETH,
    EJECTION_BALANCE=16 * ETH,
    INACTIVITY_SCORE_BIAS=4,
    INACTIVITY_SCORE_RECOVERY_RATE=16,
    INACTIVITY_PENALTY_QUOTIENT_BELLATRIX=2**24,
    MIN_EPOCHS_TO_INACTIVITY_PENALTY=4,
    MAX_SEED_LOOKAHEAD=4,
    MIN_VALIDATOR_WITHDRAWABILITY_DELAY=256,
    SAFETY_DECAY=10,
    BASE_REWARD_FACTOR=64,
    WEIGHTS=(15, 27, 14),  # source, target, head
    WEIGHT_DENOMINATOR=64,
)


@dataclass
class Group:
    count: int
    bal: int
    eff: int
    online: bool
    label: str
    score: float = 0
    core_from: int = FAR  # first epoch in the core; FAR when outside
    core_until: int = FAR  # first epoch no longer in the core
    exit: int = FAR  # exit epoch
    outside_from: int = 0  # first epoch it is a candidate outside the core
    voluntary: bool = False

    def in_core(self, epoch):
        return self.core_from <= epoch < self.core_until and epoch < self.exit

    def active(self, epoch):
        return epoch < self.exit


def isqrt(n):
    return math.isqrt(n)


class Model:
    def __init__(self, cfg, core, outside, exit_core_online_per_epoch=0, variant="spec"):
        # variant: "spec" (the rules at the base SHA), or a proposal for an emptied core:
        # "floor" (core entry churn at least MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA // 2),
        # "all_stake" (core entry churn from all active stake, not the attesting set),
        # "rebuild" (an emptied core is ranked anew from the candidates with no budget),
        # "rebuild_floor" (both "rebuild" and "floor"), "fund_first" (an emptied core
        # admits its first-ranked entrant whatever the budget).
        self.variant = variant
        self.c = {**COMMON, **cfg}
        self.groups = []
        for g in core:
            g.core_from = 0
            self.groups.append(g)
        for g in outside:
            self.groups.append(g)
        self.finalized = 0
        self.justified = 0
        self.prev_justified = 0
        self.bits = [False] * 4
        self.carry = 0
        self.earliest_exit_epoch = 0
        self.exit_balance_to_consume = 0
        self.exit_core_online_per_epoch = exit_core_online_per_epoch
        self.epoch = 0
        self.back_at = None
        self.log = []

    # ---------------------------------------------------------------- accessors
    def core(self, epoch):
        return [g for g in self.groups if g.in_core(epoch)]

    def outside(self, epoch):
        return [
            g
            for g in self.groups
            if g.active(epoch) and not g.in_core(epoch) and g.outside_from <= epoch
        ]

    def stake(self, groups):
        return sum(g.count * g.eff for g in groups)

    def orbit_stake(self, epoch):
        out = self.outside(epoch)
        n = sum(g.count for g in out)
        if n == 0:
            return 0, 0, 0.0
        total = self.stake(out)
        k = self.c["ORBIT_SIZE"]
        if n <= k:
            return total, n, 1.0
        return total * k // n, n, k / n

    def attesting_stake(self, epoch):
        return max(INC, self.stake(self.core(epoch)) + self.orbit_stake(epoch)[0])

    def churns(self, epoch):
        c = self.c
        t = self.attesting_stake(epoch)
        exit_churn = max(c["MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA"], t // c["CHURN_LIMIT_QUOTIENT_GLOAS"])
        exit_churn -= exit_churn % INC
        activation = min(c["MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS"], exit_churn)
        cons = t // c["CONSOLIDATION_CHURN_LIMIT_QUOTIENT"]
        cons -= cons % INC
        entry = cons // 2
        if self.variant in ("floor", "rebuild_floor"):
            entry = max(entry, c["MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA"] // 2)
        if self.variant == "all_stake":
            a = sum(g.count * g.eff for g in self.groups if g.active(epoch))
            entry = (a // c["CONSOLIDATION_CHURN_LIMIT_QUOTIENT"] // INC * INC) // 2
        return exit_churn, activation, cons, entry

    def ws_period(self, epoch):
        c = self.c
        t = max(INC, self.stake(self.core(epoch)))
        ex, act, cons, entry = self.churns(epoch)
        delta = ex + act // 3 + cons + entry
        return c["MIN_VALIDATOR_WITHDRAWABILITY_DELAY"] + c["SAFETY_DECAY"] * t // (2 * delta * 100)

    def in_leak(self):
        return (self.epoch - 1) - self.finalized > self.c["MIN_EPOCHS_TO_INACTIVITY_PENALTY"]

    # ---------------------------------------------------------------- epoch processing
    def justification(self):
        e = self.epoch
        if e <= 1:
            return
        cur_core, prev_core = self.core(e), self.core(e - 1)
        total = max(INC, self.stake(cur_core))
        cur = max(INC, self.stake([g for g in cur_core if g.online]))
        prev = max(INC, self.stake([g for g in prev_core if g.online]))
        old_prev, old_cur = self.prev_justified, self.justified
        self.prev_justified = self.justified
        self.bits = [False] + self.bits[:3]
        if prev * 3 >= total * 2:
            self.justified = e - 1
            self.bits[1] = True
        if cur * 3 >= total * 2:
            self.justified = e
            self.bits[0] = True
        b = self.bits
        if all(b[1:4]) and old_prev + 3 == e:
            self.finalized = old_prev
        if all(b[1:3]) and old_prev + 2 == e:
            self.finalized = old_prev
        if all(b[0:3]) and old_cur + 2 == e:
            self.finalized = old_cur
        if all(b[0:2]) and old_cur + 1 == e:
            self.finalized = old_cur

    def rewards_and_inactivity(self):
        c, e = self.c, self.epoch
        if e == 0:
            return
        leak = self.in_leak()
        prev_core = self.core(e - 1)
        orbit_total, orbit_n, q = self.orbit_stake(e - 1)
        active_incr = (self.stake(prev_core) + orbit_total) // INC
        part_incr = (self.stake([g for g in prev_core if g.online]) + orbit_total) // INC
        all_active = sum(g.count * g.eff for g in self.groups if g.active(e))
        per_incr = INC * c["BASE_REWARD_FACTOR"] // isqrt(all_active)
        denom = c["INACTIVITY_SCORE_BIAS"] * c["INACTIVITY_PENALTY_QUOTIENT_BELLATRIX"]
        src, tgt, head = c["WEIGHTS"]
        for g in self.groups:
            if g.in_core(e - 1):
                weight = 1.0
            elif not g.online and g.active(e - 1) and g.core_from == FAR:
                weight = q  # offline outside: drawn into the orbit with probability q
            else:
                continue
            base = g.eff // INC * per_incr
            # inactivity score
            # expected score for a group drawn with probability ``weight`` (1 in the core)
            if g.online:
                g.score = max(0, g.score - weight)
            else:
                g.score += c["INACTIVITY_SCORE_BIAS"] * weight
            if not leak:
                g.score = max(0, g.score - c["INACTIVITY_SCORE_RECOVERY_RATE"] * weight)
            if g.online:
                if not leak and active_incr:
                    g.bal += sum(base * w * part_incr // (active_incr * c["WEIGHT_DENOMINATOR"]) for w in (src, tgt, head))
            else:
                pen = base * (src + tgt) // c["WEIGHT_DENOMINATOR"]
                pen += int(g.eff * g.score) // denom
                g.bal = max(0, g.bal - int(pen * weight))

    def initiate_exit(self, g, n):
        """Exit ``n`` validators of group ``g``, one at a time through the exit queue."""
        c, e = self.c, self.epoch
        per_epoch = self.churns(e)[0]
        chunks = {}
        for _ in range(n):
            earliest = max(self.earliest_exit_epoch, e + 1 + c["MAX_SEED_LOOKAHEAD"])
            if self.earliest_exit_epoch < earliest:
                to_consume = per_epoch
            else:
                to_consume = self.exit_balance_to_consume
            if g.eff > to_consume:
                extra = (g.eff - to_consume - 1) // per_epoch + 1
                earliest += extra
                to_consume += extra * per_epoch
            self.exit_balance_to_consume = to_consume - g.eff
            self.earliest_exit_epoch = earliest
            chunks[earliest] = chunks.get(earliest, 0) + 1
        items = sorted(chunks.items())
        if n == g.count:
            # the group itself takes the first chunk
            (epoch, k), items = items[0], items[1:]
            for later_epoch, later_k in items:
                self.groups.append(replace(g, count=later_k, exit=later_epoch))
            g.exit, g.count = epoch, k
        else:
            for epoch, k in items:
                self.groups.append(replace(g, count=k, exit=epoch))
            g.count -= n
        return chunks

    def registry(self):
        e, c = self.epoch, self.c
        for g in list(self.groups):
            if g.active(e) and g.exit == FAR and g.eff <= c["EJECTION_BALANCE"]:
                self.initiate_exit(g, g.count)
        # voluntary exits of online core members: the given balance an epoch, largest first
        budget = self.exit_core_online_per_epoch
        if budget:
            for g in sorted(self.core(e), key=lambda g: -g.eff):
                if not g.online or g.exit != FAR or budget <= 0:
                    continue
                n = min(g.count, max(1, budget // g.eff))
                budget -= n * g.eff
                self.initiate_exit(g, n)

    def effective_balances(self):
        c = self.c
        for g in self.groups:
            down, up = INC // 4, INC // 4 * 5
            if g.bal + down < g.eff or g.eff + up < g.bal:
                g.eff = min(g.bal - g.bal % INC, c["MAX_EFFECTIVE_BALANCE_PQ"])

    def update_core(self):
        c, e = self.c, self.epoch
        x = e + 2
        previous = self.core(e + 1)
        staying = [g for g in previous if g.active(x)]
        staying_n = sum(g.count for g in staying)
        departed = self.stake([g for g in previous if not g.active(x)])
        frozen = self.in_leak() and staying_n > 0
        entry_churn = self.churns(e)[3]
        if frozen:
            budget = min(self.carry + departed, c["MAX_EFFECTIVE_BALANCE_PQ"])
            self.carry = budget
            return
        budget = self.carry + entry_churn + departed
        if staying_n == 0 and self.variant in ("rebuild", "rebuild_floor"):
            budget = 2**62
        entrants = sorted(
            [g for g in self.outside(x) if g.exit == FAR],
            key=lambda g: -g.eff,
        )
        free = max(0, c["CORE_SIZE"] - staying_n)
        staying_by_rank = sorted(staying, key=lambda g: g.eff)  # lowest first
        # qualified: entrants for free seats first, then entrants that outrank the lowest
        # staying members one for one, stopping at the first that does not
        qualified = []
        seats = free
        low = [[g, g.count] for g in staying_by_rank]
        li = 0
        for g in entrants:
            n = g.count
            take = min(n, seats)
            if take:
                qualified.append((g, take))
                seats -= take
                n -= take
            stop = False
            while n:
                if li >= len(low) or g.eff <= low[li][0].eff:
                    stop = True
                    break
                k = min(n, low[li][1])
                qualified.append((g, k))
                n -= k
                low[li][1] -= k
                if low[li][1] == 0:
                    li += 1
            if stop:
                break
        if staying_n == 0 and self.variant == "fund_first" and qualified:
            budget = max(budget, qualified[0][0].eff)
        # funded prefix
        accepted = []
        remaining = budget
        carried = 0
        for g, k in qualified:
            fit = min(k, remaining // g.eff) if g.eff else k
            if fit:
                accepted.append((g, fit))
                remaining -= fit * g.eff
            if fit < k:
                carried = remaining
                break
        self.carry = carried if budget < 2**61 else 0
        n_acc = sum(k for _, k in accepted)
        for g, k in accepted:
            new = replace(g, count=k, core_from=x, core_until=FAR, outside_from=0)
            g.count -= k
            self.groups.append(new)
        displaced = max(0, n_acc - free)
        for g in staying_by_rank:
            if displaced == 0:
                break
            k = min(displaced, g.count)
            out = replace(g, count=k, core_from=FAR, core_until=FAR, outside_from=x)
            g.count -= k
            self.groups.append(out)
            displaced -= k
        self.groups = [g for g in self.groups if g.count > 0]

    def compact(self):
        """Merge groups that can no longer be told apart (same effective balance, liveness,
        score and position, no exit), keeping the mean balance."""
        e = self.epoch
        merged, out = {}, []
        for g in self.groups:
            settled = g.exit == FAR and g.core_until == FAR and (
                (g.core_from <= e) or (g.core_from == FAR and g.outside_from <= e)
            )
            if not settled:
                out.append(g)
                continue
            key = (g.eff, g.online, g.score, g.core_from == FAR, g.label)
            if key in merged:
                m = merged[key]
                m.bal = (m.bal * m.count + g.bal * g.count) // (m.count + g.count)
                m.count += g.count
            else:
                merged[key] = g
                if g.core_from != FAR:
                    g.core_from = 0
                else:
                    g.outside_from = 0
                out.append(g)
        self.groups = out

    def step(self):
        self.justification()
        self.rewards_and_inactivity()
        self.registry()
        self.effective_balances()
        self.update_core()
        self.epoch += 1

    def row(self):
        e = self.epoch
        core = self.core(e)
        return dict(
            epoch=e,
            finalized=self.finalized,
            leak=int(self.in_leak()),
            core_size=sum(g.count for g in core),
            core_stake=self.stake(core) / ETH,
            core_online=self.stake([g for g in core if g.online]) / ETH,
            carry=self.carry / ETH,
            entry_churn=self.churns(e)[3] / ETH,
            ws=self.ws_period(e),
        )

    def run(self, epochs, every=1, stop=None):
        rows, events, last = [], [], None
        for _ in range(epochs):
            self.step()
            r = self.row()
            key = (r["core_size"], r["leak"], round(r["carry"]))
            if last is None or key != last:
                events.append(r)
            if r["epoch"] % every == 0:
                rows.append(r)
            last = key
            if stop and stop(r):
                break
            if r["epoch"] % 64 == 0:
                self.compact()
        return rows, events


def G(count, eth, online=True, label=""):
    return Group(count=count, bal=eth * ETH, eff=eth * ETH, online=online, label=label)


def fmt(r):
    return (
        f"epoch {r['epoch']:>6} ({r['epoch']/EPOCHS_PER_DAY:6.1f} d)  fin {r['finalized']:>6}  leak {r['leak']}  "
        f"core {r['core_size']:>5} seats {r['core_stake']:>12,.0f} ETH (online {r['core_online']:>12,.0f})  "
        f"carry {r['carry']:>7,.0f}  entry churn {r['entry_churn']:>6.1f}  ws {r['ws']}"
    )


# ---------------------------------------------------------------- validation against the pyspec runs


def validation_scenarios():
    return {
        "half_offline": (
            lambda: Model(MINIMAL, [G(8, 2048, False, "off"), G(8, 2048)], [G(16, 64)]),
            6000,
        ),
        "two_thirds_offline": (
            lambda: Model(
                MINIMAL,
                [G(8, 2048, False, "off"), G(4, 40, False, "off"), G(4, 2048)],
                [G(2, 8192, label="big"), G(14, 33)],
            ),
            9000,
        ),
        "core_empties": (
            lambda: Model(MINIMAL, [G(16, 32, False, "off")], [G(1, 8192, label="a"), G(15, 33)]),
            7000,
        ),
        "core_empties_twice": (
            lambda: Model(
                MINIMAL,
                [G(15, 32, False, "off"), G(1, 8192, False, "offexit")],
                [G(1, 8192, False, "a"), G(1, 7000, label="b"), G(62, 33)],
            ),
            21000,
        ),
    }


def scenario_hook(name, model):
    """Per-epoch actions of a pyspec scenario that are not just liveness."""
    if name == "two_thirds_offline":
        if model.back_at is None and model.finalized > 0 and model.epoch > 10:
            model.back_at = model.epoch + 50
        if model.back_at is not None and model.epoch == model.back_at:
            for g in model.groups:
                g.online = True
    if name == "core_empties_twice" and model.epoch == 10:
        for g in list(model.groups):
            if g.label == "offexit":
                model.initiate_exit(g, g.count)


def validate():
    for name, (make, epochs) in validation_scenarios().items():
        model = make()
        events, last = [], None
        for _ in range(epochs):
            scenario_hook(name, model)
            model.step()
            r = model.row()
            if (r["core_size"], r["leak"]) != last:
                events.append(r)
                last = (r["core_size"], r["leak"])
        print(f"== {name} (model, minimal constants)")
        for r in events:
            print("  " + fmt(r))


# ---------------------------------------------------------------- mainnet populations
#
# Stylized cores that match the stake, seat count and smallest member of the populations in
# notes/analysis/2026-12-10-accountable-safety-under-rotation.md and
# notes/analysis/2026-12-10-core-entry-and-churn.md; outside groups match the candidate count
# and the expected orbit stake R of the same records. Only the classes are invented.

POPULATIONS = {
    "Hegota forecast": dict(
        core=[(3900, 8192), (1122, 1241), (1122, 283)],  # 33.66M ETH, smallest 283
        outside=[(297000, 32), (1223, 250)],  # 298,223 candidates, R about 67k
    ),
    "plateau": dict(
        core=[(4700, 8192), (722, 1100), (722, 794)],  # 39.87M ETH, smallest 794
        outside=[(90000, 38), (1540, 190)],  # 91,540 candidates, R about 83k
    ),
    "today's credentials": dict(
        core=[(4024, 2048), (2120, 1891)],  # 12.25M ETH, smallest 1,891
        outside=[(700000, 32), (14399, 620)],  # 714,399 candidates, R about 90k
    ),
}


def build(pop, p_offline, big_outside=0, big_outside_offline=0, all_count=False, exit_rate=0, variant="spec"):
    """
    ``p_offline`` of each core class goes offline at epoch 0. ``big_outside`` validators of
    8,192 ETH wait outside the core (e.g. targets of consolidations that completed during the
    leak), of which ``big_outside_offline`` are offline. ``all_count`` makes every validator
    count for justification, as before pq-orbit (a counterfactual, not the spec).
    """
    core, outside = [], []
    for n, eth in POPULATIONS[pop]["core"]:
        off = round(n * p_offline)
        if off:
            core.append(G(off, eth, False, "off"))
        if n - off:
            core.append(G(n - off, eth, True, "on"))
    for n, eth in POPULATIONS[pop]["outside"]:
        outside.append(G(n, eth, True, "out"))
    # ties at 8,192 ETH are broken by group order here: the offline ones rank first
    if big_outside_offline:
        outside.append(G(big_outside_offline, 8192, False, "bigoff"))
    if big_outside - big_outside_offline:
        outside.append(G(big_outside - big_outside_offline, 8192, True, "big"))
    cfg = dict(MAINNET)
    if all_count:
        core, outside = core + outside, []
        cfg.update(CORE_SIZE=10**9, ORBIT_SIZE=0)
    return Model(cfg, core, outside, exit_core_online_per_epoch=exit_rate, variant=variant)


def until_finality(model, limit=40000):
    for _ in range(limit):
        model.step()
        if model.epoch > 10 and not model.in_leak():
            return model.epoch
        if model.epoch % 64 == 0:
            model.compact()
    return None


def days(epochs):
    return "never" if epochs is None else f"{epochs / EPOCHS_PER_DAY:.1f}"


def table_partial():
    print("\n## A. Part of the core offline from epoch 0, nobody exits voluntarily")
    print("population | offline share of core | days to finality | core seats / stake at return | departed seats | WS period at return (start) | days, if every validator counted (counterfactual)")
    for pop in POPULATIONS:
        for p in (0.34, 0.40, 0.50, 0.60, 0.75, 0.90, 0.99):
            m = build(pop, p)
            e = until_finality(m, 30000)
            r = m.row()
            ejected = 6144 - r["core_size"]
            cf = build(pop, p, all_count=True)
            ecf = until_finality(cf, 30000) if p > 0 else 0
            # the counterfactual finalizes from the start if offline stake is under a third
            ws0 = build(pop, p).ws_period(0)
            print(f"{pop} | {p:.2f} | {days(e)} | {r['core_size']} / {r['core_stake']/1e6:.2f}M (online {r['core_online']/1e6:.2f}M) | {ejected} | {r['ws']} ({ws0}) | {days(ecf) if ecf and ecf > 12 else 'no leak'}")


def table_exits():
    print("\n## B. Half the core offline, and online core members exit at the full exit churn")
    for pop in POPULATIONS:
        for rate_label, rate in (("none", 0), ("full exit churn", None)):
            m = build(pop, 0.5)
            if rate is None:
                m.exit_core_online_per_epoch = m.churns(0)[0]
            e = until_finality(m, 40000)
            r = m.row()
            print(f"{pop} | exits: {rate_label} | days to finality {days(e)} | core {r['core_size']} seats, {r['core_stake']/1e6:.2f}M ETH, online {r['core_online']/1e6:.2f}M")


def table_empty(pop, big_outside, big_off, horizon_days=730, variant="spec", extra_outside=()):
    m = build(pop, 1.0, big_outside=big_outside, big_outside_offline=big_off, variant=variant)
    for n, eth in extra_outside:
        m.groups.append(G(n, eth, True, f"extra{eth}"))
    first_eject = restart = fin = None
    phantom = []
    samples = []
    seats_after = []
    for _ in range(horizon_days * EPOCHS_PER_DAY):
        m.step()
        e = m.epoch
        core = m.core(e)
        n = sum(g.count for g in core)
        if first_eject is None and any(g.exit != FAR for g in m.groups if g.label == "off"):
            first_eject = e
        original = any(g.label == "off" for g in core)
        if restart is None and not original:
            restart = (e, n, m.stake(core) / ETH, sorted({g.label for g in core}))
        if restart is not None:
            if n == 0 and m.justified >= e - 2:
                phantom.append(e)
            if fin is None and not m.in_leak():
                fin = e
            if not seats_after or seats_after[-1][1] != n:
                seats_after.append((e, n))
        if fin is not None:
            for d in (30, 90, 180, 365, 730):
                if e == fin + d * EPOCHS_PER_DAY:
                    samples.append((d, n, m.stake(core) / ETH, m.ws_period(e)))
        if e % 64 == 0:
            m.compact()
    extra = f", plus online outside {list(extra_outside)}" if extra_outside else ""
    print(f"[{variant}] {pop}, {big_outside} waiting 8,192-ETH validators outside ({big_off} offline, ranked first){extra}: "
          f"first ejection day {days(first_eject)}, last original member gone at day {days(restart[0]) if restart else 'never'}, "
          f"core then {restart[1] if restart else 0} seats / {restart[2] if restart else 0:,.0f} ETH {restart[3] if restart else ''}, "
          f"finality back day {days(fin)}")
    if phantom:
        print(f"    epochs with an empty core and a recent justified checkpoint: {len(phantom)}, from day {days(phantom[0])} to day {days(phantom[-1])}")
    print("    core seat count changes after that (day, seats):", [(round(e / EPOCHS_PER_DAY, 1), n) for e, n in seats_after[:12]])
    for d, n, st, ws in samples:
        print(f"    {d:>3} days after finality: {n} seats, {st:,.0f} ETH, WS period {ws} epochs")


def table_recovery():
    print("\n## D. Recovery: offline members return when finality returns")
    for pop in POPULATIONS:
        for p in (0.75, 0.90, 0.99):
            m = build(pop, p, big_outside=50)
            e0 = until_finality(m, 40000)
            for g in m.groups:
                g.online = True
            r0 = m.row()
            freed = 6144 - r0["core_size"]
            refill = None
            stake = {}
            for _ in range(365 * EPOCHS_PER_DAY):
                m.step()
                r = m.row()
                if refill is None and r["core_size"] == 6144:
                    refill = m.epoch - e0
                for d in (30, 180, 365):
                    if m.epoch == e0 + d * EPOCHS_PER_DAY:
                        stake[d] = r["core_stake"]
                if m.epoch % 64 == 0:
                    m.compact()
            print(f"{pop} | p={p} | finality day {days(e0)} | seats freed {freed} | refilled after {days(refill)} days | core stake at return {r0['core_stake']/1e6:.2f}M, +30d {stake.get(30,0)/1e6:.2f}M, +180d {stake.get(180,0)/1e6:.2f}M, +365d {stake.get(365,0)/1e6:.2f}M")


def mainnet():
    table_partial()
    table_exits()
    print("\n## C. The whole core offline from epoch 0")
    for pop in POPULATIONS:
        table_empty(pop, big_outside=50, big_off=0)
    print("\n## C2. As C, but the one 8,192-ETH validator outside is offline, and the next largest is an online 7,000 ETH")
    for pop in POPULATIONS:
        table_empty(pop, big_outside=1, big_off=1, horizon_days=365, extra_outside=[(1, 7000)])
    table_recovery()
    print("\n## E. Proposals for an emptied core (Hegota forecast, as C)")
    for variant in ("floor", "all_stake", "rebuild", "rebuild_floor"):
        table_empty("Hegota forecast", 50, 0, horizon_days=430, variant=variant)
    print("\n## E2. fund_first, as C2 (Hegota forecast)")
    table_empty("Hegota forecast", 1, 1, horizon_days=365, variant="fund_first", extra_outside=[(1, 7000)])


def compare(name, csv_path):
    """
    Run the model for a pyspec scenario and compare it, epoch by epoch, with the CSV that
    leak_spec_runs.py wrote for the same scenario.
    """
    import csv

    spec_rows = {int(r["epoch"]): r for r in csv.DictReader(open(csv_path))}
    make, epochs = validation_scenarios()[name]
    model = make()
    worst = dict(core_size=0, core_stake=0.0, carry=0.0, finalized=0, leak=0)
    checked = 0
    model_changes, last = [], None
    for _ in range(max(spec_rows)):
        scenario_hook(name, model)
        model.step()
        r = model.row()
        if (r["core_size"], r["leak"]) != last:
            model_changes.append((r["epoch"], r["core_size"], r["leak"]))
            last = (r["core_size"], r["leak"])
        s = spec_rows.get(r["epoch"])
        if s is None:
            continue
        checked += 1
        diffs = dict(
            core_size=abs(r["core_size"] - int(s["core_size"])),
            core_stake=abs(r["core_stake"] - float(s["core_stake_eth"])),
            carry=abs(r["carry"] - float(s["core_entry_balance_eth"])),
            finalized=abs(r["finalized"] - int(s["finalized"])),
            leak=abs(r["leak"] - int(s["leak"])),
        )
        for k, v in diffs.items():
            worst[k] = max(worst[k], v)
    print(f"{name}: {checked} epochs compared with the pyspec run; largest differences: "
          + ", ".join(f"{k} {v:g}" for k, v in worst.items()))
    spec_changes, last = [], None
    for epoch in sorted(spec_rows):
        key = (int(spec_rows[epoch]["core_size"]), int(spec_rows[epoch]["leak"]))
        if key != last:
            spec_changes.append((epoch,) + key)
            last = key
    print("  (epoch, core size, leak) where either changes")
    print("  pyspec:", spec_changes[:40])
    print("  model: ", model_changes[:40])


def crosscheck_22():
    """
    Leak epochs until two thirds of the core is online again, against model.py of
    notes/analysis/2026-12-11-leak-core-and-orbit/ (task #22), for a uniform 8,192-ETH core at
    42.58M ETH active. This model counts from genesis: the leak starts at the end of epoch 6, and
    justification reads the previous epoch, so finality returns 2 epochs after the leak has done
    its work; both are subtracted.
    """
    import os

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-12-11-leak-core-and-orbit"))
    import model as m22

    brpi = m22.base_reward_per_increment(42_580_000 * ETH)
    print("offline share | #22 restoration_epochs | this model, leak epochs to justification")
    for x in (0.34, 0.40, 0.50, 0.60, 0.75, 0.90):
        off = round(6144 * x)
        outside_eth = 42_580_000 - 6144 * 8192
        mine = Model(MAINNET, [G(off, 8192, False, "off"), G(6144 - off, 8192)], [G(outside_eth // 32, 32)])
        while not (mine.epoch > 10 and mine.justified >= mine.epoch - 2):
            mine.step()
        print(f"{x:.2f} | {m22.restoration_epochs(off / 6144, 8192, brpi, 12000)} | {mine.epoch - 6 - 2}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "mainnet"
    if what == "crosscheck":
        crosscheck_22()
    elif what == "compare":
        compare(sys.argv[2], sys.argv[3])
    else:
        {"validate": validate, "mainnet": lambda: mainnet()}[what]()
