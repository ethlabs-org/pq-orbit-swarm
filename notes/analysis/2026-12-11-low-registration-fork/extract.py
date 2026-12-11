"""
Turn a mainnet validator dump from a public beacon API into the small files this
record's model reads. Standard library only.

    curl --compressed -o validators.json \
        https://ethereum-beacon-api.publicnode.com/eth/v1/beacon/states/finalized/validators
    python3 extract.py validators.json

The record's snapshot is the finalized state at slot 15,844,256 (epoch 495,133,
2026-12-11), fetched that day from the public endpoint above. Public endpoints
serve only recent states; to rebuild exactly this snapshot, query an archive
beacon node for state 15844256 instead of `finalized`.

Entity labels (an "entity" is what the model counts in Nakamoto coefficients):
- Every execution withdrawal address is one entity, unless a label below joins it
  to others. 0x00 validators (no address) are one entity, "bls-credentials".
- Dune Spellbook's public label lists, pinned at duneanalytics/spellbook@
  6491e4c45760adbe1b9203043a47843e68132445: staking_ethereum_entities_
  withdrawal_credentials.sql and staking_ethereum_entities_depositor_addresses.sql
  (a depositor address that is also a withdrawal address takes its label).
- Lido's withdrawal vault, 0xb9d7934878b5fb9610b3fe8a5e441e8fad7e293f (Lido's
  published deployed-contracts list), labelled "Lido".

Outputs (each well under 1 MB):
- validators.csv.gz: one row per validator that is active at the snapshot
  (active_ongoing or active_exiting), in index order:
  index_gap, effective_balance_eth, skim (1 if balance > max effective balance),
  prefix (0, 1, 2), exiting (0/1), entity_id
  index_gap is the index difference to the previous row; the total record count
  (exited and withdrawn validators included, which the withdrawal sweep scans) is in
  meta.json.
- entities.csv.gz: entity_id, key (withdrawal address or bls-credentials), label.
- meta.json: slot, epoch, record count, exit queue tail.
"""

import csv
import gzip
import json
import re
import sys
import urllib.request

SPELLBOOK = "6491e4c45760adbe1b9203043a47843e68132445"
LABEL_FILES = [
    "staking_ethereum_entities_withdrawal_credentials.sql",
    "staking_ethereum_entities_depositor_addresses.sql",
]
LIDO_VAULT = "b9d7934878b5fb9610b3fe8a5e441e8fad7e293f"
ETH = 10**9


def spellbook_labels():
    labels = {}
    base = (
        f"https://raw.githubusercontent.com/duneanalytics/spellbook/{SPELLBOOK}/"
        "dbt_subprojects/hourly_spellbook/models/_sector/staking/ethereum/entities/"
    )
    for name in LABEL_FILES:
        text = urllib.request.urlopen(base + name).read().decode()
        for match in re.finditer(r"\(\s*0x([0-9a-fA-F]+)\s*,\s*'([^']*)'", text):
            labels.setdefault(match.group(1).lower()[-40:], match.group(2))
    labels[LIDO_VAULT] = "Lido"
    return labels


def main(path):
    data = json.load(open(path))["data"]
    labels = spellbook_labels()
    entity_ids = {}
    entities = []

    def entity_of(key):
        name = labels.get(key, key)
        if name not in entity_ids:
            entity_ids[name] = len(entities)
            entities.append((len(entities), key, labels.get(key, "")))
        return entity_ids[name]

    rows = []
    previous = -1
    exit_tail = 0
    epoch = None
    for item in data:
        status = item["status"]
        if status not in ("active_ongoing", "active_exiting"):
            continue
        v = item["validator"]
        index = int(item["index"])
        eff = int(v["effective_balance"]) // ETH
        prefix = int(v["withdrawal_credentials"][2:4], 16)
        if prefix == 0:
            key = "bls-credentials"
            max_eff = 32
        else:
            key = v["withdrawal_credentials"][26:].lower()
            max_eff = 32 if prefix == 1 else 2048
        skim = int(int(item["balance"]) > max_eff * ETH and eff == max_eff)
        exiting = int(status == "active_exiting")
        if exiting:
            exit_tail = max(exit_tail, int(v["exit_epoch"]))
        rows.append((index - previous, eff, skim, prefix, exiting, entity_of(key)))
        previous = index

    with gzip.open("validators.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["index_gap", "effective_balance_eth", "skim", "prefix", "exiting", "entity_id"])
        w.writerows(rows)
    with gzip.open("entities.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["entity_id", "key", "label"])
        w.writerows(entities)
    return len(data), exit_tail


if __name__ == "__main__":
    # The slot of the dumped state: read it from /eth/v1/beacon/headers/finalized
    # before and after the dump, and keep the dump only if they agree.
    slot = int(sys.argv[2]) if len(sys.argv) > 2 else 15_844_256
    count, exit_tail = main(sys.argv[1])
    meta = {"slot": slot, "epoch": slot // 32, "records": count, "exit_queue_tail_epoch": exit_tail}
    json.dump(meta, open("meta.json", "w"), indent=1)
    print(json.dumps(meta))
