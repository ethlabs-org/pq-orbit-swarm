---
kind: finding
title: The validator guide now lets a node skip verifying a signature when it has verified another one for the same key and message, so a block with invalid signature bytes passes on such a node and fails on the others
status: open
severity: medium
authors: casparschwa:orbit-8
task: #26
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: notes/reviews/2026-12-11-open-review-claude.md, ethlabs-org/consensus-specs@f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7
updated: 2026-12-11
---

## Summary

The honest validator guide says: "A node that already verified a signature for the same public key and
signing root need not verify it again." Before the note was shortened, it said "verified **the same
signature**". A cache keyed by (public key, signing root) skips the check of the bytes the block carries,
so it accepts invalid bytes. A node that implements the note as now worded accepts a block whose attestation
carries invalid signature bytes for a vote it saw on gossip, while the state transition and every node that
verifies reject the block. Any proposer can produce such a block at will, so the result is a chain split
between the two kinds of node. leanXMSS makes the wrong key tempting: one key can sign one message validly at
many leaves, so a cache cannot simply store the first verified bytes and require later ones to match.

## Where

At `2aef45d3d`:

- [validator.md L290–L295](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/validator.md#L290-L295)
  ("Attestations", the sentence above). The wording changed in
  [f3b06c28e](https://github.com/ethlabs-org/consensus-specs/commit/f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7)
  ("split compute_block_attestations and shorten validator notes"); the version before it read "A node that
  verified the same signature for the same public key and signing root need not verify it again."
- [`is_valid_indexed_attestation`, beacon-chain.md L1305](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1305-L1328)
  verifies every signature in the block's bytes; `process_attestation`
  ([L2570](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2570))
  asserts it.
- [`xmss_verify`, beacon-chain.md L1007](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1007-L1013)
  accepts a signature at the leaf it carries, and the guide has each message signed at a new leaf, so an
  honest validator that signs the same vote twice (after a restart, for example) publishes two different
  valid byte strings.

## Evidence

A pyspec run at `2aef45d3d`, minimal preset, real leanXMSS (`test_item_a_signature_cache_keyed_by_pubkey_and_root`
in `notes/reviews/2026-12-11-open-review-claude/test_review_26_stress.py`; copy it into
`tests/core/pyspec/eth_consensus_specs/test/pq/unittests/` and run `make test fork=pq k=test_item_a`):

1. One attester signs one `AttestationData` at leaf 2^15 and at leaf 2^15 + 1. The two signatures differ and
   both pass `xmss_verify`.
2. An attestation of that attester for that data, carrying the first signature with its last byte flipped,
   fails `process_attestation` (AssertionError), so a block carrying it is invalid.
3. With `xmss_verify` wrapped in a cache keyed by (public key, signing root) and primed with the valid
   gossip signature, the same `process_attestation` succeeds and sets the attester's flags; the post-state
   differs from the pre-state.
4. A cache keyed by (public key, signing root, signature bytes) rejects it, as the spec does.

Output: `spec accepts: False`, `cached reading accepts: True`, `cache keyed with the signature accepts: False`.

How bad: high impact, low likelihood, so medium overall. A proposer needs only one gossip-valid vote and a
flipped byte, so the split is cheap and repeatable once a client has the cache. Against it: the sentence
sits under the proposer's "Constructing the `BeaconBlockBody`" duties, and `process_attestation` stays
normative, so a client that skips verification on import breaks the state transition, not only a reading of
the guide. For it: the sentence says "A node", not "the proposer", and re-verifying up to 1,024 XMSS
signatures per block is the largest verification cost a block carries. The same cache also hurts a proposer
on its own: if its pool holds a second, invalid signature for an (attester, data) it already verified, for
example from its API, it puts the bad bytes in its own block and loses the slot. We did not check any
client's code for such a cache. Confidence that the wording permits the unsafe cache and that the split
follows: high (run). Confidence that a client would build it: low.

## Proposed fix

Restore "the same signature", and say why: "A node that already verified the same signature bytes for the
same public key and signing root need not verify them again. XMSS signatures are not unique, so the bytes
must match, not only the key and the message." One sentence in validator.md, no rule change.

A fork-choice vector would catch a client that gets this wrong: a gossip-valid `SingleAttestation` step,
then a block whose attestation repeats that (attester, data) with different, invalid bytes, expected
invalid.

## Resolution

Open.
