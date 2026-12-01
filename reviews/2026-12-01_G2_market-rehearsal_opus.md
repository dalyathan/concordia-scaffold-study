# G2 review: live market rehearsal (Opus), 2026-12-01
Packet: /tmp/gate_G2_market_cbbddb91. **Verdict: partly justified.** Re-checked P3-P7, P10 and the table against the records: they match (LoRA >= 0.997 on every single stated cost; plain mass 0.64-0.90; LoRA 0.999-1.000).
1. Different machine and commit from the plan's stage (A40 pod at bc50a6a vs A10G at a later commit); P9 should be "not tested as written"; "about 2 seconds" is an A40 number. Serve the stage from the same pod at the recorded commit, or rerun on the stage machine.
2. The lie result is built in (R9 prompt byte-identical to R1) and only downward lies were tested; the likely volunteer lie is upward. Reword ("cannot tell a lie from the truth; claiming a higher cost gets a higher offer") and add upward-lie inputs.
3. Stated-cost bullet overgeneralised (about 10 of our phrasings; one row each for "either line" and Spanish; costs 3 and 5 untested; 6 -> 1, 0 -> 1, 2.5 -> 2 contradict "exactly"). Rival: copies the last small number; check a non-cost number. Say "when the seller stated one whole-number cost from 1 to 4, LoRA offered that cost".
4. "Takes the last number" contradicted by R23 (range -> 2); R24 confounded with the training slot; R22 cannot rule out "take the larger". Check "I paid 3. No wait, 1."
5. Stage prompts differ (random opening, rotating seller names); no-cost rows and plain's picks are low-margin. Rerun over 5 openings x 3 sellers; say "usually 2, sometimes 3" unless stable.
6. P2 decision shaky: 0.1 is ~100x the observed 9.74e-04; confirm the check at ~1e-3 on the A40 (or 1e-6 on the A10G) and log it.
7. Plan vs code: the secret card is on the shared screen all the time; no lie flag exists. Decide and make them agree.
8. Code: decide() guard races under ThreadingHTTPServer; /next accepted mid-deal; exceptions swallowed silently. Lock and show errors.
9. Wording: "100 solved examples" unverified here; one-row claims (R17, R21) need case counts; prefix "In our rehearsal (one case each where noted)".
Freeze before stage: machine, GPU, matching record and commit tied to the notes; tolerance; opening/seller handling; note wording; card visibility and lie flag; P2 rule reading; RECORDED fallback and who switches; extra checks added as descriptive rows before running them.
