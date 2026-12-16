# LESSONS.md: what we tried

Read this before starting a task. Add an entry whenever an approach is dropped, and whenever an attempt finds
nothing: a zero over a known scope is evidence. Newest first. Link evidence (branch + SHA, CI run, issue); never paste
logs here. Results (analyses, reviews, findings, decisions) are records under [notes/](notes/README.md); an entry
here links the record its attempt left, if any.

## 2026-12-16: filtering global latest votes by a short window

A later duty unique to one continuation can evict an otherwise eligible vote before filtering. A common parent can fix recent duties, but a tie rule still introduces disagreement on delayed delivery. See [local comparisons](notes/analysis/2026-12-16-orbit-local-comparisons.md) at ethlabs-org/consensus-specs@eda0e51e7ff0411b57e2947a285225c4f5ad059a.

## 2026-12-12: deriving the held-advance draws field from the candidate floor (#317)

- Tried: deriving `HeldHeadAdvanceInputs.draws` (`DrawsEndOfCandidates`) from `HeldCandidatesFloor` through
  `CandidatesFillAtEnds`, `DrawsEnd.of_candidates` and `UpgradeDrawsEnd` (#317).
- Scope: FC/HeldHeadAdvance.lean, Totality/CandidateDraws.lean, RunHypotheses.lean, ProposerLookahead.lean,
  RunStep.lean, UpgradePq.lean, DepositPubkey.lean and Bls/Compress.lean at
  ethlabs-org/EthLib@687f94420a5c69bba3c149fc60342b1375db6bd4.
- Yield: the floor already feeds the other half of the split. The remainder holds two PQ hash arms (`proposers`,
  `ptc`) that the library takes as premises, and a `keys` arm that is false at every sync-period end after the
  upgrade, since PQ key fields start with 12 zero bytes and fail BLS `KeyValidate`. Kernel-checked separators; not
  checked as a run.
- Retry of: no.
- Killed by: `draws` is the complement of the floor, and the `keys` arm is unsatisfiable from PQ.
- Worth retrying: yes, as a narrowing once the maintainers rule on restricting `keys` to `fork < .pq` and narrowing
  `draws` to the two hash arms.
- Evidence: the comment on #317 (7653763667).

## 2026-12-12: marking generic transition tests by the test's module (#275)

- Tried: telling generic transition tests apart by the decorated test function's `__module__`, so the approved
  `yield_fork_meta` preparation hook registers XMSS keys only for them (#275).
- Scope: the `yield_fork_meta` hook in consensus-specs `tests/core/pyspec/eth_consensus_specs/test/context.py` at
  pq-orbit@21ca930a0599526d6db3088a7ceca726ab2e9909.
- Yield: decorators hide the original module, so the check also prepared native PQ fixtures that deliberately leave
  validators unregistered.
- Retry of: no.
- Killed by: the native registration scenarios need their own pre-state preparation.
- Worth retrying: no. The generic tests' multi-pair fork metadata marks the boundary; native PQ tests use one pair.
- Evidence: the comment on #275 (7649817971); branch `swarm/pq-orbit-transition-vectors` at 6b8fa2e12, where the
  seven existing PQ transition cases stay enabled.

## 2026-12-12: discharging the pin's core-ledger law from the run-bound ledger at pin prices (#270)

- Tried: discharging `PinCoreLedgerLaw`, restricted to `t ≤ epoch(last)`, from `Run.CoreLedger` (L8(i′), #270).
- Scope: FastConfirmation/PinJustifiedPq.lean, FastConfirmation/CoreChain.lean, Consensus/AttestingSets.lean,
  Transition/Requests.lean, Transition/Withdrawals.lean and Transition/EpochUpdates.lean at
  ethlabs-org/EthLib@cd145dc6550eba04360c36c405e4c8295e30b8d6.
- Yield: the law priced admissions and displacements at `pinPrice ≥ EB_S`, but a matured partial withdrawal can lower
  an entrant's EB from 2,048 to 64 ETH between the split and its update. On mainnet at depth 4, eight such entrants
  cost 512 ETH in the ledger and 16,384 ETH at pin prices, against a 10,240 ETH budget. Traced through the
  definitions; reachability from genesis is not shown, so it is recorded as a conditional separator for admissions.
- Retry of: no.
- Killed by: no term in the law charged EB falls between the split and the update.
- Worth retrying: done. The integrator ruled route 1 (price at update-input EB, with a net signed balance bridge on
  the balance side), now EthLib PR #40; the bridge is owed by L11 (#165).
- Evidence: the comment on #270 (7641855667) and the ruling (7641945510).

## 2026-12-11: assembling the PQ pin (FCR leaf L8(iv)) from the two-branch term and the sibling laws

- Tried: assembling `JustifiedPinned` at PQ (L8(iv), #181) from the ruled two-branch term and the sibling laws as
  #190 and #192 state them.
- Scope: FC/PinJustified.lean, CheckpointConsistency.lean, QuorumReserve.lean, QuorumDrift.lean,
  HistoricalSigners.lean, CoreWindow.lean, CoreReserves.lean, ReceiverExits.lean and Consensus/AttestingSets.lean at
  ethlabs-org/EthLib@9a3ae25d461703aa287857b36018a807afa67ae9.
- Yield: the drift obligation is `Σ_C − Σ_P + 3·(stake_P(V) − stake_C(V ∩ core_C)) + 3·stake_C(prevCore_C \ core_C \ V)
  ≤ R`. Departure credit refills the entry budget on both branches, so the premises support
  `6·(o + d·c) + 6·envelope` (147,456 + 21,504·d ETH on mainnet), not the single envelope ruled. Net admissions don't
  bound displaced members or entrants displaced again. At d = 256 the supported term is 115% of today's 80% margin.
  Separates as arithmetic; not checked as a run.
- Retry of: yes, the third attempt at L8 and the first on the split route.
- Killed by: departure credit on both branches charged against one envelope, and no displacement law.
- Worth retrying: yes, once the maintainers pick a term or a depth cap and #190 states the total-admitted form with
  the displacement half.
- Evidence: the blocked status on #181 (comment 7626843476).

## 2026-12-11: the cross-branch PQ exit envelope (FCR leaf L8(iii)) from the tight exit bound

- Tried: generalising the tight exit-reserve bound's source to the split state and applying it on each branch
  (L8(iii), #192).
- Scope: ExitReserveBound.lean, ReceiverExits.lean, CoreReserves.lean, CoreDrift.lean and the departure queue laws at
  ethlabs-org/EthLib@9a3ae25d461703aa287857b36018a807afa67ae9.
- Yield: the source is already generic (`Run.exitReserveWithin_le_tight` takes any source a run reaches). But the
  tight bound keeps a legacy-cohort term, a total cap that must hold on the whole run from Electra (the upgrade carries
  its old exit queue), and post-booking balance rise: an exiting consolidation target can be booked at 32 ETH and reach
  2,048 ETH effective. So unslashed departures are not bounded by `3,072·d + 16,384` ETH from the PQ cap alone.
- Retry of: yes, a deliberate retry of the L8 reduction.
- Killed by: inherited queue capacity, legacy cohorts and post-booking rise, which no term charges.
- Worth retrying: yes, once those charges are stated as envelope terms or premises, or allocated to the balance reserve.
- Evidence: the blocked status on #192 (comment 7626709738).

## 2026-12-11: deriving the PQ pin's membership half (FCR leaf L8) on the ruled route

- Tried: deriving the membership half of the PQ pin (L8, #181) on the ruled route, through `setting_runs_of_call`,
  the CoreWindow core-chain bounds, the L9 producers and the ExitReserveBound envelope.
- Scope: FC/PinJustified.lean, QuorumReserve.lean, QuorumDrift.lean, CoreWindow.lean, CoreReserves.lean,
  ExitReserveBound.lean and ReceiverExits.lean at ethlabs-org/EthLib@d4a2fe3215e0e99a9e7315d7bbdd7f41a1a75ccc.
- Yield: the cross-branch split exists at PQ. The core term is 73,728 + 10,752·d ETH on mainnet: below the vote
  margin for realistic cores at d = 4 and d = 256, above it for a 6,144 × 32 ETH core (where the theorem is vacuous).
  The core-chain laws stop at `c + 4` from one source on one branch, so the pin's depth needs new per-branch laws, and
  the ruled term charges only the counted branch's admissions. Not checked as a run.
- Retry of: yes, a deliberate retry of the earlier L8 entry on the restated route.
- Killed by: missing depth-`d` per-branch core-chain laws and the cross-branch PQ exit envelope.
- Worth retrying: yes, split into leaves: the per-branch core-chain law, `coreTurnoverNext`, the cross-branch exit
  envelope, and the restatement with its assembly.
- Evidence: the blocked status and the usefulness check on #181 (comments 7626007960 and 7625837906).

## 2026-12-11: deriving the justified pin at PQ (FCR leaf L8) from the headline's premises

- Tried: deriving `JustifiedPinned` at PQ (L8, #181) from the headline's premises, through the PQ signer lemma, the
  CoreDrift turnover bounds, the L9 producers and the ExitReserveBound envelope.
- Scope: FC/PinJustified.lean, PinDriftBound/*, QuorumReserve.lean, CoreDrift.lean, CoreWindow.lean, CoreReserves.lean,
  ExitReserveBound.lean and HistoricalSigners.lean at ethlabs-org/EthLib@d4a2fe3215e0e99a9e7315d7bbdd7f41a1a75ccc.
- Yield: the pin reduces to one PQ drift inequality. Its membership half has bounds, but `pinReserve` has no core term
  to absorb them: one `update_core` can admit 8,192 + 512 ETH of entrants that no term charges. Its balance half has no
  PQ law, because `PinDriftBound` is fixed to forks before Glamsterdam. Not checked as a run.
- Retry of: no
- Killed by: the statement's reserve, and the missing PQ balance-drift laws.
- Worth retrying: yes, after the reserve is restated with a core term and a slashed-stake alternative, and once the PQ
  balance drift is a named premise or proved (L11).
- Evidence: the blocked status on #181 (comment 7625260039).

## 2026-12-11: deriving the caller's epoch-window read (FCR leaf L2) with only the anchor guard

- Tried: deriving `CallerEpochWindowsRead` (L2, #159) from the headline's premises with only the anchor guard
  `anchorBlock.slot ≤ first`.
- Scope: FC/RootViability.lean, FC/WindowReads.lean and FC/EpochWindowCoverage.lean at
  ethlabs-org/EthLib@6d2fbc5710e43dc4114d9860b638f7dc56574d92 and add5e171a.
- Yield: the guarded form can fail on a constructed state. When the head's chain has no block in the window's epoch,
  the window's shuffling sources are held states that no block ran past the epoch's start, and their epoch transition
  can throw: if every validator was activated by epoch A and has its exit epoch at A + 2, `pqProposerCandidates` is
  empty and the proposer draw throws `noCandidates`. This is a conditional separator, not a trace from genesis: on
  minimal an exit started in A takes effect at A + 5 at the earliest, so a reachable trace would book the exits by A − 3.
  Written out in PQ-FORK; not kernel-checked.
- Retry of: no
- Killed by: held states whose epoch transition no block ran.
- Worth retrying: no in that form. The premise now also takes an `origin` block of the window's epoch below the head,
  which its only reader supplies, and is proved (EthLib PR #14).
- Evidence: EthLib PR #14, swarm/pq-ring-fcr-l2@f979fb16a; PQ-FORK "`CallerEpochWindowsRead` is proved for windows
  that the head's chain reaches".

## 2026-12-11: proving the caller's near-window counts (FCR leaf L4) from the run premises

- Tried: proving `NearWindowCounts` (L4, #161), the caller-side `ShufflingSourcesAdvance`, from the run premises of
  `confirmedWalk_end_on_honest_heads_pq`.
- Scope: FC/HistoricalCoverage.lean, FC/WindowReads.lean, FC/ConfirmedCalls.lean, FC/HistoricalAnchor.lean,
  Totality/RunStep.lean and Checkpoints.lean at ethlabs-org/EthLib@6d2fbc5710e43dc4114d9860b638f7dc56574d92.
- Yield: L4 is the caller-side twin of L3's reduction (entry below). A later block on the head's chain covers the
  window; a head behind an epoch start with no later block needs PQ epoch totality from a held head state, which no
  premise or theorem gives at the pin. No counterexample.
- Retry of: no (independent of the L3 attempt, same wall).
- Killed by: the missing PQ epoch totality for held states.
- Worth retrying: yes; the maintainers' ruling on #160 adds the named premise `HeldHeadEpochTotal`, which L4 now reads,
  and #168 proves it.
- Evidence: the blocked status on #161 (comment 7623283332).

## 2026-12-11: proving the head-weight ceiling (FCR leaf L6) at PQ from the run premises

- Tried: proving `CheckpointHeadWeightCeiling (2 * 10 ^ 17)` (L6, #163) at PQ from the run premises of
  `confirmedWalk_end_on_honest_heads_pq`, through the attesting-set size and the effective-balance cap.
- Scope: FC/HonestHeads.lean, HeadTotality.lean, ForkChoice/Head.lean, ForkChoice/Handlers.lean and
  Transition/Block.lean at ethlabs-org/EthLib@6d2fbc5710e43dc4114d9860b638f7dc56574d92.
- Yield: the active half follows from the core's size and the cap, but `HeadWeightAtMost` also counts every
  equivocator the store knows. From PQ an attester slashing checks only XMSS signatures against registered keys, so it
  can add any registered validator, and no premise caps the registry's total stake (24,415 validators at 8,192 ETH
  exceed the 2·10^17 Gwei cap; only the ether supply, which the model does not bound, rules that out). Not a checked
  counterexample: a concrete signed run is out of reach.
- Retry of: no
- Killed by: the equivocator arm of `HeadWeightAtMost`, which the weak-head test does not read from PQ.
- Worth retrying: yes, after narrowing `HeadWeightAtMost` from PQ to active validators (then L6 reduces to L7), or
  under a named supply premise (an owner's go under the PQ-FORK rule).
- Evidence: the blocked status on #163 (comment 7623276028); file and line references there are at the pin.

## 2026-12-11: proving the receiver's committee-window read (FCR leaf L3) from the run premises

- Tried: proving `ReceiverCommitteeWindowsRead` (L3, #160) from the run premises of `confirmedWalk_end_on_honest_heads_pq`.
- Scope: FC/WindowReads.lean, FC/HistoricalCoverage.lean, BlockStates.lean and Totality/RunStep.lean at
  ethlabs-org/EthLib@6d2fbc5710e43dc4114d9860b638f7dc56574d92.
- Yield: the read reduces exactly to the receiver-side `ShufflingSourcesAdvance`. When a later block exists on the
  head's chain, that block's held transition covers the window. When the head itself is older than the window slot's
  epoch (missed proposals at an epoch start, an ordinary honest case), it needs PQ epoch totality from a held head
  state, which no premise or theorem at the pin gives. No counterexample either: a concrete signed run is out of reach.
- Retry of: no
- Killed by: the missing PQ epoch totality for held honest states.
- Worth retrying: yes, once held honest states are proved to advance through epoch starts, or under a restated L3
  with one named run premise (an owner's go under the PQ-FORK rule).
- Evidence: the blocked status on #160 (comment 7623099301); file and line references there are at the pin.

## 2026-12-11: builder preregistration tests inside the builder-deposit test file

- Tried: keeping the builder preregistration tests in `test_process_builder_deposit_request.py`, next to the deposit
  tests they grew out of.
- Scope: `tests/core/pyspec/eth_consensus_specs/test/pq/block_processing/` at ethlabs-org/consensus-specs `pq-orbit`
  0dbf77001 (task #13).
- Yield: `--reftests` wrote 0 `builder_preregistration_request` cases. The reftest generator takes the handler from
  the test file's name, so the three old tests wrote cases with no state under `builder_deposit_request` instead.
- Retry of: no
- Killed by: the generator's file-name convention; the tests moved to their own
  `test_process_builder_preregistration_request.py`, which writes 12 minimal and 9 mainnet cases.
- Worth retrying: no; any new operation's tests need a file named after its handler to produce reference tests.
- Evidence: ethlabs-org/consensus-specs#6, work/13-builder-prereg-reftests@e9b63524b, landed on `pq-orbit` as
  1fb77aee4 and 0baaf2e94.

## 2026-12-11: applying the orbit reward scale on the base reward in one place

- Tried: `get_flag_index_deltas` taking its base reward from `get_attester_base_reward`, so the orbit scale C / K sits on
  the base reward and the final orbit loop goes.
- Scope: `get_flag_index_deltas` in specs/_features/pq/beacon-chain.md at
  ethlabs-org/consensus-specs@6ece4b7bb46878364564bfba8528c0cb104136f3.
- Yield: about 6 lines shorter, rounding changes only; but C / K then sits inside the uint64 product
  `base_reward * weight * unslashed_participating_increments`, which overflows once candidates fall to 8 ETH or less
  (16 ETH from about 408M ETH staked), and has only 13× headroom at today's stake.
- Retry of: no
- Killed by: overflow arithmetic; owner decision (fradamt) to keep the two-place scaling.
- Worth retrying: no; dividing by `WEIGHT_DENOMINATOR` first still overflows near 1 ETH and rewrites the Altair formula.
- Evidence: notes/analysis/2026-12-10-rewards-and-issuance.md

## 2026-12-11: the item 1 block-packing test on the mainnet preset

- Tried: running the test of a block with one attester slashing and `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` includable single attestations on both presets.
- Scope: `test/pq/unittests/test_block_attestations.py`, test states built by `with_custom_state`.
- Yield: on mainnet, 1,024 signatures must fit in at most `MAX_ATTESTATIONS_PQ` (16) attestation data, and the data of one slot holds only that slot's attesters. That needs at least 64 attesters a slot, so at least 2,048 validators. The test helpers hold 1,024 XMSS keys, and keys 512 to 767 are the builders'. On minimal, a state of 1,024 validators with no builders gives 1,024 single attestations from one epoch against a cap of 128, so the test runs there only.
- Retry of: no
- Killed by: the number of test keys (`helpers/xmss_pubkeys.bin`).
- Worth retrying: yes, if the test keys are extended to 2,048 or more.
- Evidence: ethlabs-org/consensus-specs@e8606a18868a32b4ca1a4decb98e1e8fed57bdea

## 2026-12-11: searching Grandine for new spec problems

- Tried: reading Grandine's Gloas code against pq-orbit for spec gaps, beyond the client issues the review records.
- Scope: specs/_features/pq/ at 7122a2a9d, grandinetech/grandine@51e86ee4d (develop).
- Yield: no new spec problem. The open findings on the epoch before the upgrade and on the signature-cache wording cover what Grandine meets. Naming PTC assignments in the restored cache rule would close one more reading.
- Retry of: no
- Killed by: nothing dropped; a zero over this scope.
- Worth retrying: once Grandine has Heze.
- Evidence: notes/reviews/2026-12-11-grandine-client-review.md

## 2026-12-11: labelling validator entities without an API key

- Tried: labelling validator entities by withdrawal address from public sources without an API key.
- Scope: Dune Spellbook's entity lists (withdrawal credentials and depositor addresses), and the MigaLabs and beaconcha.in entity APIs.
- Yield: Spellbook's lists label about 4% of active stake by withdrawal address. The MigaLabs and beaconcha.in entity APIs need keys. Public execution RPCs refuse historical (archive) state and rate-limit large batches, so code classes were read at `latest`.
- Retry of: no
- Killed by: coverage.
- Worth retrying: yes, with a keyed label source, to split Lido by operator and join multi-address entities (Coinbase, Binance, BitMine).
- Evidence: notes/analysis/2026-12-11-low-registration-fork.md (Method, "Entities").

## 2026-12-11: checking stake-proportional proposer selection on a small registry

- Tried: testing `get_beacon_proposer_indices` against stake shares on a registry of 40 candidates.
- Scope: the proposer draw, outside a leak (#23).
- Yield: none; the walk without replacement favours heavy candidates by about 1/Σ(b/8,192), 11% at 40 candidates and
  0.02% at mainnet size, so stake shares are the wrong expectation for a small registry.
- Retry of: no
- Killed by: comparing runs against the exact expectation.
- Worth retrying: no; compare against the exact expectation (`proposer_bias.py`), not stake shares.
- Evidence: notes/analysis/2026-12-11-core-orbit-incentive-gaps/proposer_bias.py

## 2026-12-11: PTC seats as Bin(32, v_slot) over each slot committee's stake share

- Tried: modelling a staker's PTC seats as a binomial over each slot committee's stake share, mixed over committees.
- Scope: compute_ptc at PTC_SIZE_PQ 32 on the core plus orbit.
- Yield: seat variance 7.2 against 5.6–5.9 in spec runs; tails 17+ about 3x too high.
- Retry of: no
- Killed by: spec runs (randao.py); Bin(32, v) with v the share of attesting stake fits, as ptc-at-32 found.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-11-core-and-orbit-steering/out/randao_check_r1.txt

## 2026-12-11: costing RANDAO steering as best-of-2 gain against a full withheld block

- Tried: comparing E[max of two draws] − mean with the whole block's value.
- Scope: orbit draw steering by the last proposer of an epoch.
- Yield: said steering never pays; wrong, since the proposer sees both outcomes and withholds only when it pays.
- Retry of: no
- Killed by: same-family review.
- Worth retrying: no; use the net value of the withhold-when-it-pays rule.
- Evidence: notes/analysis/2026-12-11-core-and-orbit-steering/randao_model.py

## 2026-12-11: giving validators outside the core the core's expected leak

- Tried (on paper, modelled): two ways to give validators outside the core the core's expected leak: the scaled leak of
  ethlabs-org/consensus-specs@968fe4d994b3c914702c9f47aaa6f0a014361ded, and a sticky miss, which scores a validator every
  epoch with the status seen at its last draw.
- Scope: `get_inactivity_penalty_deltas` and `process_inactivity_updates` as they apply outside the core.
- Yield: both match a validator offline throughout. Both overcharge intermittent downtime: the scaled leak 13–26× at 10%
  downtime, the sticky miss 44–108×. The sticky miss also charges one missed draw 0.13–1.4% of stake.
- Retry of: partly (the scaled leak is the 2026-12-10 entry "a scaled inactivity leak for the orbit").
- Killed by: analysis.
- Worth retrying: only with a rule that does not treat one sampled miss as C/K misses in a row.
- Evidence: notes/analysis/2026-12-11-leak-core-and-orbit.md

## 2026-12-11: one cached total, rebuilt from the upgraded state

- Tried: rebuilding a client's one cached total from the upgraded state at F as the whole port.
- Scope: a replayed pyspec chain across the upgrade, with the client's values in place of the spec's.
- Yield: churn, quorum and slashings match the spec; every reward departs at F's first block with attestations.
- Retry of: no
- Killed by: replaying a spec chain with the client's values.
- Worth retrying: no; keep two totals.
- Evidence: notes/analysis/2026-12-10-two-totals-at-the-fork.md

## 2026-12-10: mutation testing the attesting-set rules, and fast-confirmation tests that cover nothing

- Tried: 71 single-line mutants of the core, orbit, upgrade, reward, fork-choice, gossip and weak subjectivity rules,
  each a plausible client mistake, run against `test/pq`, the full suite and every generated vector.
- Scope: `specs/_features/pq/` at ethlabs-org/consensus-specs@c058680a1 (an ancestor of `pq-orbit`), rerun on
  `pq-orbit` as tests were added.
- Yield: 16 mutants survived every test and vector at c058680a1, none of them equivalent. Tests added on `pq-orbit`
  kill 12 of them, each through its own test (the last six at
  ethlabs-org/consensus-specs@a04235c400846a5032011160afabd641892332a3). One is moot: the proposer boost and reorg
  thresholds it mutated were taken from the attesting set of the wrong epoch, and core-only fork choice removed that
  line. Three were never rerun and probably still survive: the proposer's inclusion reward scaled by the current
  epoch's orbit instead of the attestation's target epoch (`process_attestation`), the attesting set fixed before
  pending deposits, consolidations and effective-balance updates (`process_epoch` order), and gossip ignoring a
  target one epoch before the head state's instead of two (`validate_beacon_attestation_gossip`). The inherited
  fast-confirmation tests reach none of the mutants: nine fail on the unmutated spec at cfb86f3eb, and
  `test_will_current_target_be_justified_fails_with_new_validator_activated_in_head_state` hangs (no result within
  45 minutes), so they check nothing after their failing assert.
- Retry of: no
- Killed by: nothing dropped; new tests closed 12 of the gaps, and the three above are open.
- Worth retrying: yes, for the three open mutants, and after each spec change to these rules; first make the
  inherited fast-confirmation tests pass or mark them with a reason, since a mutant behind them cannot be caught.
- Evidence: ethlabs-org/consensus-specs@a04235c400846a5032011160afabd641892332a3

## 2026-12-10: the orbit's target votes in FFG

- Tried: justification weighing core and orbit target votes against the attesting set's stake.
- Scope: specs/_features/pq/beacon-chain.md, weak-subjectivity.md, fork-choice.md (fast confirmation).
- Yield: a cross-epoch safety term C/3 + X − (R_a + R_b)/3, a redraw alone could flip justification, RANDAO bias of FFG
  weight, and a weak subjectivity formula that did not hold (true period 2.3 days against 4.9 in the bad case), for 0.2%
  of finality weight.
- Retry of: no
- Killed by: analysis; owner decision (fradamt) for core-only FFG,
  ethlabs-org/consensus-specs@613c2731b1b628b2378683d36da1854f73db39fd.
- Worth retrying: only if the orbit becomes a large share of stake, and then with a churn-limited orbit.
- Evidence: notes/analysis/2026-12-10-core-only-finality.md

## 2026-12-10: orbit votes in fork choice while justification is on time

- Tried: counting latest messages of J's and J+1's attesting sets from the justified state while J+1 is at least the
  current epoch, J's core otherwise, plus a core-only mode while J is before the upgrade.
- Scope: specs/_features/pq/fork-choice.md; ethlabs-org/consensus-specs@b8aec8595bdd56ed534af60e3d4f9534b0b26acb,
  ethlabs-org/consensus-specs@77470ef41068cf5eaacebfc69e3334333aa192fd.
- Yield: sound, but three counting modes and a boost-denominator gap for about 0.2% of weight.
- Retry of: no
- Killed by: owner decision to simplify (fradamt), ethlabs-org/consensus-specs@b9cc5af44ab45b7ab5765ef34f42bac7a51295ad.
- Worth retrying: maybe, if aggregation makes the orbit heavy.
- Evidence: notes/analysis/2026-12-10-core-only-finality.md

## 2026-12-10: fast confirmation with the orbit's weight as margin

- Tried (on paper): keep the attesting set in the FFG estimate and require 3·support ≥ 2·total + orbit weight.
- Scope: two `will_*` overrides in fork-choice.md.
- Yield: sound and two lines, but gives up the orbit's share of margin and needs a proof sentence.
- Retry of: no
- Killed by: preference for counting the same set as justification.
- Worth retrying: yes, as a simplification if clients find the exact overrides costly.
- Evidence: notes/analysis/2026-12-10-core-only-finality.md

## 2026-12-10: a scaled inactivity leak for the orbit

- Tried: multiplying the orbit's inactivity score changes and penalty by candidates / orbit size, with a drawn miss
  charged on its score less the extra raise.
- Scope: rewards and inactivity in beacon-chain.md;
  ethlabs-org/consensus-specs@968fe4d994b3c914702c9f47aaa6f0a014361ded.
- Yield: matches the core's loss in expectation but lumpy (the unluckiest 1% lose 1.9–4.4× a core validator's loss in a
  week-long stall); plain scaling made one missed draw cost r² core misses; liveness gain 0.01 days at a 0.2% orbit
  share.
- Retry of: no
- Killed by: core-only finality: the orbit cannot stall finality, so the leak has nothing to heal there.
- Worth retrying: only together with orbit-in-FFG.
- Evidence: notes/analysis/2026-12-10-core-only-finality.md, notes/analysis/2026-12-10-rewards-and-issuance.md

## 2026-12-10: dropping pre-upgrade latest messages at the upgrade's first tick

- Tried: discarding Heze latest messages when epoch F starts.
- Scope: fork choice while the justified checkpoint is before F.
- Yield: removes phantom weight, not missing voters; lets F's first proposer orphan an honest F−1 block holding every
  vote.
- Retry of: no
- Killed by: pyspec runs on minimal.
- Worth retrying: only as part of an upgrade-epoch weighting rule. The trial rules drop pre-F votes from F's second
  slot, and that drop is what lets half of slot 40's core move the head to a late sibling. The current
  recommendation, no special rule, keeps pre-F votes; the owner's choice is still open
  (notes/analysis/2026-12-11-upgrade-epoch-fork-choice-weights.md).
- Evidence: notes/analysis/2026-12-10-upgrade-boundary.md

## 2026-12-10: proposer boost alone during the upgrade epoch

- Tried (on paper): ignoring votes in F and letting proposer boost decide.
- Scope: fork choice while the justified checkpoint is before F.
- Yield: every F slot reorgable by its proposer.
- Retry of: no
- Killed by: analysis of earlier runs.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-upgrade-boundary.md

## 2026-12-10: weighing upgrade-epoch votes by their target checkpoint state

- Tried: F votes count with the core and balance of their own target state.
- Scope: ethlabs-org/consensus-specs@6348a63442c063bf2d9da4d4975cc463e0ebceb8.
- Yield: follows the chain on honest cases, but a sibling-only merge or registrant inflates one branch (head taken at
  F's second slot in runs).
- Retry of: no
- Killed by: independent replay.
- Worth retrying: no; superseded by target membership at justified balances.
- Evidence: notes/analysis/2026-12-10-upgrade-boundary.md

## 2026-12-10: the intersection rule for upgrade-epoch votes

- Tried: count only validators in both the justified core and the target's core, at the justified balance.
- Scope: ethlabs-org/consensus-specs@d05f24e2e344c54473b48b24816dd76e32cc8952.
- Yield: closes inflation, but opens branch loss (one 60 ETH vote took the head), committee redraws, and a phantom lock
  when the justified core leaves.
- Retry of: yes, of the target-state rule
- Killed by: independent replay.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-upgrade-boundary.md

## 2026-12-10: ranking the core of the epoch after the upgrade anew

- Tried: computing F+1's core fresh at the upgrade from its own candidates, with no entry budget.
- Scope: compute_upgrade_attesting_set in fork.md.
- Yield: F+1 activators took seats without the budget: a single activator tied at the cut in 11 of 24 runs, one above
  the cut in 24 of 24.
- Retry of: no
- Killed by: pyspec runs; replaced by ethlabs-org/consensus-specs@5c920fa96b49ebfc7a82ab1d47891960170ab6fc and
  ethlabs-org/consensus-specs@0067c1d0b230c8ff7331807c8918615a0167fd30.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-core-entry-and-churn.md

## 2026-12-10: restarting the consolidation queue at the upgrade

- Tried: resetting both exit and consolidation queues, as at Electra.
- Scope: upgrade_to_pq; ethlabs-org/consensus-specs@aa323d486d26045a5cc906a0b6e465b4eae69064.
- Yield: a post-upgrade consolidation became withdrawable before an unregistered source and was swept, moving nothing.
- Retry of: no
- Killed by: review; reverted for the consolidation queue in
  ethlabs-org/consensus-specs@8044f561268c099f66e5a1c2068cbc721a00da29.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-upgrade-boundary.md

## 2026-12-10: core ties broken by validator index

- Tried: ranking equal effective balances by lower index.
- Scope: get_core_rank, compute_upgrade_attesting_set.
- Yield: lowest indices first for every freed seat; a tied core closed to everyone else at its balance.
- Retry of: no
- Killed by: the orbit-seed tiebreak, ethlabs-org/consensus-specs@a8b0e5ed63eca81e03eada2e77130bee3a79f6e1.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-core-entry-and-churn.md

## 2026-12-10: no core entry during a leak, without exception

- Tried: blocking all entrants during an inactivity leak.
- Scope: update_core.
- Yield: a core emptied by the leak would justify with no votes (its total floors at one increment).
- Retry of: no
- Killed by: ethlabs-org/consensus-specs@fb9dcbd93c0e8ef0cc79ff45448fc05afc2089df.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-core-entry-and-churn.md

## 2026-12-10: a 0x02 switch request that raises the stored cap to 8,192

- Tried: an EIP-7251 source = target request from a 0x02 validator writes MAX_EFFECTIVE_BALANCE_PQ into credential bytes
  1–2.
- Scope: switch_to_compounding_validator in beacon-chain.md.
- Yield: the only way to grow an existing 0x02 validator in place after the fork; about 51 Python lines.
- Retry of: no
- Killed by: non-owners can send the request for 276.7k ETH (StakeWise v4 validators managers, EigenPod proof
  submitters), and a repeated 0x01 switch lands at 8,192; owner decision.
- Worth retrying: only gated to the withdrawal address's owner, if in-place growth is asked for.
- Evidence: notes/analysis/2026-12-10-maxeb-8192.md,
  ethlabs-org/consensus-specs@d1489dc92eec10e29cee6a36396e52656879ae1b

## 2026-12-10: a stored cap range down to 32 ETH

- Tried: honouring stored maximums in [32, 8,192].
- Scope: get_max_effective_balance.
- Yield: lets a deposit choose a low sweep threshold.
- Retry of: no
- Killed by: Heze ignores the bytes, so a validator at 2,048 with a low stored value would have its excess swept without
  exit churn at the fork.
- Worth retrying: no; lower thresholds belong to EIP-8148.
- Evidence: notes/analysis/2026-12-10-maxeb-8192.md,
  ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8

## 2026-12-10: a uniform MaxEB of 8,192 for every 0x02 validator

- Tried: raising the cap for all compounding validators.
- Scope: MaxEB mechanism.
- Yield: the smallest change (about 5 lines), no credential changes.
- Retry of: no
- Killed by: about 4.2M ETH of 0x02 stake would stop being skimmed at 2,048 without asking; runs against EIP-8148.
- Worth retrying: yes, as the fallback if the smallest diff matters more.
- Evidence: notes/analysis/2026-12-10-maxeb-8192.md

## 2026-12-10: EIP-8148 or a sticky cap as the way to raise MaxEB

- Tried: costing both mechanisms.
- Scope: MaxEB mechanism.
- Yield: EIP-8148 shares the storage; the sticky cap makes "consolidate past 2,048" automatic.
- Retry of: no
- Killed by: EIP-8148 needs an EL system contract and a new request type, and clamps at 2,048; the sticky cap writes
  credentials on deposits and consolidations (which breaks per-epoch deposit precomputation) and was dropped from
  EIP-7251 in 2024.
- Worth retrying: EIP-8148 yes if Hegotá schedules it (widen its clamp); the sticky cap no.
- Evidence: notes/analysis/2026-12-10-maxeb-8192.md

## 2026-12-10: MaxEB 4,096 with a 6,144-seat core

- Tried: comparing 4,096 against 8,192 on the core plus orbit.
- Scope: MAX_EFFECTIVE_BALANCE_PQ.
- Yield: more equal committees (effective committee size 194 against 141).
- Retry of: no
- Killed by: the core can hold only 57.6% of stake; at equal stake, theft, griefing and reorgs are much worse, the core
  freezes and churn is 25–37% slower.
- Worth retrying: only with a core of 8,192 and an orbit of 1,024, and still worse at the plateau.
- Evidence: notes/analysis/2026-12-10-maxeb-8192.md

## 2026-12-10: comparing caps with the attacker at equal vote share

- Tried: comparing MaxEB 4,096 and 8,192 with the attacker's share as a share of the vote.
- Scope: reorg study and set-design comparison.
- Yield: 4,096 looked 8× safer.
- Retry of: no
- Killed by: at 4,096 a quarter of the vote is a much smaller attacker in stake; at equal stake 4,096 is 2.4–78× worse.
- Worth retrying: no; compare at equal stake.
- Evidence: notes/analysis/2026-12-10-committee-security.md

## 2026-12-10: drawing slot committees by stake

- Tried: balanced and stake-weighted slot draws, with and without replacement.
- Scope: committee sampling model only (no spec).
- Yield: weighted draws make per-slot risk independent of MaxEB (ex-post reorgs at a third: about 6,100 to about 1 a
  year at MaxEB 16,384 on a 4,096 core).
- Retry of: no
- Killed by: not adopted; theft, griefing and ex-ante reorgs follow vote share and do not change.
- Worth retrying: yes, if MaxEB above 8,192 or a smaller core is wanted.
- Evidence: notes/analysis/2026-12-10-committee-security.md

## 2026-12-10: 64 attestation subnets with every validator node subscribed to all

- Tried: keep 64 subnets, no aggregation, and force subscribe-all so every node with validators sees every vote.
- Scope: attestation subnets in p2p-interface.md.
- Yield: the same bytes as one topic; 64 meshes each busy one slot an epoch; with small sets half the subnets stay empty
  and one client's mesh-delivery penalty hits every peer; nodes without validators see about 3% of votes.
- Retry of: no
- Killed by: comparison of layouts and client scoring code; replaced by one subnet,
  ethlabs-org/consensus-specs@5fac263895bd28b68420eeada66c3fb91f806e44.
- Worth retrying: no, unless aggregation returns.
- Evidence: notes/analysis/2026-12-10-networking-and-block-limits.md

## 2026-12-10: verifying BLS deposit signatures under PQ

- Tried: keeping the BLS deposit-signature check for BLS-named new validators.
- Scope: apply_pending_deposit, process_builder_deposit_request.
- Yield: protected nothing against the threat; with 36-byte signing roots it failed every honest signature and dropped
  pending deposits' funds.
- Retry of: no
- Killed by: follow-upstream rule; ethlabs-org/consensus-specs@2f7a0fe3575a70c84f05786593cbd05a8f6520b9.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-keys-and-registration.md

## 2026-12-10: Altair weights with the sync share unpaid

- Tried: 14/26/14/2/8 with SYNC_REWARD_WEIGHT kept and unpaid.
- Scope: incentivization weights.
- Yield: issuance at 432/448 (about 61.7/64) of the curve; proposers at 54/448 instead of 8/64.
- Retry of: no
- Killed by: owners chose 15/27/14/8, ethlabs-org/consensus-specs@cf229747eaf8424d2b26a0a2f5a34e2b04272f9e.
  Re-decided as 15/26/15/8 on 2026-12-11, ethlabs-org/consensus-specs@2bd5af7172e96eff235714486e67532d2408b818.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-rewards-and-issuance.md

## 2026-12-10: flag shares against the current epoch's attesting set

- Tried: the inherited get_flag_index_deltas denominator.
- Scope: get_flag_index_deltas.
- Yield: participation share above 1 after an orbit redraw; full participation missed the curve by up to +4.08% from
  epoch to epoch.
- Retry of: no
- Killed by: issuance replay; fixed in ethlabs-org/consensus-specs@6a1619b433320f25002455f1b5e4faad15f01ecb.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-rewards-and-issuance.md

## 2026-12-10: dual dynasty on the core plus orbit

- Tried: a stake-drawn attesting set switched on finality, with two thirds of both dynasties needed to justify across a
  switch.
- Scope: estimate only, about 520–650 spec lines replacing about 420.
- Yield: each switch drops 9–46% of fork-choice weight about 37 times a day; a third of a dynasty backs 10–72% less ETH
  than a third of the core; no stall rule.
- Retry of: no
- Killed by: size, client risk, and no gain over core-only FFG.
- Worth retrying: with EIP-8453 at a later fork.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md

## 2026-12-10: plain stake-weighted sampling instead of core plus orbit

- Tried: one set of about 8,192 drawn by stake each epoch, with no core and no orbit.
- Scope: model at several MaxEB values and populations.
- Yield: 60–90 lines shorter; 0.2–0.8M ETH less slashable stake at MaxEB 8,192; at 4,096 the worst-pair bound falls to
  0.6M.
- Retry of: yes (of the 2026-12-08 sampling entry)
- Killed by: finality would depend on consolidation.
- Worth retrying: at a later fork, if the draw threshold at 8,192 signers is observed below about 3,000 ETH.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md

## 2026-12-09: top N with a paid reserve and attester records

- Tried: the top 2^14 by effective balance sign; everyone else stays active and is paid 9/10 of attestation pay;
  per-validator attester records with pruning.
- Scope: the spec line before core plus orbit (about 310 spec lines of set and reserve code).
- Yield: idle holders earned 9/10 of the 56/64 that attestation flags pay, 78.75% of a signer's consensus pay, with no
  duty; the reserve held 21.5% of stake at the Hegotá forecast; an effective-balance freeze, refunds and closed
  activations existed only to protect reserve pay.
- Retry of: no
- Killed by: criticism of pay for no work; the uniform orbit pays for work at the same expected rate,
  ethlabs-org/consensus-specs@d7bf14425f2fdc3c8660312a5f0c42647027f1e9.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-10-keys-and-registration.md

## 2026-12-09: late registration after the fork

- Tried: keeping unregistered validators active and letting them register later, with a finality gate on candidacy and
  proposing.
- Scope: specs/_features/pq/fork.md, registration processing in beacon-chain.md.
- Yield: three self-contained pieces; not restored.
- Retry of: no
- Killed by: owners' decision to end registration at the fork and exit unregistered validators, as EIP-8530 does.
- Worth retrying: yes, if the registration window proves too short for a large class of stakers.
- Evidence: notes/analysis/2026-12-10-keys-and-registration.md

## 2026-12-09: merging validators that share an XMSS key (shared-key rule)

- Tried: Heze accepts a key already registered by a validator with the same credentials; the fork merges validators with
  that key.
- Scope: Heze registration check, PQ fork merge (branch pq-fast/heze-shared-pq-key).
- Yield: no EL contract change needed.
- Retry of: no
- Killed by: upstream #5976 does the same without a shared proof of possession at leaf 0 and lets 0x01 sources merge;
  owner decision to follow upstream.
- Worth retrying: yes, as the fallback if #5976's contract change misses the Heze freeze.
- Evidence: notes/analysis/2026-12-10-maxeb-8192.md

## 2026-12-09: uniform dynasties

- Tried: 8,192 validators drawn uniformly, redrawn at each finalization, pay scaled by validators over seats.
- Scope: model on the snapshot; spec size estimated.
- Yield: exact incentives, but slashable stake 1.2M (100k validators) / 0.38M (310k) against 13.5M / 11.3M; effective
  slot committee 16 / 6; draws that cannot finalize cannot be replaced.
- Retry of: no
- Killed by: economic finality and slot security.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md

## 2026-12-09: core plus orbit on attester records

- Tried: the core and orbit built on the existing attester records, with reserve pay removed.
- Scope: one branch, pq-fast/gloas-min-orbit-v2.
- Yield: works, but its orbit admitted unfinalized late registrants (two-key equivocation), and the records machinery
  stayed.
- Retry of: no
- Killed by: the fixed ring of per-epoch sets with an accumulating entry budget (about 265 fewer lines, estimate).
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md,
  ethlabs-org/consensus-specs@f5eee22652ef471bddc96d899d7d4c77276da4d9

## 2026-12-09: fixed orbit schedule and slower orbit rotation

- Tried: one turn per period from a hash (±20 lines), and holding each orbit for k epochs.
- Scope: one sketch branch with the full minimal suite; analysis for slower rotation.
- Yield: a fixed schedule removes 2–6% pay variance but lets nodes sleep between turns; slower rotation gains no safety
  and raises variance by √k.
- Retry of: no
- Killed by: weaker deterrent to going offline; no gain.
- Worth retrying: a fixed schedule only if missed proposals become penalized.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md,
  ethlabs-org/consensus-specs@161ab5022b8976e32557ad4a497678f070bdfe23

## 2026-12-09: free refill of freed core seats

- Tried: seats freed by exits or slashings refill at no charge; only displacement metered.
- Scope: update_core, get_core_entry_churn_limit.
- Yield: a 32-ETH exit could seat up to 8,192 ETH outside the weak subjectivity accounting.
- Retry of: no
- Killed by: ethlabs-org/consensus-specs@413a4c0762daefa632f9af453c5b374b7d0954e7 (fund freed seats with the balance
  that left).
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-core-entry-and-churn.md

## 2026-12-09: banking every departed balance during a leak

- Tried: keeping all departed core balance in the entry budget through a leak.
- Scope: update_core.
- Yield: the first healthy epoch could admit everything that left over the leak.
- Retry of: no
- Killed by: ethlabs-org/consensus-specs@ded0319a712e475e2fe21a33473ff10299a91ce5 (cap the bank at
  MAX_EFFECTIVE_BALANCE_PQ).
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-core-entry-and-churn.md

## 2026-12-09: block caps other than 1,024 signatures

- Tried: 1,536 and 2,048 (more catch-up), and 896 and 832 (smaller blocks).
- Scope: MAX_ATTESTATION_SIGNATURES_PER_BLOCK.
- Yield: larger caps give 2.9–3.9 MB blocks beyond the simulated pass and no FFG gain past four slots a block; smaller
  caps change slow-node p99 by less than run-to-run noise at 1,894 B.
- Retry of: no
- Killed by: inclusion model and propagation simulation.
- Worth retrying: 896 or 832 as a fallback if devnets show pressure.
- Evidence: notes/analysis/2026-12-10-networking-and-block-limits.md

## 2026-12-09: naming the two meanings of "active" apart

- Tried: separate accessors for the attesting set and for proposer candidates.
- Scope: accessors in beacon-chain.md.
- Yield: dropped for redefining get_active_validator_indices as the attesting set, so inherited callers change with no
  edits; inline predicates in clients remain a risk.
- Retry of: no
- Killed by: the smaller diff.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-client-traps-at-the-fork.md

## 2026-12-09: modelling PTC capture as Bin(128, W) over the slot committee's attacker share W

- Tried: mixing a binomial over the committee's attacker weight.
- Scope: committee-security figures for the PTC.
- Yield: 3,400 PTC majorities a year for a third of stake at 8,192.
- Retry of: no
- Killed by: independent re-check: compute_ptc walks the committee in order with acceptance b/8,192, so seats follow
  Bin(128, v); about 106 a year.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-committee-security.md

## 2026-12-09: a slot-committee majority as the "local reorg" event

- Tried: counting slot majorities as reorgs (the model of an earlier public MaxEB note).
- Scope: reorg rates by MaxEB.
- Yield: 8 a year for a third of stake at 8,192.
- Retry of: no
- Killed by: the ex-ante reorg needs only about a third of the vote and succeeds about half the time at 33% in any
  design.
- Worth retrying: no; use ex-ante and ex-post events.
- Evidence: notes/analysis/2026-12-10-committee-security.md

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

## 2026-12-08: stake-weighted seats in slow dynasties

- Tried: 10,000 stake-weighted seats, 1/128 replaced per finalization, seats voting in FFG and fork choice.
- Scope: a full branch stack on the earlier PQ base (+551 spec lines for the seat layer).
- Yield: fits the signature budget; seat weight differs from stake, so fork choice, fast confirmation and builder
  payments need overrides; worst-case weak subjectivity about 1.5 days; reward rules either charge 1.4–1.5 ETH per dark
  tenure or let offline keys keep 82–98% of income.
- Retry of: no
- Killed by: owners' decision for top N (2026-12-08).
- Worth retrying: with EIP-8453 dynasties at a later fork.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md,
  ethlabs-org/consensus-specs@a38431bc77fa069b20ffd3a39b82b4684f80c4db

## 2026-12-08: per-epoch stake-weighted and τ-weighted sampling

- Tried: drawing signers each epoch with p = b/T, counted at their own stake or at max(b, τ).
- Scope: model on the snapshot; no branch.
- Yield: slashable floor 9% (own stake) or about 11–12% (τ) of stake at the Hegotá forecast, against 26% for top N.
- Retry of: no
- Killed by: owners' decision (counting by seats pays stakers who lower economic finality; own-stake sampling gives them
  no influence).
- Worth retrying: own-stake sampling only, at a later fork with observed consolidation (see the 2026-12-10 entry).
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md

## 2026-12-08: the reserve stored as not yet active, and per-validator attester epoch lists

- Tried: two encodings of top N's attesting set: reserve validators as never activated, and two per-validator epoch
  lists.
- Scope: two branches (+110/−3 and +49 over the record design).
- Yield: the first could not let the reserve propose or be slashed; the second read better but was larger.
- Retry of: no
- Killed by: the attester record list, later replaced by core plus orbit.
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md,
  ethlabs-org/consensus-specs@56f16e2a6ca5b0cbb8ccffbe60ff75b4cb8410db

## 2026-12-07: top N with rotation through churn

- Tried: each epoch the longest-serving signer swaps with the next reserve validator, charged to spare consolidation
  churn.
- Scope: one function, process_registry_updates (+46/−2 spec lines), plus a simulation on the snapshot.
- Yield: median first turn 3–14 months; signing stake about 55% lower over two years; former idle validators up to
  90–100% of active stake.
- Retry of: no
- Killed by: owners' rejection (too slow, halves signing stake).
- Worth retrying: no.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md,
  ethlabs-org/consensus-specs@567e23bdcf7d52bac113e2a2ca583ea9c1fd5775

## 2026-12-07: one voting committee per slot

- Tried: only committee 0 of each slot votes; finality weighed against each epoch's voters.
- Scope: a branch on Heze, +661/−155 spec lines.
- Yield: works, but not accountable across epochs; a 25% attacker in 2,048-ETH keys holds a third of voters about 310
  epochs a year.
- Retry of: no
- Killed by: owners chose an accountable capped set.
- Worth retrying: only if accountable finality is given up.
- Evidence: notes/analysis/2026-12-10-attesting-set-alternatives.md,
  ethlabs-org/consensus-specs@56a40f703fec133d574ec97095ea7b31deb4f0a6

## 2026-12-07: concatenating aggregators on upstream's subnets

- Tried: upstream's 16 subnets with aggregators whose "aggregate" is the committee's raw XMSS signatures concatenated.
- Scope: networking layout without leanVM.
- Yield: no compression; each extra aggregator per committee adds a full copy (6.5 MB a node a slot with 2, 12.6 MB with
  4, against 3.0–3.8 MB on one topic).
- Retry of: no
- Killed by: byte model with simulated gossip copy factors.
- Worth retrying: only with real aggregation (leanVM).
- Evidence: notes/analysis/2026-12-10-networking-and-block-limits.md
