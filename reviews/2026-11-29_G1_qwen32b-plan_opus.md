# G1 blind review, Qwen 2.5 32B plan (Opus). Packet /tmp/gate_G1_21fa5bf4

**Verdict: go-with-changes.** Two blocking defects in the driver (download call; readout rule as coded), the rest medium or low. Packet code sat flat at the folder root.

1. Blocking: download call uses `commit_pin=` (should be `revision=`); confirm modelspec/Backend passes the YAML pin as revision.
2. Blocking: the YAML already contains `assistant_prefix`: (a) the "unprefixed" probe may run prefixed; (b) if it passes nothing removes the line, so later arms keep a prefix the rule says they should not have; (c) if it fails, the `grep -q '^assistant_prefix'` guard skips the whole prefixed branch (no prefixed model check or probe before step 4). Q32-1 becomes unscorable or biased. Fix: delete the line from the YAML so the driver adds it by sed as in the 7B/27B runs; check probe_train_noprefix.json records an empty prefix.
3. High (not verifiable): readout-folder routing: the 27B needed a wrapper and a hash test; the driver passes no --out-dir; if `qwen*` maps to the 7B folder, files frozen by an earlier look could be overwritten (rule 14). Fix: pass the folder explicitly or prove the routing; add a before/after hash check on demo_out/qwen/.
4. Medium: branch and tree not checked: the same pod repo ran the 27B on another branch; push() would commit to the wrong branch. Fix: assert branch = qwen32b and a clean tree at the top of the driver.
5. Medium: Q32-10 does not match the smoke (two forward/backward passes, no optimizer step). Write down how Q32-10 is scored before data (suggestion: true if the smoke passes and the first examples-100 epoch finishes without OOM). Risk is allocator fragmentation over hundreds of steps; read peak memory from nvidia-smi in the monitor loop.
6. Medium: budget undercounted (reviewer believed `*_last` records and smoke, probes, download, idle are excluded): include `_last` records, print pod wall-clock beside measured GPU time.
7. Medium (design): 32B vs 7B confounds size with prefix framing (and GPU); Q32-3 near-certain and weakly informative. Fix: pre-register a descriptive secondary readout scoring plain, written rule and wrong rule on tune in both framings (about 0.1-0.2 GPU-h); restate that examples-100 reaching the floor is not a finding and 7B/32B differences are descriptive at one recipe.
8. Low: examples-25 will probably be uninformative again (patience 2 schedule); say up front it cannot support an N=25 claim either way.
9. Low: GPU check `A100`+`80GB` accepts PCIe and SXM4; pin `A100-SXM4-80GB`; confirm the 27B record's SKU.
10. Low: empty LR silently skips adapter free-answer checks (log it); commit trailer; make sure model_checks re-checks the `verified` field rather than trusting it.

Checked OK: smoke parity path, fp32 LoRA parameters, non-reentrant checkpointing, exit 3 on OOM, path-check stop, letter ids 64-68, 64 layers / hidden 5120.

Freeze before any later test look (none in this plan): commit pin and GPU SKU string logged from the loaded config; the prefix decision and both probe JSONs by hash; lr choice and selected epoch per seed with adapter sha256 manifest; eligible arms (last-epoch adapters and arms scored after a stop stay out of test, rule 16); report and scoring code by hash tested on synthetic records; test predictions committed alone; comparator labelling; headroom clause and coverage limitation; G3 and the owner's explicit go.
