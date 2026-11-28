# G3 review (Opus), test3 look of the targeted experiment (Qwen). Packet /tmp/gate_G3_57402de0. 2026-11-28.
**Verdict: go-with-changes.**
1. Frozen adapters' version says "selected on select_B"; the plan requires select3. Show from records that select3 was used; log; if select_B was used, no-go.
2. "T beats R but not N" wording assumes N beats R (untested); T has about as much no-cost data as R and differs mainly by V; reword ("Claude's examples beat random examples; not shown to beat random examples of the failing type"); add N-R descriptive; N not matched to T's V mix.
3. Failed-preflight policy open (fix-and-resume after other arms' scores are visible): run all preflights first, or freeze that a failure makes the arm permanently missing.
4. Freeze covers less than test2's: add harness/solver.py, harness/modelspec.py, pool3 files, the test files; store HEAD; refreeze after fixes.
5. Wording too general: scope to Qwen 2.5 7B, no-cost regret.
6. Say what the statistics support: permutation on seed means is conditional on these adapters; three-seed bootstrap understates; per-seed pairing is one of six; lead with intervals.
7. Report lacks plan's descriptives: R-A0, T-A0 with intervals, per-seed table in markdown, last-epoch, tune numbers; add or drop from the plan.
8. Bugs: Q4 None scored as no; Q4 predicted vs stated-cost rule but scored vs always-cheapest (assert equal on no-cost); extras_by_seed reads ROOT; --dry exits 0 on problems; run_one config lacks freeze path; adapter "loaded_for" says test2; token without --look silently does nothing; "name variants averaged" wording.
9. Tests stub check/preflight/env/git; add refusals (wrong token, dirty tree, changed frozen file), per-arm commit, preflight failure.
10. Process: token self-asserted; "fresh Claude instances" (plural) vs plan's one request (check log).
Freeze before the look: select3 provenance; R-only wording, scope, N-R; preflight policy; full file freeze + commit; descriptive list; Q4; tests passing on the frozen commit; owner token and pin.
