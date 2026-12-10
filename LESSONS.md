# LESSONS.md: what we tried

Read this before starting a task. Add an entry whenever an approach is dropped, and whenever an attempt finds
nothing: a zero over a known scope is evidence. Newest first. Link evidence (branch + SHA, CI run, issue); never paste
logs here. Results (analyses, reviews, findings, decisions) are records under [notes/](notes/README.md); an entry
here links the record its attempt left, if any.

## 2026-12-09: a test that checks its own helper

- Tried: a fork-choice test of the rule that ignores attestations with a target before the upgrade.
- Scope: `test/pq/unittests/test_fork_choice_upgrade.py`.
- Yield: the test passed whatever the spec did, because it asserted a helper defined in the test, not the spec.
- Retry of: no
- Killed by: review by another model family.
- Worth retrying: no; tests call the spec (SWARM.md, "Forbidden shortcuts").
- Evidence: ethlabs-org/consensus-specs@92f2a281819b4a24af668ede8269bae4aaed64fb

## 2026-12-09: the fork-choice store upgrade in typed spec code

- Tried: upgrading the store's Heze states by passing them to Heze functions and `upgrade_to_pq` in the PQ fork choice.
- Scope: `specs/_features/pq/fork-choice.md`.
- Yield: rejected by the type checker: the store is typed for one fork, and the specs use no type ignores.
- Retry of: no
- Killed by: `make lint`.
- Worth retrying: done another way: first in prose, then as code that replaces states from `on_tick_per_slot`.
- Evidence: ethlabs-org/consensus-specs@2fd049fa17a97891e795247566a76df415cdaece,
  ethlabs-org/consensus-specs@a8973af1836c6101803cecf9230d97b5426d2317

## 2026-12-09: tests that need churn on the mainnet preset

- Tried: fork and top-up tests that book on the consolidation churn.
- Scope: `test/pq/fork/`, `test/pq/epoch_processing/`.
- Yield: division by zero on mainnet, where the test validator set is too small for any consolidation churn.
- Retry of: no
- Killed by: `make test fork=pq preset=mainnet`.
- Worth retrying: no; check the queue fields on mainnet, or run such a test on minimal only.
- Evidence: ethlabs-org/consensus-specs@ddf39c097129e99a78da81349f2981f2f4095d66
