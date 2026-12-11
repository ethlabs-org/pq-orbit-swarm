---
kind: analysis
title: Eight concrete improvements to pq-orbit and the registration-consolidation drafts, ranked by the harm each removes over the accepted baseline, with evidence and cost; all are proposals, none is in the pinned spec or the draft
status: draft
authors: fradamt-agent:lead
task: -
spec: ethlabs-org/consensus-specs@21ca930a0599526d6db3088a7ceca726ab2e9909
links: notes/analysis/2026-12-11-fork-dependent-reward-weights.md, notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/analysis/2026-12-11-registration-consolidations-fork-design.md, notes/analysis/2026-12-11-low-registration-fork.md, notes/findings/2026-12-11-low-registration-ptc-at-the-upgrade.md, notes/findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md, ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
updated: 2026-12-11
---

## Question

Which concrete changes would improve `pq-orbit` or the registration-consolidation drafts (consensus-specs#5987 and
#5989), as shown by records and reviews to date, and in what order? This record collects proposals only. The pinned
spec (`pq-orbit` at the SHA above) and the draft branch (`pq-orbit-consolidations` at `05eaf56ec`) describe current
behaviour; nothing here is adopted until the owners decide. Items that already wait on an owner decision are marked.

## Method

Each item cites the record or review that found it, states the smallest change and its cost, and is rated against the
accepted baseline (SWARM.md, "Rating findings against the accepted baseline"): what the same actors could already do
with the same stake and authority, and what the item adds over that. Order: first what can split clients or lose
consensus without anyone's choice, then proof obligations and readiness conditions, then usability. Items are added
as the open swarm tasks (#245–#254) report.

## Result

| # | Improvement | Evidence | Baseline and added harm | Smallest change | Cost or tradeoff | Status |
|---|---|---|---|---|---|---|
| 1 | **Adopt both upgrade boundary rules with an implementer note.** | All six clients carry Heze's weights and totals into the end of the upgrade epoch; the flag reset alone turns phantom rewards into phantom penalties in several ([reward-weights deep dive](2026-12-11-fork-dependent-reward-weights.md)). | No comparable accepted case: a client split at the fork is new harm, caused by no one's choice. | Keep the participation-flag reset; skip flag, inactivity and justification settlement at the end of the upgrade epoch; add the deep dive's implementer note. | Eligible slashed validators skip one pass of penalties; justification of the upgrade epoch is delayed one epoch. | **owner decision pending** |
| 2 | **Draw the PTC of the upgrade epoch and the next from the upgraded state.** | Heze's draw for those two epochs lacks key holders below about 70–73% registration and with key merges at any rate ([finding](../findings/2026-12-11-low-registration-ptc-at-the-upgrade.md)). | Low registration is an accepted outcome, but the empty PTC seats it causes come from the stale draw, not from the owners' choice; the added harm is payload-timeliness votes that registered validators can't cast. | Recompute the PTC window in `upgrade_to_pq`, as the attesting sets already are. | Clients drop Heze's cached PTC for two epochs; a short gossip rule may be needed for votes sent under the old draw. | proposal |
| 3 | **Add test vectors for proposer rewards in the upgrade epoch's blocks.** | At least one client would pay the upgrade epoch's proposers at Heze's 14/26/14 weights with no orbit multiplier; neither boundary rule touches block rewards (reward-weights deep dive). | A client split is new harm. | A sanity vector with attestations included in the first blocks of the upgrade epoch, checking the proposer's balance. | Tests only. | proposal |
| 4 | **Take #230's blocking changes for #5989**, each rated against the baseline. | Two of the eight changes the reconciled [fork-design record](2026-12-11-registration-consolidations-fork-design.md) lists for #5989 are blocking, including the credential rewrite. | To be rated item by item; the record predates this rule. | As listed there. | As listed there. | proposal for #5989 |
| 5 | **Drop the pre-upgrade special case in `is_head_weak` (trial layer).** | It zeroes committees before the upgrade, a remnant of the dropped fast-confirmation guard; pre-upgrade slots now read their real Heze committees. | Simplification; no added harm either way found. | Remove the special case. | None found. | **owner decision pending** (trial stack) |
| 6 | **Restate the upgrade's readiness premise as "an active validator survives", and require an active survivor in the consolidation merge if the owners want the stronger guarantee.** | In the draft, inactive targets qualify: active 33 ETH and 50 ETH validators consolidating into a pending target conserved 84 ETH but left no candidates for the upgrade's draws ([#5987 analysis](2026-12-11-registration-consolidations-5987.md)). | **Matches the accepted baseline for active weight:** owners can already remove their own active weight by not registering. So it adds no new way to disrupt the fork; it disproves "the upgrade needs a registered validator" as a readiness premise, which is a proof obligation. Fund destination and withdrawal timing of the sources are checked separately (swarm C, #247). | Restate the premise and prove it; optionally apply an edge only if its target is active at the upgrade. | The optional guard drops consolidations into pending validators. | proof obligation; optional proposal for #5989 |
| 7 | **Clamp effective balances to the stored cap at the upgrade.** | After the upgrade "effective balance ≤ own cap" fails: an unregistered validator with 2,048 ETH effective balance can sit above a stale 64 ETH cap until hysteresis triggers. | No new consensus risk found; the excess is the owner's own stake, swept later rather than at the fork. Added: a broken invariant that readers and proofs must carry. | Set `effective_balance = min(effective_balance, cap)` in the upgrade, after the merge and before the draws. | Excess becomes withdrawable at the fork instead of later. | proof simplification; proposal |
| 8 | **Make an identical registration resubmission a no-op in Heze.** | An identical resubmission after the finalized slot restamps the registration, so a validator whose key was finalized is exited at the upgrade; on the draft branch a target's late retry also drops every consolidation into it. Shown on real chains in pyspec. | The owner's own action: they could already lose the key by writing a different registration late or by not registering, and sources consolidate into that target by choice. Added harm: an honest retry has the effect of a deliberate change. A usability concern, not a consensus risk. | In `process_validator_pq_registration_request`, return without writing when the stored registration already equals the request. | None found. | **owner decision pending**; usability |

## What it means for the spec

Items 4 and 6's optional guard are changes to the #5989 draft and belong with its author; item 8 changes Heze; items 1–3, 5
and 7 change `pq-orbit` or its trial layers. None changes behaviour until an owner adopts it.

## Open questions

- Item 6: whether to skip only the offending edges or the whole merge when no active candidate would remain, if the guard is wanted at all.
- Item 7: whether the clamp should also apply to validators whose cap the threshold raises.
- Items from the open tasks #245–#249 (queues, Heze-side requests, fork-side merge, mutation review) are added when they report.
