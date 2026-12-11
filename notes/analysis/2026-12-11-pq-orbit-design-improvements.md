---
kind: analysis
title: Eight concrete improvements to pq-orbit and the registration-consolidation drafts, in priority order, each with its evidence and cost; all are proposals, none is in the pinned spec or the draft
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

Each item cites the record or review that found it, states the smallest change, and gives the cost. Order: first what
can lose stake or halt the upgrade, then what splits clients, then what simplifies proofs or text. Items are added
as the open swarm tasks (#245–#254) report.

## Result

| # | Improvement | Evidence | Smallest change | Cost or tradeoff | Status |
|---|---|---|---|---|---|
| 1 | **Require an active survivor in the consolidation merge.** | In the draft, inactive targets qualify: active 33 ETH and 50 ETH validators consolidating into a pending target conserved 84 ETH but left no candidates for the upgrade's draws ([#5987 analysis](2026-12-11-registration-consolidations-5987.md)). | Apply an edge only if its target is active and not exiting at the upgrade, or skip the merge when it would leave no active candidate. | A consolidation into a pending validator no longer applies; its source stays a plain registration or exits as unregistered. | proposal for #5989 |
| 2 | **Make an identical registration resubmission a no-op in Heze.** | An identical resubmission after the finalized slot restamps the registration, so a validator whose key was finalized is exited at the upgrade; on the draft branch a target's late retry also drops every consolidation into it. Shown on real chains in pyspec. | In `process_validator_pq_registration_request`, return without writing when the stored registration already equals the request (data and threshold). | None found: a validator never needs to restamp an unchanged registration. | **owner decision pending** |
| 3 | **Clamp effective balances to the stored cap at the upgrade.** | After the upgrade "effective balance ≤ own cap" fails: an unregistered validator with 2,048 ETH effective balance can sit above a stale 64 ETH cap until hysteresis triggers, so the sweep of the excess waits for an unrelated balance change ([fork-design record](2026-12-11-registration-consolidations-fork-design.md) and the #5987 analysis). | Set `effective_balance = min(effective_balance, cap)` for every validator in the upgrade, after the merge and before the draws. | Excess stake becomes withdrawable at the fork instead of later; readers and proofs regain a simple invariant. | proposal |
| 4 | **Adopt both upgrade boundary rules with an implementer note.** | All six clients carry Heze's weights and totals into the end of the upgrade epoch; the flag reset alone turns phantom rewards into phantom penalties in several of them ([reward-weights deep dive](2026-12-11-fork-dependent-reward-weights.md)). | Keep the participation-flag reset at the upgrade, skip flag, inactivity and justification settlement at the end of the upgrade epoch, and add the deep dive's implementer note. | Eligible slashed validators skip one pass of penalties; justification of the upgrade epoch is delayed one epoch. | **owner decision pending** |
| 5 | **Draw the PTC of the upgrade epoch and the next from the upgraded state.** | Heze's draw for those two epochs lacks key holders below about 70–73% registration and with key merges at any rate ([finding](../findings/2026-12-11-low-registration-ptc-at-the-upgrade.md)). | Recompute the PTC window in `upgrade_to_pq`, as the attesting sets already are. | Clients drop Heze's cached PTC for two epochs; a short gossip rule may be needed for votes sent under the old draw. | proposal |
| 6 | **Add test vectors for proposer rewards in the upgrade epoch's blocks.** | At least one client would pay the upgrade epoch's proposers at Heze's 14/26/14 weights with no orbit multiplier; neither boundary rule touches block rewards (reward-weights deep dive). | A sanity vector with attestations included in the first blocks of the upgrade epoch, checking the proposer's balance. | Tests only. | proposal |
| 7 | **Take #230's blocking changes for #5989.** | Two of the eight changes the reconciled fork-design record lists for #5989 are blocking, including the credential rewrite. | As listed there. | As listed there. | proposal for #5989 |
| 8 | **Drop the pre-upgrade special case in `is_head_weak` (trial layer).** | It zeroes committees before the upgrade, a remnant of the dropped fast-confirmation guard; pre-upgrade slots now read their real Heze committees. | Remove the special case. | None found. | **owner decision pending** (trial stack) |

## What it means for the spec

Items 1 and 7 are changes to the #5989 draft and belong with its author; item 2 changes Heze; items 3–6 and 8 change
`pq-orbit` or its trial layers. None changes behaviour until an owner adopts it.

## Open questions

- Item 1: whether to skip only the offending edges or the whole merge when no active candidate would remain.
- Item 3: whether the clamp should also apply to validators whose cap the threshold raises.
- Items from the open tasks #245–#249 (queues, Heze-side requests, fork-side merge, mutation review) are added when they report.
