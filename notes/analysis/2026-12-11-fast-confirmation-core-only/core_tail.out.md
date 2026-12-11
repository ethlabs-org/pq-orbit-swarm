# Output of core_tail.py

Slots a year: 2,629,800. CORE_SIZE 6,144, ORBIT_SIZE 2,048. A window fails when the Byzantine share of its counted weight is above 25%. beta is the Byzantine share of the counted stake: the core's under pq-orbit, all active stake under Heze.

Exact check: 30 cells recomputed with integer binomials; largest relative error 2.6e-11.

Sampling check: 60,000 simulated slots a cell, seed 119, two standard errors.

| Cell (mainnet, one slot) | Summed | Simulated |
|---|---:|---:|
| Equal balances, beta 20% | 4.04e-02 | 0.0399 ± 0.0016 |
| Byzantine 8,192, honest equal, Hegota, beta 20% | 6.80e-02 | 0.0688 ± 0.0021 |

## Check against the starting point

Largest Byzantine share with at most one failing slot a year, whole-set committees, 34,406,400 ETH, failure counted at a share of 25% or more as in `2026-12-10-committee-security/tails.py`.

| Balances | This script | Record (section 1) |
|---|---:|---:|
| all 32 ETH | 23.86% | 23.86% |
| all 2,048 ETH | 16.58% | 16.58% |
| Byzantine 2,048, honest 32 | 17.74% | 17.74% |
| Byzantine 32, honest 2,048 | 20.36% | 20.36% |

## T1 (mainnet). One slot: P(fail) and expected failing slots a year

32 slots an epoch, 256 seats a slot, 192 of them core on average. Each cell: probability (failing slots a year). A year is 2,629,800 slots on both presets, so that the presets compare; minimal's own slots are shorter.

| beta | Equal balances | Byz. 8,192, honest equal, plateau | Byz. 8,192, honest equal, Hegota | Byz. 8,192, honest 8,192 or 2,048, Hegota | Byz. 8,192, honest 2,048 |
|---|---:|---:|---:|---:|---:|
| 10% | 5.73e-10 (1.5e-03) | 1.15e-08 (0.03) | 7.49e-08 (0.2) | 2.07e-07 (0.54) | 1.45e-04 (380) |
| 12% | 2.09e-07 (0.55) | 1.61e-06 (4.2) | 6.45e-06 (17) | 1.26e-05 (33) | 1.25e-03 (3,280) |
| 14% | 1.78e-05 (47) | 7.10e-05 (187) | 1.86e-04 (488) | 2.84e-04 (748) | 6.26e-03 (16,463) |
| 15% | 1.09e-04 (287) | 3.58e-04 (941) | 7.04e-04 (1,850) | 1.01e-03 (2,665) | 1.27e-02 (33,367) |
| 16% | 5.12e-04 (1,348) | 1.30e-03 (3,431) | 2.34e-03 (6,158) | 3.07e-03 (8,083) | 2.28e-02 (59,870) |
| 18% | 6.36e-03 (16,730) | 1.13e-02 (29,807) | 1.59e-02 (41,938) | 1.91e-02 (50,156) | 6.36e-02 (167,220) |
| 20% | 4.04e-02 (106,341) | 5.57e-02 (146,480) | 6.80e-02 (178,879) | 7.31e-02 (192,271) | 1.38e-01 (362,632) |
| 22% | 1.50e-01 (393,819) | 1.75e-01 (459,914) | 1.86e-01 (488,332) | 1.94e-01 (509,906) | 2.56e-01 (672,203) |
| 24% | 3.59e-01 (944,876) | 3.76e-01 (990,020) | 3.80e-01 (998,875) | 3.82e-01 (1,004,899) | 4.04e-01 (1,061,164) |
| 25% | 4.86e-01 (1,278,850) | 4.88e-01 (1,284,531) | 4.93e-01 (1,295,583) | 4.89e-01 (1,287,254) | 4.83e-01 (1,269,473) |
| 26% | 6.12e-01 (1,610,716) | 6.10e-01 (1,604,885) | 6.04e-01 (1,588,007) | 5.96e-01 (1,566,616) | 5.60e-01 (1,473,402) |
| 28% | 8.20e-01 (2,156,636) | 8.05e-01 (2,116,223) | 7.87e-01 (2,070,082) | 7.78e-01 (2,046,612) | 7.06e-01 (1,856,323) |
| 30% | 9.37e-01 (2,463,190) | 9.21e-01 (2,422,536) | 9.06e-01 (2,383,285) | 9.00e-01 (2,366,493) | 8.25e-01 (2,168,744) |
| 33% | 9.92e-01 (2,609,317) | 9.87e-01 (2,596,293) | 9.81e-01 (2,580,405) | 9.78e-01 (2,572,628) | 9.34e-01 (2,455,173) |

## T1 (minimal). One slot: P(fail) and expected failing slots a year

8 slots an epoch, 1024 seats a slot, 768 of them core on average. Each cell: probability (failing slots a year). A year is 2,629,800 slots on both presets, so that the presets compare; minimal's own slots are shorter.

