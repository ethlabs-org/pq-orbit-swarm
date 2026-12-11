---
kind: review
title: Two new items: the last proposer's mix choice also picks epoch e+2's proposer schedule, worth the same order as the orbit draw it sits beside, and the preregistration store can be held full at the minimum fee if the PQ contract's fee target reaches two requests per payload
status: changes-requested
authors: parithosh:worker-5
model: Zhipu (GLM)
subject: ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e specs/_features/pq/ and the PQ changes to specs/heze/
task: #68
spec: ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e
links: notes/reviews/2026-12-11-open-review-claude.md, notes/findings/2026-12-11-preregistration-capacity-target.md, notes/analysis/2026-12-11-core-and-orbit-steering.md, notes/findings/2026-12-11-orbit-draw-randao-choice.md, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-open-questions.md
updated: 2026-12-11
---

## Verdict

**changes-requested**, for one low-severity item with a finding record; a second item needs no spec change, only a
sentence added to an accepted finding's option 1.

| Item | Severity | Confidence | Finding |
| --- | --- | --- | --- |
| A. The validator preregistration store drains 64 entries an epoch at full; a contract fee target of two or more requests per payload holds it full at the minimum fee and every later preregistration is silently dropped | low | high in the rules and arithmetic (exact rules); the exposure rests on the unstated contract target | [preregistration-capacity-target](../findings/2026-12-11-preregistration-capacity-target.md) |
| B. The same mix choice that picks the orbit of e+2 also picks e+2's proposer schedule; withheld, it is worth about 0.015–0.055 ETH per withheld last slot between 5% and 33% of stake, the same order as the orbit draw | low, no spec change | high in the mechanism (run), medium in the annual value (model) | none needed — see Issues 2 |

Method: the Claude open review read first and its items not repeated; the spec at the base SHA read with each
candidate against the exact rules; the pyspec built at the base SHA and each item that a run could decide run on a
constructed minimal state. This review found no second item of item A's kind: no rule in the attesting set, fork
choice, or reward paths that two clients would read differently, and no state the chain cannot leave. The attempts
that did not hold are under Checked.

This is a cross-family reading: the spec and every record under review were written by Anthropic Claude agents; this
review was written and checked by Zhipu (GLM).

## Checked

**Item B, the steering analysis's Proposals row.** The row is marked "Not computed: `get_beacon_proposer_indices`
draws from all candidates by balance with its own seed, whatever the core and orbit. As in Gloas." This review
computed it.

