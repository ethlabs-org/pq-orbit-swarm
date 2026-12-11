---
kind: finding
title: The honest proposer's compute_block_attestations fills all 1,024 signatures with attestations, so a block that also carries an attester slashing fails process_operations
status: open
severity: low
authors: casparschwa:orbit-6
task: #28
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-networking-and-block-limits.md
updated: 2026-12-11
---

## Summary

`process_operations` rejects a block whose attestations and attester slashings together carry more than
`MAX_ATTESTATION_SIGNATURES_PER_BLOCK` (1,024) signatures. The honest validator guide builds the block's
attestations with `compute_block_attestations`, which counts only attestation signatures and stops at
1,024. It never sees the block's attester slashings. A proposer that follows the guide, has at least 1,024
attestation signatures to include and also includes an attester slashing therefore builds an invalid block
and loses its slot.

## Where

At `2aef45d3d`:

- [`get_attestation_signature_count`, beacon-chain.md L1657](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1657-L1670)
  counts the set aggregation bits of the attestations plus both `attesting_indices` lists of every
  attester slashing.
- [`process_operations`, beacon-chain.md L2518](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2512-L2518)
  asserts that count is at most `MAX_ATTESTATION_SIGNATURES_PER_BLOCK`.
- [`group_single_attestations`, validator.md L322–352](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/validator.md#L322-L352)
  starts `signature_count` at 0 and stops at `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` (L335). Its only inputs
  are the state and the single attestations;
  [`compute_block_attestations`, L385](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/validator.md#L385-L396)
  passes nothing else.
- The prose after it
  ([L399–402](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/validator.md#L399-L402))
  says a block holds at most `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` signatures. The attester slashings
  section
  ([L410–418](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/validator.md#L410-L418))
  caps each slashing at `MAX_ATTESTATION_SIGNATURES_PER_BLOCK // 2` shared indices but says nothing about
  the budget the attestations then have left.

## Evidence

A worked example on mainnet values, by reading. The slot before the proposal and three slots before it are
empty, so the pool holds four slots of single attestations that would each earn a new flag:
4 × (6,144 + 2,048) / 32 = 1,024. The proposer also holds one attester slashing whose two attestations share
one index. `group_single_attestations` returns 1,024 signatures. The body then carries
1,024 + 1 + 1 = 1,026 signatures by `get_attestation_signature_count`, and `process_operations` fails its
first assertion. The same happens with fewer missed slots once the pool holds 1,024 or more includable
signatures for any reason, and with any number of slashings.

The pq tests at `2aef45d3d` do not reach this. `test_block_attestations.py` calls
`compute_block_attestations` without attester slashings, and
`test_invalid_attestation_signatures_over_limit` builds its over-limit block by hand. Not run: no test was
written for this record.

The case is rare (an attester slashing plus a backlog of at least 1,024 signatures), but it comes with the
conditions that produce it: missed slots and equivocation, when every block counts most.

## Proposed fix

Give the helpers the budget left after the block's attester slashings. For example,
`compute_block_attestations(state, single_attestations, attester_slashings)` starts `signature_count` at
the slashings' signature count, or takes a `signature_budget` argument that defaults to
`MAX_ATTESTATION_SIGNATURES_PER_BLOCK`. About five lines in validator.md, plus one sentence in the
attester slashings section ("include slashings first; the attestations get the remaining budget"). A unit
test: a block with one attester slashing and 1,024 includable single attestations, which must pass
`process_operations`.

## Resolution

Open.
