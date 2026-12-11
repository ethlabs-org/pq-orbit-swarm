Outputs of the runs in the record, at ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667.

ties_K_M_B.json            python ties.py K M B 400            (spec; run before spell counting was added,
                                                                 the current script reproduces the same swaps)
ties2_K_M_B_spec.json       python ties.py K M B 400 ties spec
ties2_K_M_B_carry_ties.json python ties.py K M B 400 ties carry_ties   (update_core replaced by the proposal)
entry_SCENARIO.jsonl        python entry_timing.py SCENARIO 70
randao_r1.jsonl             python randao.py 128 40000 0.25 0.25 r1
randao_r2.jsonl             python randao.py 64 40000 0.25 0.25 r2
randao_check_r1.txt, randao_check_r2.txt   python3 randao_model.py check randao_rN.jsonl
xcheck.txt                  python xcheck.py
ties_model_check.txt        python3 ties_model.py check
ties_model_table.txt        python3 ties_model.py table
randao_model_mainnet.txt    python3 randao_model.py mainnet
