# G2 Mistral tune results: Opus (packet /tmp/gate_G2_d5428765)

**Verdict: partly justified.** Numbers match the report and R1-R5 follow from the tables; points 1, 4 and 5 are worded too strongly or incompletely. Not verified: llama_report.py, harness, records, tests, Llama/Qwen results.

1. Point 1 omits a second planted failure: seed 1 also fails planted-high (mass 0.817, top option 4). State both, the pass criterion and the optimal option; note seed 1 stopped at epoch 2; note planted no-cost is a near-tie (0.2-coin gap), so it costs little regret.
2. Point 4 ("examples train in") contradicts the frozen primary verdict; label it R3-secondary with the confounds (36/84 shared tuples, 0.044 vs 0.078; Gemma imported on A10G; framing differs; Mistral uses trainer v2). "Three of four" holds on point estimates only.
3. Point 2 understates: the wrong rule beats the lesson (0.216 [0.078, 0.355]) and ties the written rule; a content-free two-step shift scores 0.516; the written rule's slope on stated cost 0.137 [-0.152, 0.588] does not exclude 0. Write "no evidence of rule content; gains consistent with offering lower".
4. Point 5: the plan's prefix tokenisation check and space-prefixed letter mass are not in the report; an unprefixed mass of exactly 0.000 may be a "▁"-piece artefact. Report them (CPU) and the plain:noprefix train record.
5. Report labels: "Regret of Qwen's own free answers", "Checks added after the Qwen G2 review", the llama_report.py markers. Override in model_report.py, not the frozen file.
6. Point 3 scope: 20 train-family cases x 5 orders; adapters trained with the prefix generate without it; parse rate 0.96 for plain and seed 2; plain letter-parsed agreement 0.64 (n 64).
7. Intervals bootstrap cases, not seeds (0.008-0.111) or the training draw; 19 clusters undercover.
8. Trainer change: sound; but a restart after a parity stop is not an infrastructure crash under the crash rule, so call it a logged deviation; bf16 logits quantised at about 0.125 nats affects all arms alike.
9. Add R1 (close to uniform, -0.122 [-0.282, 0.066]) and R5 (unresolved, straddles 0.05).

Code: M1-M13 scoring correct (M11 seeds, M13 exactly three adapters, range precedence). Before a test look: which split, justified; hashes (v2, model_report, llama_report, config with prefix, model commit, lock with sentencepiece, harness commit); adapters by hash (selected epochs 5/2/5, not _last); primary quantity and rules incl. planted handling; predictions first; bootstrap settings; name variants (1-14 excluded); G3 and the owner's go.
