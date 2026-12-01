# G2 review: live market rehearsal (Sonnet), 2026-12-01
Packet: /tmp/gate_G2_market_cbbddb91. **Verdict: partly justified.** Numbers in the report match the records checked (R1); several note sentences are worded too strongly; stage setup needs freezing.
Could not verify: gen_cases.render, floor.py, tests, the "100 solved examples" figure, the 0.1 tolerance declaration, whether `opening` changes the prompt.
1. "In almost any phrasing" too strong: 15 stated-cost rows, all ours; "either line", Spanish and words rest on one row each. Say "in all 15 of our rehearsal phrasings", or add phrasings written by others.
2. "Believes it" misleads: the true cost is never in the prompt (R9/R10 = R1/R8 relabelled); the prompt says stated costs are true; plain also drops; against a rule-seller LoRA's offer of 1 at true cost 2 is rejected. Reword; no "learned trust".
3. "Treats an asking price like a cost" is a mechanism claim from one row (R17); rival: copies the salient or last number (consistent with R19, R23, R21). Check non-cost numbers; on stage say "in our one test".
4. "Takes the last number" rests on R22 and R24; rival: prefers the last line or last number token; check reversed order. Say "in both our tests".
5. No-cost note incomplete: "best" is under the prompt's 1-5 prior while game costs are 1-2 (2 is then always accepted by a rule-seller); R13 margin thin. Add the basis; say "usually 2 in our 4 no-number inputs".
6. Timing measured on the A40 while the plan's stage path is the A10G; excludes network and 300-character lines. Freeze stage hardware and re-time, or say "on our rehearsal GPU".
7. Rehearsal used opening 0 and one seller; stage varies both. Rerun key rows over 5 openings x 3 sellers.
8. P2 handled loosely; 0.1 tolerance cannot catch subtle loading errors; record that it was widened after the failure; rerun at 1e-6 if the stage is on the A10G.
9. Smaller: plain's top pick is often a near-tie and puts 10-36% outside the letters; single seed; "display only" good; R11 key duplication disclosed.
Freeze before stage: stage GPU and re-timing; code commit (rehearsal at bc50a6a vs stage 277226f); notes wording 1-5; no promises about volunteer input; RECORDED fallback if latency > ~4 s; a presenter rule for surprises ("this is one live case"); remove belief language.
