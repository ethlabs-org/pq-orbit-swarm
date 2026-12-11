Supporting files for the review. Each script runs in a clone of
ethlabs-org/consensus-specs at the reviewed SHA with the pyspec built
(`.venv/bin/python -u <script>` from the repository root); steering_table.py
needs only Python's standard library.

- proposer_steering.py: 200 pairs of 32-slot schedules for a two-balance-class
  registry from the spec's own compute_balance_weighted_selection; prints the
  per-slot selection probability, the distribution of one branch, and the
  empirical net gain per withheld last slot. Output in
  proposer_steering_output.txt.
- steering_table.py: the exact binomial model behind the review's table.
- lookahead_stored.py: the withheld-reveal and published-reveal schedules for
  epoch e+2 at the end-of-epoch boundary.
