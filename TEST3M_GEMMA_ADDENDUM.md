# TEST3M_GEMMA_ADDENDUM: changes for the Gemma 2B test3 look after its G3 confirmation (2026-11-29 ~08:35 UTC, before any Gemma 2B test3 score)

TEST3M_PLAN.md and tools/test3m_report.py are frozen by the Mistral look (NEW_MODEL_RULES rule 14), so the Gemma 2B changes are written here and in a new wrapper, tools/test3m_report_g.py; both are hashed into demo/gen/test3m_freeze_gemma2_2b.json. Reviews: reviews/2026-11-29_G3_gemma2b-freeze_{sonnet,opus}.md. Decision: DECISIONS.md O5. These changes were made before any Mistral test3 result was read.

1. **Owner's go:** DECISIONS.md O1 (the owner's words answered the plan for one look each for Mistral and Gemma 2B) covers this look; this confirmation is the G3 it was conditional on. The look is launched with exactly `--lock-token G3-OWNER-GO:2026-11-29-overnight` and `HARNESS_PIN_REF=scorer-pin-1`, checked by hand.
2. **Readout gate:** TEST3M_PLAN.md change 2 (every model arm, all and no-cost cases) supersedes the earlier "on the rule's cases" bullet; a gate failure makes every Gemma rule "not concluded", leaves P4-P6 unscored, and is followed by no rerun and no change of prefix.
3. **K1 note** is model-specific: plain Gemma 2B is better than uniform on tune (-0.224 [-0.389, -0.071]) but far above the references, so K1's comparator is weak; the Gemma limitations sentence (lr chosen on seed 0 and at the grid's bottom; seeds 1-2 selected at the last epoch; seed 2's select_B not monotone; the prefix; predictions partly pre-tune) is printed with the rules.
4. **Report checks:** exactly one test3 record per model-free reference (path and sha256 printed); P10 counts distinct failing seeds.
5. **Order:** the Gemma 2B look runs after the no-cost training (nothing else in the repo meanwhile), with HF_HOME=/workspace/.hf_home.
