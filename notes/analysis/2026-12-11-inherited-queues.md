---
kind: analysis
title: Registration merges leave queued indices alone, so a source partial lapses, its deposit stays and builder quorum can change
status: final
authors: skylenet:astra-7
task: #245
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, pq-orbit@81116d48b8ff0fa50ff4d19b22045c64d5df71d3, notes/analysis/2026-12-11-consolidation-proofs.md, notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/analysis/2026-12-11-registration-consolidations-fork-design.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md
updated: 2026-12-11
---

## Question

When S registers to merge into T at epoch F, which inherited requests still pay, to whom, and against which churn reservation?

## Method

GPT-6.3 Astra, OpenAI. **Every case below is a line-by-line trace**, including the numerical examples. No pyspec run. Start with valid Heze queue entries, distinct indices, unique key lookups and successful arithmetic. Follow the last Heze epoch processing (H444–451), upgrade (U518–597), then PQ epoch processing (P1849–1858) or a withdrawal pass with a full parent (G2103–2128). Assume room to process the indicated entry unless stated otherwise. Amounts are ETH.

Line references in the [pinned draft](https://github.com/ethlabs-org/consensus-specs/tree/05eaf56ecde3e42010e1331a101acd3481f97f50/specs): U = `_features/pq/fork.md`; H, P, E, G and Z = `beacon-chain.md` in `heze`, `_features/pq`, `electra`, `gloas` and `phase0` respectively. Use the [separate graph and balance analysis](2026-12-11-consolidation-proofs.md) for selection and whole-balance conservation, and the [Heze analysis](2026-12-11-registration-consolidations-5987.md) for stale registrations. Here the accounting starts with what is still queued.

**Control** means [pq-orbit at the cut](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md) with ordinary key registrations and no merge, keeping S and T registered unless an exit prevents it. That base **also** supports an older prefix merge (base U88–119, 219–243). Where it matters, compare that separately, assuming a qualifying same-address compounding target. Base U301–465 and 571–591 carry the same validator exit, deposit and builder machinery and queue fields.

## Result

**The draft never redirects a queued operation from S to T.** U178–190 filters last writes, U88–109 and 244–257 select matching self-targets, U124–130 moves S's current balance and sets both its epochs to F, and U212–232 settles target weights. U561–581 copies the queues except for deposit keys and builder payment handling. The base prefix merge instead rewrites incoming consolidation targets and partial withdrawal indices (base U167–179). With no merge those rewrites do nothing.

### EIP-7251 and exits (line-by-line traces)

X→Y below is an ordinary queued EIP-7251 transfer. Within one Heze parent payload, withdrawals and consolidations run before registrations (H525–533). Across payloads both orders matter.

| Case | Draft outcome | Comparison with control |
| --- | --- | --- |
| X→S first, then S names T | H760–763 rejects the non-self write. An earlier self-registration survives; without one S exits unregistered. X→S stays. | Same destination. Control can self-register S. The old prefix merge could redirect X→S to X→T. |
| S names T first, then X→S | H680–689 rejects X→S before booking, even if S's entry later fails finality. No row or churn to recover. | Different: control admits an otherwise valid X→S. |
| S→X or T→X first | H365–384 books the source, sets its exit and removes its registration. H737–739 bars a new one; without T's self-entry H765–773 also bars a new S→T registration. | Same ordinary booking and source exclusion. |
| S→X or T→X after registration | H669–689 allows an otherwise eligible outgoing source (no pending partial). S→X cancels S's merge. T→X removes T's self-entry, leaving S's incoming registration unmatched at U101–108. Neither transfers at F. | Same queued transfer. Unlike a self-registered control S, unmatched S exits too. |
| X→T and S names T, either order | T's self-entry passes H680–687; H749–773 does not bar a pending target from self-registering or receiving S. T gets S at F and X only at maturity. | Same X→T, no S credit in control. No second fork settlement on arrival. |
| Ordinary exit before or after registration | H342–359, 318–324 and 737–773 exclude an exiting owner in either order. Exit of T invalidates the match, not the incoming record. Exit of S leaves T registered. | Same owner exclusion; only the draft has the unmatched-source consequence. |

For all those cases U297–331 retains registered epochs. An unregistered non-mover keeps its balance, exits at the earlier of its old exit and F, and becomes withdrawable at the earlier of its old date and F plus `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`; slashed validators keep their old withdrawal date. This matches control for the same registration status. A finite future exit already disqualifies a registration even while the validator is active.

**Settlement trace.** E1231–1252 removes slashed sources without transfer, stops at the first unslashed source not withdrawable by next epoch, and consumes each due row once. A row already consumed entering F (H449) cannot recur at U569. For a surviving X→T with 41 actual and 40 effective at maturity, 40 moves and 1 stays with X. Even if T has since exited or been swept, there is no target eligibility check: the new credit can leave on a later sweep (E679–688, 1446–1457). Same as control. The transfer reads current effective balance, not booked churn. For example, stale credential bytes encoding 64 on an unregistered X now count as a cap (P1234–1250, U218–232). If hysteresis fires before maturity at balance 100 and old weight 96, E1261–1277 sets 64 rather than control's 100 with its 2,048 fallback. The other 36 can sweep to X (E699–713), not disappear. If due that same epoch, P1856–1858 transfers before the update.

### Partials and deposits (line-by-line traces)

* **S partial.** E1934–1955 reserves exit churn, not funds. H737–793 has no pending-partial veto and the partial path does not remove a registration. Either order works. With 40 at S and 5 requested, all 40 move. U568 leaves the row on S until due and reached. E719–729 and 1385–1417 count it as processed but pay zero because S has exited, even if a later deposit refills it. G2124–2125 drops the processed prefix. Control can pay 5 from S; the old prefix merge can pay it from T. The draft loses the request's effect and keeps the booking, without losing 5 from the ledger.
* **T partial.** Same index and eligibility test as control. At execution, pay at most the request and the remaining excess over 32 after earlier withdrawals. A prior reduction to 32 would leave nothing in control; a merge can restore enough excess. E1446–1463 uses the remaining balance again for the sweep. Immature heads and output limits stop the scan before consumption; an empty parent defers the pass (G2109–2111).
* **S deposit.** U382–404 preserves order, amount, credentials, signature and slot, encoding the upgraded key at the original BLS index. S gets its derived key (U310–313). With 40 at S and 7 pending, T gets 40, never 47. At the end of F, if reached and finalized, F is strictly below F+1, so P2045–2057 and 2015–2018 credit 7 to S without activation churn. E679–688 and 1446–1457 pay S's execution address on a qualifying visit. Control charges activation churn for live S; the old merge matches the draft. A self-switch (H621–626, E888–916) similarly queues only excess already removed from the balance, not a second copy in `pending_consolidations`.
* **T, exiting and unknown deposits.** As in control, live T's top-up competes for activation churn. For an ordinary exiting X, equality of withdrawal date and next epoch still postpones the deposit to the tail, so it cannot boost that epoch's X→T transfer. Once strictly past, it credits X. U393–394 keeps unknown keys; P1986–2014 discards a still-new BLS-credential creation, and a newly created legacy-key validator exits immediately with the normal delay. These are inherited outcomes. P2026–2073 stops at finality, count or churn limits, removes the scanned prefix, appends postponed rows once and retains unused `deposit_balance_to_consume` only on churn exhaustion. Postponement still costs a scan slot, as in the [existing finding](../findings/2026-12-11-postponed-deposits-hold-queue.md).

### Both churn clocks (line-by-line traces)

U561–569 copies `earliest_exit_epoch`, `exit_balance_to_consume`, `earliest_consolidation_epoch` and `consolidation_balance_to_consume` exactly as in control. H352–359 and E1945–1955 charge exits and partials to the first pair; H373–384 charges ordinary consolidations to the second. U124–130 touches neither. Accelerating an exit, skipping a slashed row or dropping a partial never refunds capacity. Maturity never charges again.

For either pair, G1536–1559 and E949–975 use the later of the carried epoch and the new activation/exit floor. At equality keep the remainder. With 10 left and a new 40 booking at rate 64, advance one epoch and leave 34. If the floor passed the old epoch, start with 64 and leave 24 at the floor. P1653–1692 uses those helpers; P2866–2871 rejects a new ordinary consolidation at a rate of 32 or less without blocking existing settlements. The algorithm matches control, not necessarily the new rate: G1486–1528 and P1364–1370 use the PQ attesting set, whose membership and weights can change.

### Builder queues (line-by-line traces)

U268–280, 342–370 and 573–593 keep builder indices, balances, sweep cursor, latest bid and expected withdrawals. Builder preregistrations start empty. U178–190 filters validator registrations only. U412–456 starts from the existing withdrawal list and treats each payment as follows, just like control:

* **Registered or zero amount:** retain the payment slot, append nothing at F. A full recent parent settles a positive slot once and clears it (P2162–2173, 2221–2245; G1579–1584). Otherwise G1760–1772 tests previous-epoch payments against the then-current quorum and rotates them out. P2174–2183 handles an older full parent directly from its bid, outside the retained slots.
* **Unregistered:** make the builder withdrawable by F. Append a positive payment once if weight meets or equals quorum, otherwise discard the payment claim. Clear the slot in either case. A recent full parent finding that cleared slot cannot pay it again. G1897–1920, 1931–1975, 2033–2042 and 2113–2127 pay queued recipients first, sweep only the residual builder balance and remove the consumed prefix. Below quorum the funds stay with the builder, not the fee recipient.
* **Same rule, different cutoff:** U523 mutates `pre` before U579 calls U422. G637–638, 1474–1480 and Z1091–1096, 1469–1476, 1576–1583 therefore read Heze active weight **after** merges, before U601 initializes PQ sets. For 32 slots and 32,001 active ETH, let two active validators with actual and effective 96 and 64 merge at threshold 159. Equality at threshold plus one leaves 159 (U151–163, 229–232). Active weight becomes 32,000. A pending weight of 600 passes at 600 instead of failing at control's 600.01875. This is a threshold calculation, not a constructed block history. The [two totals analysis](2026-12-10-two-totals-at-the-fork.md) distinguishes the later PQ quorum.

## What it means for the spec

**Recommendations only.** Keep the carry at U561–569. Clarify U197–203: a source partial is consumed unpaid, with no churn refund. If owners want to preserve the request instead, reject non-self registration with outstanding partials at H760 and prevent new partials on such sources at the inherited E1939–1950 path. A one-sided guard misses the reverse order. Redirecting across different execution addresses changes who gets paid. For builder votes measured in Heze stake, snapshot the Heze quorum before U523 and use it at U422 rather than letting the merge reprice them.

## Open questions

Should a registration supersede a booked partial, and should the builder cutoff reflect the original Heze electorate or the modified registry? The [fork design](2026-12-11-registration-consolidations-fork-design.md) also discusses early EIP-7251 settlement. None of these alternatives is applied in the draft.