| beta | Equal balances | Byz. 8,192, honest equal, plateau | Byz. 8,192, honest equal, Hegota | Byz. 8,192, honest 8,192 or 2,048, Hegota | Byz. 8,192, honest 2,048 |
|---|---:|---:|---:|---:|---:|
| 10% | 6.82e-39 (1.8e-32) | 2.05e-33 (5.4e-27) | 8.42e-30 (2.2e-23) | 1.51e-27 (4.0e-21) | 4.16e-15 (1.1e-08) |
| 12% | 3.53e-27 (9.3e-21) | 2.02e-23 (5.3e-17) | 6.63e-21 (1.7e-14) | 1.82e-19 (4.8e-13) | 7.16e-11 (1.9e-04) |
| 14% | 1.32e-18 (3.5e-12) | 4.11e-16 (1.1e-09) | 2.05e-14 (5.4e-08) | 1.62e-13 (4.3e-07) | 7.50e-08 (0.2) |
| 15% | 3.46e-15 (9.1e-09) | 3.41e-13 (9.0e-07) | 7.37e-12 (1.9e-05) | 3.77e-11 (9.9e-05) | 1.41e-06 (3.7) |
| 16% | 2.61e-12 (6.9e-06) | 1.10e-10 (2.9e-04) | 1.17e-09 (3.1e-03) | 4.04e-09 (0.011) | 1.50e-05 (40) |
| 18% | 9.44e-08 (0.25) | 7.85e-07 (2.1) | 3.53e-06 (9.3) | 6.99e-06 (18) | 8.06e-04 (2,120) |
| 20% | 1.43e-04 (377) | 4.16e-04 (1,093) | 8.90e-04 (2,342) | 1.24e-03 (3,250) | 1.30e-02 (34,285) |
| 22% | 1.66e-02 (43,606) | 2.55e-02 (67,024) | 3.31e-02 (87,159) | 3.75e-02 (98,718) | 9.55e-02 (251,227) |
| 24% | 2.41e-01 (634,139) | 2.60e-01 (683,872) | 2.74e-01 (720,120) | 2.77e-01 (729,033) | 3.31e-01 (870,902) |
| 25% | 4.93e-01 (1,297,380) | 4.98e-01 (1,309,792) | 4.95e-01 (1,301,352) | 4.94e-01 (1,298,889) | 4.94e-01 (1,300,303) |
| 26% | 7.44e-01 (1,957,138) | 7.29e-01 (1,916,000) | 7.14e-01 (1,878,552) | 7.09e-01 (1,863,746) | 6.54e-01 (1,719,383) |
| 28% | 9.76e-01 (2,566,915) | 9.67e-01 (2,542,539) | 9.56e-01 (2,513,663) | 9.51e-01 (2,499,658) | 8.87e-01 (2,333,521) |
| 30% | 9.99e-01 (2,628,342) | 9.99e-01 (2,626,316) | 9.98e-01 (2,623,382) | 9.97e-01 (2,621,438) | 9.79e-01 (2,574,372) |
| 33% | 1.00e+00 (2,629,800) | 1.00e+00 (2,629,797) | 1.00e+00 (2,629,786) | 1.00e+00 (2,629,775) | 9.99e-01 (2,628,116) |

## T2. Baseline: Heze whole-set committees on mainnet, one slot

43,850,000 ETH active, 32 slots an epoch. Each cell: probability (failing slots a year).

| beta | Heze: all 32 ETH | Heze: all 2,048 | Heze: Byz. 2,048, honest 32 |
|---|---:|---:|---:|
| 10% | <1e-300 (<1e-293) | 2.16e-30 (5.7e-24) | 6.51e-42 (1.7e-35) |
| 12% | <1e-300 (<1e-293) | 1.70e-21 (4.5e-15) | 4.96e-29 (1.3e-22) |
| 14% | <1e-300 (<1e-293) | 6.57e-15 (1.7e-08) | 6.40e-20 (1.7e-13) |
| 15% | <1e-300 (<1e-293) | 2.79e-12 (7.3e-06) | 2.65e-16 (7.0e-10) |
| 16% | <1e-300 (<1e-293) | 5.05e-10 (1.3e-03) | 5.98e-13 (1.6e-06) |
| 18% | 1.98e-295 (5.2e-289) | 1.90e-06 (5) | 3.87e-08 (0.1) |
| 20% | 1.57e-144 (4.1e-138) | 6.23e-04 (1,639) | 8.50e-05 (224) |
| 22% | 3.56e-51 (9.4e-45) | 2.83e-02 (74,394) | 1.53e-02 (40,244) |
| 24% | 4.75e-07 (1.3) | 2.60e-01 (683,318) | 2.34e-01 (616,272) |
| 25% | 5.00e-01 (1,313,971) | 4.88e-01 (1,282,190) | 4.87e-01 (1,281,066) |
| 26% | 1.00e+00 (2,629,798) | 7.16e-01 (1,882,496) | 7.40e-01 (1,947,235) |
| 28% | 1.00e+00 (2,629,800) | 9.60e-01 (2,523,698) | 9.79e-01 (2,574,845) |
| 30% | 1.00e+00 (2,629,800) | 9.98e-01 (2,624,706) | 1.00e+00 (2,628,502) |
| 33% | 1.00e+00 (2,629,800) | 1.00e+00 (2,629,793) | 1.00e+00 (2,629,800) |

