"""
Mainnet-size figures for the record: model.py (checked against the pyspec by
spec_runs.py) applied to the snapshot that extract.py and classify.py wrote.
Standard library only; about 20 minutes on one core.

    python3 mainnet.py > mainnet_output.txt

Today's stake is the effective balance of the snapshot's active, non-exiting
validators (0x00 included, which can never register). Shares of registration
are of that stake.
"""

import csv
import gzip
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
P = model.MAINNET
SHARES = (0.3, 0.5, 0.7)
ORDERS = ("large", "small", "consolidated", "random")
RANDOM_SEEDS = range(1, 21)
SCAN = [x / 100 for x in range(10, 100, 2)]
REFERENCE_SAFETY = 4.08e6  # a third of the core at today's credentials, design-overview
# Code families (classify.py), each identified by one eth_call on 2026-12-11:
# podOwner() answers on dd0443e7 (EigenPods), getNodeAddress() on 70552a05
# (Rocket Pool minipools)
EIGENPOD = "dd0443e7"
ROCKETPOOL = "70552a05"
WALLETS = {"eoa", "7702", "safe"}


def load():
    meta = json.load(open(os.path.join(HERE, "meta.json")))
    entities = {}
    for r in csv.DictReader(gzip.open(os.path.join(HERE, "entities.csv.gz"), "rt")):
        entities[int(r["entity_id"])] = r["label"] or ("0x" + r["key"][:8] if r["key"] != "bls-credentials" else r["key"])
    classes = {}
    path = os.path.join(HERE, "code_classes.csv.gz")
    if os.path.exists(path):
        for r in csv.DictReader(gzip.open(path, "rt")):
            classes[int(r["entity_id"])] = (r["class"], r["family"])
    validators = []
    pos = -1
    for r in csv.DictReader(gzip.open(os.path.join(HERE, "validators.csv.gz"), "rt")):
        pos += int(r["index_gap"])
        validators.append(
            dict(
                pos=pos,
                eff=int(r["effective_balance_eth"]),
                skim=int(r["skim"]),
                prefix=int(r["prefix"]),
                exiting=int(r["exiting"]),
                entity=int(r["entity_id"]),
            )
        )
    return meta, entities, classes, validators


def fmt_m(x):
    return f"{x / 1e6:.2f}M"


def days(epochs):
    return epochs / model.EPOCHS_PER_DAY


def run(validators, registered, merge, seed=0, record_count=None, remap=False):
    merges = model.merges_for(validators, registered) if merge else {}
    out = model.fork(validators, registered, P, merges, seed=seed, record_count=record_count)
    if merge and remap:
        # The merge-source PTC remap trial: a source's seats go to its target
        by_pos = {v["pos"]: v for v in validators}
        heze = sum(v["eff"] for v in validators)
        present = sum(by_pos[x]["eff"] for x in registered)
        q = present / heze
        out["ptc_present_share_remap"] = q
        out["ptc_below_majority_remap"] = model.binom_cdf_below(32, q, 17)
    return out


def row(name, today, entities, o):
    n13, n12, n23 = o["nakamoto"]
    slots = 2 * P["SLOTS_PER_EPOCH"]
    per = o["ptc_below_majority_per_slot"]
    return (
        f"| {name} | {o['registered_stake'] / today:.1%} | {o['registered_validators']:,} | {o['core_size']:,} | "
        f"{o['core_cut']:,} | {fmt_m(o['core_stake'])} | {o['core_share_of_registered']:.0%} | "
        f"{fmt_m(o['accountable_safety'])} | {n13} / {n12} / {n23} | {entities.get(o['largest_entity'], '-')} "
        f"{o['largest_entity_core_share']:.0%} | {o['orbit_candidates']:,} | {o['orbit_size']:,} | "
        f"{o['draw_interval_epochs']:.0f} ({days(o['draw_interval_epochs']):.2f} d) | {fmt_m(o['attesting_stake'])} | "
        f"{o['churn']['exit']} / {o['churn']['consolidation']} / {o['churn']['core_entry']} | "
        f"{o['ptc_present_share']:.0%} | {per:.2g} | {per * slots:.2g} | {1 - (1 - per) ** slots:.2g} |"
    )


HEADER = (
    "| Scenario | Registered | Validators | Core | Cut (ETH) | Core stake | Core / registered | A third of the core | "
    "Nakamoto 1/3 / 1/2 / 2/3 | Largest in core | Orbit candidates | Orbit | Drawn every (epochs) | "
    "Attesting stake T | Exit / consolidation / core-entry churn (ETH/epoch) | PTC seats able to vote (F, F+1) | "
    "P(slot < 17 of 32) | Expected such slots in F, F+1 | P(at least one) |\n"
    "|" + "---|" * 19
)


