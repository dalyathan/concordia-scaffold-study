# G1 Mistral plan: Sonnet (packet /tmp/gate_G1_ac044fdb)

**Verdict: go-with-changes.** A faithful replication with readout rule and predictions frozen before data. The reviewer reported reading only the five markdown files, so code (item 2) was not checked.

1. The inherited crash rule (restart once) contradicts NEW_MODEL_RULES rule 12 (report, never rerun). Pick one; a restart only for demonstrably infrastructural crashes, logged.
2. Rule 10 asks for free-answer regret; the plan has agreement only. Add it descriptively or log the deviation.
3. The 20-case probe is weak per type; M1 (mean) and the decision (mean or type floor) can disagree. Score M1 on the mean only, report the type floor separately; keep the framing-confound label if a prefix is used.
4. A framing failure shows only at tune time inside step 4; check tune mass before the arm loop, or accept the waste.
5. SentencePiece prefix tokenisation: recheck the letter ids after "(" if the prefix is used.
6. Folding the system sentence into the user turn confounds the prompt arms and the plain-to-adapter gap; state it; record where the template places the text.
7. The predictions used the test2 looks; the 13 items are correlated, so do not aggregate a calibration claim.
8. Thin power: non-rejection is "not shown"; the lr rule uses select_B.
9. M4 is scored by its own point definition, not R2's test; say so.
10. Minor: "pinned pinned commit" typo (packet only); rely on the rule-1 download check for the access claim; confirm the 5 GPU-h stop counts Mistral records; the 3.5 GPU-h estimate has little margin.

Before any test look: a new test plan (test2 reuse stated or new cells); arms and adapters by hash; R1-R5 and planted conditions fixed after tune G2; readout fixed; report written, tested on synthetic records and frozen; G3, the owner's go, the pin.