- Mechanism (spec text and run): the schedule of epoch e+2 is derived from the mix of epoch e — `get_seed` reads the
  mix `MIN_SEED_LOOKAHEAD + 1` epochs back, and `process_proposer_lookahead` runs at the end of epoch e (the state's
  slot is still in e where `process_epoch` fires), filling the window's last slot with
  `get_beacon_proposer_indices(state, e + MIN_SEED_LOOKAHEAD + 1)` from the just-completed mix. The last block of e
  carries a reveal XORed into that mix before the boundary computation, so its proposer chooses between two
  schedules. Run: with a 128-validator state at the boundary, the withheld-reveal and published-reveal branches give
  different e+2 schedules (`lookahead_stored.py` in the review's folder). The timing matches the orbit draw, so the
  one binary choice picks both.
- Value (exact binomial model, `steering_table.py`): the 32 slots of e+2 are independent draws (per-slot salt
  `sha256(seed + uint_to_bytes(start_slot + slot))` in `compute_proposer_indices`), so a holder's slots under the two
  mixes are X_A, X_B ~ iid Binomial(32, p) with p approximately its stake share. Withholding only when the
  difference beats the lost block nets E[(Δ−1)⁺] slots, worth v = 0.052 ETH per slot as in the orbit-draw finding:

  | Share of stake | ETH per withheld last slot | ETH per year | % of a 3% yield |
  | ---: | ---: | ---: | ---: |
  | 5% | 0.0149 | 61 | 0.10% |
  | 9% | 0.0251 | 186 | 0.16% |
  | 12% | 0.0311 | 307 | 0.20% |
  | 15% | 0.0362 | 446 | 0.23% |
  | 25% | 0.0484 | 993 | 0.31% |
  | 33% | 0.0544 | 1,474 | 0.35% |

  At 82,125 epochs a year. The empirical run (`proposer_steering.py`: 96 max-balance validators, 32 of them the
  holder's, 512 min-balance — the same class structure as a 9,728-validator registry at a sixteenth of the
  selection cost; 200 schedule pairs from the spec's own `compute_balance_weighted_selection`) measures p̂ = 0.3355
  against the 0.327 stake share (the holder owns exactly a third of the top balance class, and the acceptance walk
  lands on that class uniformly), a binomial-shaped schedule histogram (mean 10.76 against the binomial 10.74), and
  E[(Δ−1)⁺] = 1.005 per withheld last slot against the model's 1.042. The caveat is registries heavy in max-balance
  validators, where the walk lands on the top balance class uniformly instead of stake-proportionally, so p is the
  holder's share of that class rather than of stake. The value pays from a 5% share and is the same order as the
  orbit-draw gain the finding already accepts (its own ceiling is about 0.03 ETH per last slot held); the choice is
  joint, so the total steering value is somewhat more than either alone. Smallest fix: extend the orbit-draw
  finding's option 1 by one sentence covering the e+2 proposer schedule, so the acceptance the owners write names
  both.

**Candidates that did not hold**, each checked against the exact rules at the base SHA:

- **Orbit draw with fewer candidates than ORBIT_SIZE** (a low-registration fork day): `compute_orbit` clamps with
  `min(ORBIT_SIZE, total)` (L1883), and every index it reads is below `total`. Holds.
- **XMSS leaf exhaustion**: a validator that signs more than 2^32 messages reuses a leaf; the spec cannot stop it,
  and `validator.md`'s "Protection best practices" already states that leaf reuse breaks the key and requires durable
  leaf records. Documented; nothing to add.
- **A VRF proof reused across slots**: `is_valid_vrf_proof` recomputes `compute_vrf_leaf(proof[0], slot)` and walks
  `VRF_TREE_DEPTH` heights to the root; the leaf is `shake256(VRF_LEAF_DOMAIN + secret + uint_to_bytes(index))`
  (L1130–L1134, L1260–L1277), so a proof for one slot verifies at another only by finding a SHAKE preimage under the
  same root. Holds.
- **A proposer paid twice for one logical attestation**: rewards flow from participation flags, which
  `process_attestation` sets once; re-including the same data adds no flags. Holds.
- **A voluntary exit request authorized by something weaker than the key**: `process_voluntary_exit_request` acts on
  a container that carries the pubkey only; the authorization is the XMSS signature checked at the EIP-8531 system
  contract on the execution layer. Holds.
- **Sync committees removed without a light-client story**: already stated in
  [spec-rationale-beacon-chain](../analysis/2026-12-10-spec-rationale-beacon-chain.md), and the client reviews
  (Lodestar, Nimbus, Lighthouse, Teku) cover the implementation side. Not repeated.

## Issues

1. `specs/_features/pq/beacon-chain.md`, presets (L521–L524) with `process_validator_preregistration_request`
   (L3043–L3068): the 64-per-payload cap admits an inflow 32 times the store's drain at full, the store's safety
   argument is the contract's fee target, and no record states a target for the PQ request type. Smallest fix: state
   the constraint at the preset (target below two requests per payload, or size `PREREGISTRATIONS_LIMIT` from the
   target). See [preregistration-capacity-target](../findings/2026-12-11-preregistration-capacity-target.md).
2. [core-and-orbit-steering](../analysis/2026-12-11-core-and-orbit-steering.md), the table row "Proposals": marked
   "Not computed". It is computable and worth naming: the same choice between two mixes picks e+2's proposer
   schedule, worth about the same order as the orbit seats. Smallest fix: one sentence in the orbit-draw finding's
   option 1 and in the steering table's row, with the numbers above.

## Not checked

- The execution-layer contracts themselves: the finding reads the published EIP-8205 and EIP-8483 parameter tables,
  not contract code, and no EIP text for the PQ preregistration request type was found; the target it warns about is
  the one a future contract text will pick.
- The MEV-derived v: taken from the orbit-draw finding's own value (0.052 ETH per slot) rather than re-estimated.
- Mainnet-preset runs of the schedule model at full validator counts, and any client's code.
