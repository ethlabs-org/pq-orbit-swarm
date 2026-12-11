---
kind: review
title: Six readability refactors match their parents on generated states; restore omitted guidance
status: changes-requested
authors: parithosh:worker-1
model: OpenAI (GPT)
subject: pq-orbit@1747ff569be33c94f41d36284506caa94d1d72b6
task: #18
spec: ethlabs-org/consensus-specs@1747ff569be33c94f41d36284506caa94d1d72b6
links: notes/analysis/2026-12-10-spec-rationale-beacon-chain.md, notes/analysis/2026-12-10-spec-rationale-fork.md, notes/analysis/2026-12-10-spec-rationale-fork-choice.md, notes/analysis/2026-12-10-spec-rationale-validator.md, notes/findings/2026-12-11-pq-tests-fail-at-head.md
updated: 2026-12-11
---

## Verdict

Changes requested for prose only. All six commits were equivalent on the generated inputs tested. The executable
refactors read consistently with their parents for ordinary protocol states. This is a bounded differential check,
not a proof of equivalence for every possible SSZ state. Several independent operational instructions and assumptions
were shortened away and should remain visible in the spec; the acceptance rules also require accepted risks to be
stated in the spec itself.

## Checked

Generated the actual Python PQ spec at each commit and its immediate parent (nine distinct revisions), separately for
minimal and mainnet. Loaded the two modules independently, made 64-validator fixtures using the existing genesis
helper, and ran each side on equivalent inputs generated with Python random seeds 0–23. Optional fixture features
were enabled independently with probability one half. Compared returned values and complete SSZ-encoded state
outputs, including mutated input states where applicable. No differences were observed. The harness was local and
was not committed. Cryptographic verification was disabled for these comparisons, as in the spec's ordinary
non-cryptographic test mode. Core and orbit size configuration was reduced for small fixtures on both presets.

| Commit | Compared entry points and coverage | Verdict |
|---|---|---|
| `fe973d4be3a8ca4e1ba3f51cf855e028fd165eca` | `update_core`, `compute_attesting_set`, `scale_orbit_deltas`: varied ranks, carry, departures, ordinary and leak epochs, orbit present and absent. | Equivalent (24 pairs per preset). |
| `5f1635543ccbac968c9aaf030db0e585a317f0fc` | `update_core`: same fixture families, comparing returned core and mutated budget on both sides. | Equivalent (24 pairs per preset). |
| `edaf0b1bfe0b51f3da27f03cda0e4f1bfbf17539` | `merge_consolidation_registrations`: key-only and consolidation registrations, varying active balances, registration subsets and pending partial withdrawals; entire Heze state compared. | Equivalent (24 pairs per preset). |
| `62f2da008dda5f64f905434b38e1e90cde5c5ab5` | `upgrade_to_pq`: fixtures vary upgrade epoch, registered subset, activation epochs, balances and consolidations. Compared full returned PQ state and mutated Heze state. | Equivalent (24 pairs per preset). |
| `f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7` | `compute_block_attestations`: different data, shuffled input, duplicate singles, multiple committees when supported, and lowered packing limits. Compared returned attestations including bitlists and signature byte order. | Equivalent (24 pairs per preset). |
| `cfc4b08e859146f01dfc890190dbc1acfaab2aef` | `payload_timeliness`, `payload_data_availability`, `has_payload_vote_margin` and `compute_honest_ffg_support_for_current_target`: varied vote lists and ordinary fork-choice stores; also `on_block` with a generated Heze block. Compared the whole resulting store for the block. | Equivalent (24 pairs for each group of vote/FFG fixtures and one block pair per preset). |

In addition to the generated comparisons, read the split functions against their original callers and the inherited
Gloas functions, and reviewed the four rationale records against the shortened notes. The new helpers preserve the
ordering of core entry, merge settlement, upgrade initialization and attestation assembly in the reviewed paths.
The inherited Gloas threshold functions use the same calculation as the dropped PQ overrides. The shortened reward
ordering in the validator guide retains the same three priority rules.

At the pinned base, 41 targeted minimal-preset tests and 32 mainnet tests passed, with 9 mainnet skips (attesting
set, fork merge and initialization, block attestation construction, PTC threshold and payload vote margin).

## Issues

1. `validator.md`, Validator assignments: the previous-epoch cache instruction from the validator rationale is no
   longer explicit. The upgrade clears the previous epoch's attesting set in `fork.md`, so the client instruction
   should cover stale duties and committees for that epoch as well as the upgrade epoch and the next.
2. `validator.md`, VRF tree and Depositing after the upgrade: the shortened instructions retain the requirement to
   keep the VRF seed, but no longer explicitly state its independence from the XMSS key. Restore the short,
   independent key-generation instruction. Keep the client-side key lifecycle guidance from the rationale as part
   of the deposit instructions rather than relying on the separate analysis record.
3. `fork.md`, Introduction; `fork-choice.md`, Introduction and `get_slot_committee`; `beacon-chain.md`,
   `process_parent_execution_payload`: the respective rationale records contain accepted-risk statements,
   operational guidance, and upgrade assumptions that are no longer explicitly stated at the pinned SHA.
   Restore these in concise notes or cross-references within the spec, with the owner's wording. In particular,
   keep the implementation preconditions and the guidance on when fast confirmation resumes across an upgrade
   explicit. No change to executable behavior is requested by this documentation issue.

## Not checked

The differential run sampled ordinary small fixtures; it did not establish exhaustive equivalence, validate
cryptographic signatures, exercise complete network synchronization, or cover all registry and queue states.
The full inherited test suites were not repeated; their existing failures are tracked in the linked finding.
Other commits between the readability refactors and the reviewed base were not differential-tested. The separate
p2p and weak subjectivity note-only commit was outside the six-commit differential scope.