## T3. Largest beta with at most one failing slot a year, and a century

Margin lost = 25% less the largest beta. One slot.

| Committees | beta, 1 a year | Margin lost | beta, 1 a century | Margin lost |
|---|---:|---:|---:|---:|
| Heze: all 32 ETH | 23.99% | 1.01 pp | 23.82% | 1.18 pp |
| Heze: all 2,048 | 17.55% | 7.45 pp | 16.43% | 8.57 pp |
| Heze: Byz. 2,048, honest 32 | 18.52% | 6.48 pp | 17.52% | 7.48 pp |
| pq-orbit mainnet: Equal balances | 12.22% | 12.78 pp | 10.56% | 14.44 pp |
| pq-orbit mainnet: Byz. 8,192, honest equal, plateau | 11.34% | 13.66 pp | 9.64% | 15.36 pp |
| pq-orbit mainnet: Byz. 8,192, honest equal, Hegota | 10.66% | 14.34 pp | 8.93% | 16.07 pp |
| pq-orbit mainnet: Byz. 8,192, honest 8,192 or 2,048, Hegota | 10.25% | 14.75 pp | 8.49% | 16.51 pp |
| pq-orbit mainnet: Byz. 8,192, honest 2,048 | 6.33% | 18.67 pp | 4.59% | 20.41 pp |
| pq-orbit minimal: Equal balances | 18.33% | 6.67 pp | 17.30% | 7.70 pp |
| pq-orbit minimal: Byz. 8,192, honest equal, plateau | 17.79% | 7.21 pp | 16.73% | 8.27 pp |
| pq-orbit minimal: Byz. 8,192, honest equal, Hegota | 17.38% | 7.62 pp | 16.23% | 8.77 pp |
| pq-orbit minimal: Byz. 8,192, honest 8,192 or 2,048, Hegota | 17.13% | 7.87 pp | 15.96% | 9.04 pp |
| pq-orbit minimal: Byz. 8,192, honest 2,048 | 14.51% | 10.49 pp | 13.04% | 11.96 pp |

## T4. Windows of k slots of one epoch (mainnet), largest beta with at most one failing window a year

A window of a whole epoch (k = 32) holds the whole core, so it fails only if beta is above 25%.

| k | Equal balances | Byz. 8,192, honest equal, Hegota | Byz. 8,192, honest 2,048 |
|---|---:|---:|---:|
| 1 | 12.22% (12.78 pp) | 10.66% (14.34 pp) | 6.33% (18.67 pp) |
| 2 | 15.59% (9.41 pp) | 14.31% (10.69 pp) | 10.55% (14.45 pp) |
| 4 | 18.33% (6.67 pp) | 17.38% (7.62 pp) | 14.51% (10.49 pp) |
| 8 | 20.51% (4.49 pp) | 19.86% (5.14 pp) | 17.87% (7.13 pp) |

## T5. With and without the orbit's seats (mainnet, one slot, equal balances)

The orbit takes a quarter of each committee's seats and none of the weight, so the number of counted members in a slot varies. Without the orbit each slot would hold exactly 192 core members.

| beta | Core and orbit shuffled together | Core alone |
|---|---:|---:|
| 10% | 5.73e-10 | 2.70e-10 |
| 15% | 1.09e-04 | 7.90e-05 |
| 20% | 4.04e-02 | 3.48e-02 |
| 25% | 4.86e-01 | 4.61e-01 |

## T6. Test-sized registries, one slot, equal balances

The default test state has 8 validators a slot (64 on minimal, 256 on mainnet), all in the core, and no orbit. The inherited tests use it.

| beta | minimal, 64 validators | mainnet, 256 validators |
|---|---:|---:|
| 10% | 2.22e-02 (6 of 64) | 3.71e-02 (26 of 256) |
| 20% | 1.99e-01 (13 of 64) | 1.99e-01 (51 of 256) |
| 25% | 3.16e-01 (16 of 64) | 3.20e-01 (64 of 256) |
| 33% | 5.25e-01 (21 of 64) | 5.20e-01 (84 of 256) |

## T7. The same Byzantine stake as a share of all active stake

Fork choice counts the core only, so Byzantine validators inside the core hold a larger share of the counted stake than of all stake. beta of the core is beta times the core's share of all stake.

| Population | Core stake (ETH) | Core share of stake | 25% of the core, as a share of all stake | 25% of all stake inside the core, as a share of the core |
|---|---:|---:|---:|---:|
| today | 12.24M | 27.9% | 7.0% | 89.6% |
| Hegota | 33.66M | 76.8% | 19.2% | 32.6% |
| plateau | 39.87M | 90.9% | 22.7% | 27.5% |
