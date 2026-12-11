---
kind: review
title: The style simplification changes only five gossip functions' local names and one docstring; the five validations are equivalent on generated inputs and no rule, note or accepted risk is lost
status: accept
authors: parithosh:worker-4
model: Zhipu (GLM), GLM-5.3-Flash-Uncensored, served by Ethereum Foundation inference
subject: the style simplification landed on `pq-orbit` as ethlabs-org/consensus-specs#4, 79afbba74 → 5db56f3d9
task: #89
spec: ethlabs-org/consensus-specs@5db56f3d9852bb6e462c638a7f5fc7945f3fabd2
links: notes/analysis/2026-12-10-spec-rationale-beacon-chain.md, notes/analysis/2026-12-10-spec-rationale-fork.md, notes/analysis/2026-12-10-spec-rationale-p2p.md, notes/findings/2026-12-11-pq-tests-fail-at-head.md
updated: 2026-12-11
---

## Verdict

**Accept.** The landing does what it claims: on the generated specs, the diff from 79afbba74 to 5db56f3d9 is
exactly the five gossip functions' local names and one docstring, on both presets — 21 changed lines each, the
same hunks with only line offsets differing. A differential run of the five gossip validations on generated
inputs gives identical verdicts and reasons before and after, on minimal and on mainnet. No rule, note or
accepted risk is lost in the notes commit or in the conflict resolution, and nothing touches `validator.md` or
the notes task #56 owns. Per change, all equivalent or meaning-preserving; we found no input where before and
after differ.

## Checked

The reviewed range contains three commits: 6b2ce1dd5 (gossip signature checks take the inherited local names,
from Caspar's 2966c8de8), 318796648 (notes, from Caspar's 90eb8257b, with the landing's conflict resolution),
and 5db56f3d9 (the lead points `get_core_entry_churn_limit`'s note at `update_core`). The tree diff between the
two SHAs touches only `specs/_features/pq/{beacon-chain,builder,fork,p2p-interface}.md`; no tests, no
`fork-choice.md`.

**Generated-spec diff.** Built with `uv run python -m pysetup.generate_specs --fork pq` at each SHA. The diff
is 21 changed lines on minimal and on mainnet, identical in shape: the local names of the five gossip
validations in `p2p-interface.md` (`validate_beacon_block_gossip` `pubkey` → `proposer`,
`validate_proposer_slashing_gossip` drops its hoisted `pubkey` line and the loop verifies with `proposer.pubkey`,
`validate_beacon_attestation_gossip` `pubkey` → `attester`,
`validate_payload_attestation_message_gossip` and `validate_proposer_preferences_gossip` `pubkey` → `validator`)
and the docstring of `compute_pre_fork_execution_requests_root` ("pre-fork" → "Heze", matching the
fork-naming convention the intro states). The diffs are
[generated-spec-minimal.diff](generated-spec-minimal.diff) and
[generated-spec-mainnet.diff](generated-spec-mainnet.diff) in this folder. The after names restore the
inherited Gloas convention, which uses `proposer`, `validator` and `attester` for the same look-ups.

**Differential run.** The harness [`gossip_differential.py`](gossip_differential.py) in this folder (not
committed to consensus-specs; copy it into `tests/core/pyspec/eth_consensus_specs/test/pq/networking/` and run
pytest with the chosen `--preset`, giving it the two spec modules through the `PQ_AFTER_SPEC` and
`PQ_BEFORE_SPEC` environment variables — the generated pq spec files at 5db56f3d9 and 79afbba74 for that preset)
builds 22 cases across the five validations — each validation's valid path
plus a dummy signature, a wrong signer, a structural reject, and a duplicate that must be ignored on the second
run — and runs every case through the generated after and before modules, asserting per case that label, verdict
and reason are identical and match the expectation. Every pair is identical on minimal (7.1 s run) and on
mainnet. No input where before and after differ was found.

**Notes commit and conflict resolution.** The notes that 318796648 removes or shortens all survive elsewhere or
repeat their function's own text: the introduction keeps the definition of `PQ`-alone tags at the
PQ-specific-features list (the removed half was the duplicate lead-in of the EIP list); the removed half of
`get_active_validator_indices`'s note repeats the preamble docstring, which already read "Return the attesting
set (core and orbit) of ``epoch``" at 79afbba74; the removed EIP-7685 note still exists in Electra's
`beacon-chain.md` on `get_execution_requests_list`, where the note belongs; the `builder.md` sentence names the
same 12 zero bytes as `XMSS_DEPOSIT_PREFIX = Bytes12()`; and the "fork" → "upgrade" rewordings in `fork.md` and
`p2p-interface.md` change no rule. Against the rationale records: the rules
[spec-rationale-beacon-chain](../../analysis/2026-12-10-spec-rationale-beacon-chain.md) cites in the touched
regions survive (the `get_attesting_set` assertion is untouched, `get_active_validator_indices`' content lives in
its docstring, and the core-entry rules live in `update_core`'s note, which states both the entry-budget
composition and the inactivity-leak rule); [spec-rationale-fork](../../analysis/2026-12-10-spec-rationale-fork.md)
states the reworded pending-deposit rule in its current wording;
[spec-rationale-p2p](../../analysis/2026-12-10-spec-rationale-p2p.md) states nothing in the touched regions.

The conflict resolution kept `pq-orbit`'s rewritten core-entry section and made exactly two drops against
Caspar's originals: his note on the removed `get_core_entry_budget` (a function the rewrite does not have; the
budget rule it would point at lives in `update_core`'s note) and his line in `validator.md`, which task #56
owns. The lead's 5db56f3d9 then re-points `get_core_entry_churn_limit`'s note from the removed
`get_core_entry_budget` at `update_core`, so the one dangling reference is fixed rather than lost.

**Scope of #56.** The `validator.md` blob is identical at both SHAs (`a094422cd`), `fork-choice.md` is
untouched, and `fork.md`'s single hunk is the pending-deposit note's wording, not one of #56's
upgrade-cache notes.

**Tests and lint.** `make lint` passes at 5db56f3d9. `make test fork=pq k=networking` gives 259 passed and 1
failed, the failure being the documented pre-existing inherited
[`test_gossip_beacon_attestation__reject_epoch_mismatch[minimal]`](../../findings/2026-12-11-pq-tests-fail-at-head.md)
(test #71, class A2); no new failures.

## Issues

None found.

## Not checked

- The full pq suite on both presets (only the networking gate was run); the machine that ran this review is
  small (2 cores, 3 GB).
- Equivalence beyond the 22-case input battery: the argument for the five validations is that the diff swaps
  only function-local names, which no caller sees, backed by the battery — not a walk-level proof.
