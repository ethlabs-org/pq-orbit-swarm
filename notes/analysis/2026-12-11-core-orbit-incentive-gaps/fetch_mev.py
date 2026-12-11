"""Fetch MEV-Boost proposer payments from the ultra sound relay's public data API.

Writes mev_payments.csv.gz: the payment of every block the relay delivered in slots
[START_SLOT, END_SLOT], in Gwei, sorted (slots dropped to keep the file under 1 MB). Rerun: python3 fetch_mev.py START_SLOT END_SLOT
"""
import gzip, json, sys, time, urllib.request

URL = "https://relay.ultrasound.money/relay/v1/data/bidtraces/proposer_payload_delivered?limit=200&cursor={}"

def main(start: int, end: int) -> None:
    rows, cursor = {}, end
    while cursor >= start:
        for attempt in range(5):
            try:
                with urllib.request.urlopen(URL.format(cursor), timeout=60) as r:
                    batch = json.load(r)
                break
            except Exception as e:  # retry transient errors
                time.sleep(2 + 3 * attempt)
        else:
            raise SystemExit(f"failed at cursor {cursor}")
        if not batch:
            break
        for b in batch:
            s = int(b["slot"])
            if start <= s <= end:
                rows[s] = int(b["value"]) // 10**9
        cursor = min(int(b["slot"]) for b in batch) - 1
        time.sleep(0.2)
    with gzip.open("mev_payments.csv.gz", "wt") as f:
        f.write("value_gwei_sorted\n")
        f.write("".join(f"{v}\n" for v in sorted(rows.values())))
    print(len(rows), "blocks", min(rows), max(rows))

if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
