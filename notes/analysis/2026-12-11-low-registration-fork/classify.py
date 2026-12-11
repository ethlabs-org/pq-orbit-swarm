"""
Classify each withdrawal address of the snapshot by the code it holds, with
eth_getCode from a public execution RPC. Standard library only.

    python3 classify.py [rpc-url] [block-number-or-latest]

Reads entities.csv.gz, writes code_classes.csv.gz: entity_id, class, family,
where class is
  eoa      no code
  7702     an EIP-7702 delegation (code 0xef0100 + address)
  safe     a Safe proxy (runtime code that reads its singleton, selector a619486e)
  contract any other code
and family is the first 8 hex digits of sha256 of the code (empty for eoa), so
proxies with identical runtime code (EigenPods, Rocket Pool minipools, vaults of
one factory) share a family. Two families were named by one eth_call each on
2026-12-11: dd0443e7 answers podOwner() (EigenPods; 0xd944cf00... returned its
owner) and 70552a05 answers getNodeAddress() (Rocket Pool minipools;
0x23a64e36... returned its node). Labelled entities that join several addresses are
classed by their first address. bls-credentials is class "bls".
The record's run used the public endpoints in RPCS at "latest" on 2026-12-11
(blocks near 26,603,600; public endpoints serve no older state), so a rerun may
class a few addresses differently.
"""

import csv
import gzip
import hashlib
import json
import sys
import time
import urllib.request

RPCS = [sys.argv[1]] if len(sys.argv) > 1 else [
    "https://eth-mainnet.public.blastapi.io",
    "https://rpc.mevblocker.io",
    "https://1rpc.io/eth",
]
BLOCK = sys.argv[2] if len(sys.argv) > 2 else "latest"
BATCH = 50


def get_codes(addresses):
    body = json.dumps(
        [
            {"jsonrpc": "2.0", "id": i, "method": "eth_getCode", "params": ["0x" + a, BLOCK]}
            for i, a in enumerate(addresses)
        ]
    ).encode()
    for attempt in range(12):
        rpc = RPCS[attempt % len(RPCS)]
        try:
            req = urllib.request.Request(
                rpc, body, {"content-type": "application/json", "user-agent": "curl/8"}
            )
            out = json.loads(urllib.request.urlopen(req, timeout=60).read())
            by_id = {item["id"]: item["result"] for item in out}
            time.sleep(0.1)
            return [by_id[i] for i in range(len(addresses))]
        except Exception:
            time.sleep(1 + attempt)
    raise RuntimeError("RPC failed")


def classify(code):
    code = code[2:].lower()
    if not code:
        return "eoa", ""
    family = hashlib.sha256(bytes.fromhex(code)).hexdigest()[:8]
    if code.startswith("ef0100") and len(code) == 46:
        return "7702", family
    if "a619486e" in code and len(code) < 400:
        return "safe", family
    return "contract", family


def main():
    rows = list(csv.DictReader(gzip.open("entities.csv.gz", "rt")))
    keys = [r["key"] for r in rows if r["key"] != "bls-credentials"]
    codes = {}
    for start in range(0, len(keys), BATCH):
        chunk = keys[start : start + BATCH]
        for key, code in zip(chunk, get_codes(chunk)):
            codes[key] = code
    with gzip.open("code_classes.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["entity_id", "class", "family"])
        for r in rows:
            if r["key"] == "bls-credentials":
                w.writerow([r["entity_id"], "bls", ""])
            else:
                w.writerow([r["entity_id"], *classify(codes[r["key"]])])


if __name__ == "__main__":
    main()
