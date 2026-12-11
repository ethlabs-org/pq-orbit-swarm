"""
Accountable safety and weak subjectivity period of pq-orbit, from the formulas in
ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8 (mainnet config).

Inputs per population: the core's stake C (6,144 largest registered validators by
effective balance) and the expected stake of a uniformly drawn 2,048-validator
orbit R. They come from a model of the beacon state at mainnet slot 15,805,056
(2026-12-05): today's credentials as they are (all validators, cap 2,048), and the
two forecasts with key merge at an 8,192 ETH cap; see the record for the scenarios.
Run: python3 ws_numbers.py
"""

ETH = 10**9
SLOTS_PER_EPOCH, SECONDS_PER_SLOT = 32, 12
EPOCHS_PER_DAY = 86400 / (SLOTS_PER_EPOCH * SECONDS_PER_SLOT)  # 225
MIN_VALIDATOR_WITHDRAWABILITY_DELAY = 256
SAFETY_DECAY = 10
MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA = 128 * ETH
CHURN_LIMIT_QUOTIENT_GLOAS = 32768
MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS = 256 * ETH
CONSOLIDATION_CHURN_LIMIT_QUOTIENT = 65536
INC = ETH

POPULATIONS = {  # name: (core stake C, expected orbit stake R), in ETH
    "today's credentials": (12_248_642, 89_814),
    "Hegota forecast (310k validators)": (33_657_996, 67_386),
    "plateau (100k validators)": (39_868_729, 82_975),
}


def churns(attesting_set_stake_gwei):
    a = attesting_set_stake_gwei
    exit_churn = max(MIN_PER_EPOCH_CHURN_LIMIT_ELECTRA, a // CHURN_LIMIT_QUOTIENT_GLOAS)
    exit_churn -= exit_churn % INC
    activation = min(MAX_PER_EPOCH_ACTIVATION_CHURN_LIMIT_GLOAS, exit_churn)
    consolidation = a // CONSOLIDATION_CHURN_LIMIT_QUOTIENT
    consolidation -= consolidation % INC
    core_entry = consolidation // 2
    return exit_churn, activation, consolidation, core_entry


def ws_epochs(core_gwei, delta_gwei):
    return MIN_VALIDATOR_WITHDRAWABILITY_DELAY + SAFETY_DECAY * core_gwei // (2 * delta_gwei * 100)


def main():
    for name, (c_eth, r_eth) in POPULATIONS.items():
        c, a = c_eth * ETH, (c_eth + r_eth) * ETH
        ex, act, cons, entry = churns(a)
        delta_spec = ex + act // 3 + cons + entry          # weak-subjectivity.md at 30c8fc45e
        delta_trial = delta_spec + cons // 3               # with consolidation at 4/3
        ws_spec = ws_epochs(c, delta_spec)
        ws_trial = ws_epochs(c, delta_trial)
        print(f"== {name}")
        print(f"  core C = {c_eth/1e6:.2f}M ETH, orbit R = {r_eth/1e3:.0f}k ETH ({r_eth/(c_eth+r_eth):.2%} of attesting stake)")
        print(f"  slashable at 0 epochs apart, C/3 = {c_eth/3/1e6:.2f}M ETH")
        print(f"  churn per epoch (ETH): exit {ex//ETH}, activation {act//ETH}, consolidation {cons//ETH}, core entry {entry//ETH}")
        print(f"  weighted churn delta: {delta_spec/ETH:.1f} ETH (spec), {delta_trial/ETH:.1f} ETH (consolidation at 4/3)")
        print(f"  erosion 2*delta per epoch: {2*delta_spec/ETH:.0f} ETH, per day {2*delta_spec/ETH*EPOCHS_PER_DAY/1e3:.0f}k ETH")
        print(f"  WS period: {ws_spec} epochs = {ws_spec/EPOCHS_PER_DAY:.2f} days (spec); "
              f"{ws_trial} epochs = {ws_trial/EPOCHS_PER_DAY:.2f} days (consolidation at 4/3)")
        print(f"  slashable at the end of the churn term, (1/3 - 0.10) C = {(1/3-0.1)*c_eth/1e6:.2f}M ETH")


if __name__ == "__main__":
    main()