def main():
    meta, entities, classes, validators = load()
    record_count = meta["records"]
    today = sum(v["eff"] for v in validators if not v["exiting"])
    eligible = sum(v["eff"] for v in validators if not v["exiting"] and v["prefix"] != 0)
    exiting = [v for v in validators if v["exiting"]]
    print(f"Snapshot: slot {meta['slot']}, epoch {meta['epoch']}, {meta['records']:,} records")
    print(f"Active, not exiting: {sum(1 for v in validators if not v['exiting']):,} validators, {today:,} ETH")
    print(f"  of which 0x00 (cannot register): {today - eligible:,} ETH")
    print(f"Exiting: {len(exiting):,} validators, {sum(v['eff'] for v in exiting):,} ETH; "
          f"exit queue tail epoch {meta['exit_queue_tail_epoch']} = {days(meta['exit_queue_tail_epoch'] - meta['epoch']):.1f} days")
    by_prefix = {}
    for v in validators:
        if not v["exiting"]:
            by_prefix.setdefault(v["prefix"], [0, 0])
            by_prefix[v["prefix"]][0] += 1
            by_prefix[v["prefix"]][1] += v["eff"]
    print("By prefix:", {k: (n, fmt_m(s)) for k, (n, s) in sorted(by_prefix.items())})
    ent_stake = {}
    for v in validators:
        if not v["exiting"]:
            ent_stake[v["entity"]] = ent_stake.get(v["entity"], 0) + v["eff"]
    print("Largest entities:", [(entities[e], fmt_m(s)) for e, s in sorted(ent_stake.items(), key=lambda kv: -kv[1])[:10]])
    print()

    full = model.fork(validators, {v["pos"] for v in validators if v["prefix"] != 0 and not v["exiting"]}, P,
                      record_count=record_count)
    brpi_full = full["brpi"]

    # ------------------------------------------------------------ 1-3: per scenario
    print("## Scenarios (no key merge at the fork)\n")
    print(HEADER)
    everyone = {v["pos"] for v in validators if v["prefix"] != 0 and not v["exiting"]}
    print(row("Everyone who can", today, entities, full))
    lido = [e for e, name in entities.items() if name == "Lido"]
    no_lido = {v["pos"] for v in validators if v["pos"] in everyone and v["entity"] not in lido}
    print(row("Everyone but Lido's vault", today, entities, model.fork(validators, no_lido, P)))
    results = {}
    for order in ORDERS:
        seeds = RANDOM_SEEDS if order == "random" else [0]
        for share in SHARES:
            for seed in seeds:
                units = model.registration_order(validators, order, seed)
                reg = model.register_until(validators, units, share, today)
                o = model.fork(validators, reg, P, record_count=record_count if seed in (0, 1) else None)
                results[(order, share, seed)] = (reg, o)
                if seed in (0, 1):
                    print(row(f"{order} first, {share:.0%}" if order != "random" else f"random order (seed 1), {share:.0%}",
                              today, entities, o))
    class_sets = {}
    if classes:
        for label, ok in (
            ("Wallets only (EOAs, Safes, 7702)", lambda c, f: c in WALLETS),
            ("Wallets and EigenPods", lambda c, f: c in WALLETS or f == EIGENPOD),
            ("Wallets, EigenPods and Rocket Pool", lambda c, f: c in WALLETS or f in (EIGENPOD, ROCKETPOOL)),
        ):
            reg = {v["pos"] for v in validators if v["pos"] in everyone and ok(*classes[v["entity"]])}
            class_sets[label] = reg
            o = model.fork(validators, reg, P, record_count=record_count)
            results[(label, None, 0)] = (reg, o)
            print(row(label, today, entities, o))
    print()

    print("Random order over 20 seeds: median (min-max)\n")
    print("| Share | Largest entity's core share | Nakamoto at 1/3 | Seeds where one entity holds a third | Core stake |")
    print("|---|---|---|---|---|")
    for share in SHARES:
        outs = [results[("random", share, s)][1] for s in RANDOM_SEEDS]
        ls = sorted(o["largest_entity_core_share"] for o in outs)
        nk = sorted(o["nakamoto"][0] for o in outs)
        cs = sorted(o["core_stake"] for o in outs)
        third = sum(1 for o in outs if o["largest_entity_core_share"] > 1 / 3)
        print(f"| {share:.0%} | {ls[10]:.0%} ({ls[0]:.0%}-{ls[-1]:.0%}) | {nk[10]} ({nk[0]}-{nk[-1]}) | {third} of 20 | "
              f"{fmt_m(cs[10])} ({fmt_m(cs[0])}-{fmt_m(cs[-1])}) |")
    print()

    # ------------------------------------------------------------ with key merge
    print("## Scenarios with key merge at the fork (every registered entity with a 0x02 validator packs into 8,192)\n")
    print(HEADER.replace("| P(at least one) |", "| P(at least one) | PTC able to vote with the remap trial | P(slot < 17), remap |")
          + "---|---|")
    for order in ORDERS:
        seed = 1 if order == "random" else 0
        for share in SHARES:
            reg, _ = results[(order, share, seed)]
            o = run(validators, reg, True, seed=seed, remap=True)
            print(row(f"{order} first, {share:.0%}, merged" if order != "random" else f"random (seed 1), {share:.0%}, merged",
                      today, entities, o) + f" {o['ptc_present_share_remap']:.0%} | {o['ptc_below_majority_remap']:.2g} |")
    for label, reg in class_sets.items():
        o = run(validators, reg, True, remap=True)
        print(row(label + ", merged", today, entities, o)
              + f" {o['ptc_present_share_remap']:.0%} | {o['ptc_below_majority_remap']:.2g} |")
    o = run(validators, everyone, True, remap=True)
    print(row("Everyone who can, merged", today, entities, o) + f" {o['ptc_present_share_remap']:.0%} | {o['ptc_below_majority_remap']:.2g} |")
    print()

    # ------------------------------------------------------------ 4: issuance
    print("## Issuance and pay (consensus layer, full participation)\n")
    print("| Registered | Active stake S | Base reward per increment (Gwei/epoch) | Yield per ETH | x full registration | Issuance a year |")
    print("|---|---|---|---|---|---|")
    for share in (*SHARES, eligible / today):
        s = int(share * today)
        brpi = model.base_reward_per_increment(s, P)
        apr = brpi * model.EPOCHS_PER_YEAR / model.GWEI
        print(f"| {share:.1%} | {fmt_m(s)} | {brpi} | {apr:.2%} | {brpi / brpi_full:.2f} | {apr * s / 1e3:,.0f}k ETH |")
    print()

    # ------------------------------------------------------------ 5: exits and the sweep
    print("## Exits at the fork and the withdrawal sweep\n")
    pass_today = model.sweep_payloads(sorted(v["pos"] for v in validators if v["skim"]), record_count, P)
    print(f"Sweep pass today (snapshot skims): {pass_today:,} payloads = {pass_today / 7200:.1f} days")
    print("| Scenario | Exited at F (ETH) | of which 0x00, locked | Validators withdrawn in full at F + 72.8 d | "
          "Sweep pass before (days) | Pass that withdraws them (days) | Re-entry of the exited stake at the activation churn (days) |")
    print("|---|---|---|---|---|---|---|")
    for order in ORDERS:
        seed = 1 if order == "random" else 0
        for share in SHARES:
            _, o = results[(order, share, seed)]
            act = o["churn"]["activation"]
            print(f"| {order} first, {share:.0%} | {fmt_m(o['unregistered_stake'])} | {fmt_m(o['bls_locked_stake'])} | "
                  f"{len(o['unregistered_exec']):,} | {o['sweep_payloads_baseline'] / 7200:.1f} | "
                  f"{o['sweep_payloads_release'] / 7200:.1f} | {o['unregistered_stake'] / act / model.EPOCHS_PER_DAY:,.0f} |")
    for label in class_sets:
        _, o = results[(label, None, 0)]
        act = o["churn"]["activation"]
        print(f"| {label} | {fmt_m(o['unregistered_stake'])} | {fmt_m(o['bls_locked_stake'])} | "
              f"{len(o['unregistered_exec']):,} | {o['sweep_payloads_baseline'] / 7200:.1f} | "
              f"{o['sweep_payloads_release'] / 7200:.1f} | {o['unregistered_stake'] / act / model.EPOCHS_PER_DAY:,.0f} |")
    print()

    # ------------------------------------------------------------ 6: thresholds
    print("## Scan over registration (no merge): goals met at each share\n")
    print("Goals: G1 no entity holds a third of the core; G2 no entity holds two thirds; "
          f"G3 a third of the core >= {fmt_m(REFERENCE_SAFETY)} ETH; G4 under one expected slot of F and F+1 "
          "without 17 PTC voters.\n")
    print("| Order | Share | Largest in core | A third of the core | Expected PTC slots | G1 | G2 | G3 | G4 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for order in ORDERS:
        units = model.registration_order(validators, order, 1 if order == "random" else 0)
        for share in SCAN:
            reg = model.register_until(validators, units, share, today)
            o = model.fork(validators, reg, P)
            exp_slots = o["ptc_below_majority_per_slot"] * 64
            g = [
                o["largest_entity_core_share"] <= 1 / 3,
                o["largest_entity_core_share"] < 2 / 3,
                o["accountable_safety"] >= REFERENCE_SAFETY,
                exp_slots < 1,
            ]
            print(f"| {order} | {share:.0%} | {entities.get(o['largest_entity'], '-')} {o['largest_entity_core_share']:.0%} | "
                  f"{fmt_m(o['accountable_safety'])} | {exp_slots:.2g} | " + " | ".join("yes" if x else "no" for x in g) + " |")


if __name__ == "__main__":
    main()
