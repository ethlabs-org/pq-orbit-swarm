# Scripts for 2026-12-11-core-orbit-incentive-gaps

The spec runs need a pyspec built from ethlabs-org/consensus-specs at
`2aef45d3df72e8731ab5ae826485d18d6bd78667` (`make build`, uv 0.13.4 or later). Run them from this folder with that
checkout's virtualenv python, for example `<consensus-specs>/.venv/bin/python rewards_epoch.py`. XMSS is switched off
(`xmss.xmss_active = False`): signatures are not what is measured.

| Script | Kind | What it does | Output | Time (4 cores) |
| --- | --- | --- | --- | --- |
| `state_builder.py` | helper | Builds mainnet-stake states (6,144 core validators, a 2,048 orbit, 8,192-ETH fillers for the rest of the stake, `orbit_candidate_count` set to the population's C) | - | - |
| `rewards_epoch.py` | spec run | One epoch of `process_rewards_and_penalties` per population and participation level | `rewards_epoch.csv` | 40 s |
| `proposer_reward.py` | spec run | `process_attestation` for one slot's committees (proposer reward), and `get_beacon_proposer_indices` over 25,600 slots | `proposer_reward.csv` | 20 min |
| `redraw_run.py` | spec run | 3,000 epochs of `process_slots` with the orbit redrawn by the spec (minimal preset, CORE_SIZE 16, ORBIT_SIZE 8) | `redraw_run.csv` | 4 min |
| `randao_orbit_check.py` | spec run | `process_attesting_set_update` under two RANDAO mixes differing by a random 32-byte value, standing in for the last block's reveal, 300 epochs | `randao_orbit_check.csv` | 1 min |
| `proposer_bias.py` | model | Exact selection probabilities of the proposer walk (shuffled order, no repeats), for `proposer_reward.py`'s registry and at mainnet size. Needs numpy only | `proposer_bias.csv` | 1 s |
| `fetch_mev.py` | data | MEV-Boost payments from the ultra sound relay's public data API, slots 15,628,000 to 15,843,999 | `mev_payments.csv.gz` | 15 min |
| `yield_model.py` | model | Yearly yield per ETH and its spread; the value of choosing between two orbit draws. Needs numpy only (`uv run --no-project --with numpy python3 yield_model.py`) | `yield_model.csv`, `randao_orbit.csv` | 5 s |

`state_builder.use_token_cache_keys` changes when the pyspec reuses memoized values, not what it computes: its caches
key on a hash of the whole registry, which makes one epoch on ~9,400 validators take hours.
