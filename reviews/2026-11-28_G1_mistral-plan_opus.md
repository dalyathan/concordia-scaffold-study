# G1 Mistral plan: Opus (packet /tmp/gate_G1_ac044fdb)

**Verdict: go-with-changes.** Faithful copy of the Qwen protocol; problems are a rules conflict, a backup schedule against rule 2, and thinly tested report code. No GPU cost to fix. Not verified: the frozen llama_report.py, drivers, probe scripts, harness, the three-model table, the lock file, the letter ids in context.

1. Crash rule (restart once) contradicts rule 12 (report, never rerun). Pick one in the plan.
2. Backups only after step 5 break rule 2; `_failed/` is never collected. Back up after each run (or use a volume), collect `_failed/`, push records after each step.
3. The wrapper test does not check what the plan claims: it never calls model_report.main, never tests Llama, never compares files; the Mistral test runs with no records so M2-M13 paths are skipped; risk that R.main reconfigures and writes Llama data under a Mistral heading. Add real-shaped records for every M path, call main for both models in scratch, assert R.MODEL after main, guard scratch.
4. Scoring: M11 counts case rows, not seeds; M13 does not restrict to the chosen lr and passes with missing seeds; M12/M13 use agreement on parsed answers only (report both); M1 key and type should be pinned in a test.
5. Rule 10: free-answer regret missing.
6. Rule 11 coverage is a statement, not a table; select_B coverage unchecked. Commit both before step 5.
7. SentencePiece: report mass on space-prefixed letter pieces descriptively; make sure the pod rerun writes answer_letter_token_ids to `verified`.
8. Minor: download both weight formats (~29 GB) unless allow_patterns; Gemma column A10G vs A40 labelling; backup docstring; plan typo; confirm the 5 GPU-h stop counts only Mistral.

Before any held-out look: which set (test2 reuse justified, or fresh); readout; adapters by sha, never `_last`; missing-seed rule; report hashes and synthetic tests; R1-R5 as worded at G2; pins; G3 and the owner's go.
