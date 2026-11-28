# G3 review (Sonnet), test3 look of the targeted experiment (Qwen). Packet /tmp/gate_G3_57402de0. 2026-11-28.
**Verdict: go-with-changes.**
1. Freeze can silently drop arms: tune_record raises on 0 or >1 records and build_freeze treats both as "missing"; no "selected" assert (test2's had one); --freeze should fail unless plain + 3 A0 + 9 T/R/N (or a logged exception list). Check solver names against a committed record.
2. Seed level under-powered and anti-conservative: 27 seed combinations; permutation ignores seed and draw variance; "every seed below" pairs independent draws by index (~1/8 by chance). Fix: state minimum detectable effect; add a conservative seed-level condition (e.g. worst T seed below best X seed); word the interval and p as conditional on these 9 adapters; print every arm's per-seed no-cost numbers.
3. Wording overstates: R_only "adding examples of the failing type helps" is untested (add descriptive N-R and N-A0; restrict to "T beat R"); T vs R mixes aiming with type and V mix; T vs N also means "with half the no-cost data"; pre-state that N_only / neither are likely given tune.
4. H2 near vacuous (+0.10 against regrets of 0.02-0.1): reword "harm above 0.10 coins excluded", show means beside; 30 cells per type.
5. Single-look robustness: freeze what happens if an arm fails preflight (missing, not concluded); no report or score reading until TEST3 LOOK DONE; guard --freeze once test3 records exist; record freeze commit; FILES misses harness/solver.py, harness/modelspec.py, demo/gen/pool3_cells.json; numpy/python versions; tests.
6. Report does not verify what was scored: adapter weight hash vs freeze, preflight < 1e-3, case ids vs frozen cells; exact expected (solver, seed) set.
7. Smaller: gate wording (seed means); two-sided p stated; H3 read beside cheapest and oracle means; extras_by_seed root inconsistency; per-seed pairing is nominal.
Not verified: freeze JSON, draws/labels, tests, evaluate.py, haggling3.py, test3 cells.
