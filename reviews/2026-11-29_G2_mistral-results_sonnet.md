# G2 Mistral tune results: Sonnet (packet /tmp/gate_G2_d5428765)

**Verdict: partly justified.** Claims 1 and 3 hold as in-family descriptions; claim 2 overstated; claim 4 partly supported; claim 5 needs a caveat. Raw records, llama_report.py, the harness and adapters were not in the packet.

1. Claim 2 reads "not shown different" as "equal": written minus wrong rule 0.057 [-0.067, 0.182]; the lesson is significantly worse than the wrong rule (0.216 [0.078, 0.355]); plain shifted two price steps cheaper scores 0.516, better than every prompt arm. Rewrite: prompt gains are not attributable to rule content; a generic downward shift reproduces them. Use a margin before "as much as".
2. The planted failure is one thinly covered case: seed 2 fails it at mass 0.124 yet has no-cost soft regret 0.021; examples-25 passes 4/4. R3 is mechanically right, but "examples do not train in the no-cost case" is unsupported. Check: the planted case's V and grid, nearest training cells, a matched set of high-value no-cost cases.
3. Plain is indistinguishable from uniform and the forced readout is off-distribution for it (unprefixed mass 0.00); agreement 0.48 vs adapters 0.97-0.99 compares a model trained on the readout with one that is not; check the same agreement definition; fix the "Qwen's own free answers" label; free-answer checks are 20 train-family cases.
4. Claim 4: Gemma is imported (other code, A10G) and its wrong rule (0.618) does not match its written rule (0.369); Mistral has no system role and a different trainer. Say "Mistral, Llama and Qwen (harness)", Gemma supporting.
5. In-family fit: 36 of 84 tune tuples also occur in training (0.044 vs unseen 0.078); one draw, three seeds; seed 1 rises after epoch 2. Say "in-family on tune"; confirm select_B is disjoint from tune.
6. Code: train_lora_v2 diff correct; note the different trainer in the four-model table; record timestamps (pod UTC) vs local date.
7. Minor: cheapest-label exactly 0.429 (check degenerate letter distribution); report header names llama_report.py.

Before a test look: a Mistral test plan, G3, owner go, pinned split (test2 reuse justified); hashes of v2, model_report, llama_report, harness, config; adapters by hash, selected vs last decided; comparisons, metric, cluster unit, planted definition, margins; free-answer protocol; the conclusion text fixed first.
