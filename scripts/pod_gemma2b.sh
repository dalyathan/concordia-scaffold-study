#!/usr/bin/env bash
# Gemma 2 2B on the A40 pod, per GEMMA2B_PLAN.md (a copy of scripts/pod_mistral.sh with the model, probe folder, trainer and budget changed). Tune and train only; no test split.
#   cd /workspace/concordia-scaffold-study && nohup setsid bash scripts/pod_gemma2b.sh > logs/gemma2b_pod.out 2>&1 < /dev/null &
# Tokens are read from files and never printed: /root/.hf_token, /root/.gh_token (git credential helper set up earlier).
# Phases (each skips work already on disk, so the script can be restarted):
#   A download check + model check; readout probe by the rule fixed in advance (prefix only if the unprefixed probe fails)
#   B plain free-answer check; step 4 (stops itself if plain tune mass < 0.9); push; backup
#   C step 5 with a backup/push after every new run record; free-answer checks on the chosen lr's three examples-100 adapters; report; push; backup
set -uo pipefail
cd /workspace/concordia-scaffold-study
M=gemma2_2b
PD=demo_out/gemm
RES=GEMMA2B_RESULTS.md
RJ=demo_out/gemma2b_report.json
export HF_TOKEN="$(cat /root/.hf_token)" HF_HUB_ENABLE_HF_TRANSFER=0
export CUBLAS_WORKSPACE_CONFIG=:4096:8 HARNESS_PROVIDER=runpod HARNESS_GPU_USD_PER_HOUR=0.60 PYTHONPATH=concordia:.
PY=.venv/bin/python
say() { echo "[$(date -u +%H:%M:%S)] $*"; }
push() { for f in runs/haggling/$M $PD harness/models/$M.yaml $RES $RJ logs/${M}_step4.jsonl; do [ -e "$f" ] && git add -A "$f"; done
         git commit -qm "gemma2b: $1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SjA2Ux9AEULCBSbbRXi5bL" && git pull -q --rebase origin gemma2b && git push -q origin gemma2b && say "pushed: $1"; }
backup() { HF_HUB_OFFLINE=0 HF_HUB_ENABLE_HF_TRANSFER=0 $PY scripts/backup_llama_artifacts.py --model $M > logs/backup-of-gemma2b.out 2>&1 && say "backup ok" || say "BACKUP FAILED (see logs/backup-of-gemma2b.out)"; }

# ---------------- A
say "A: download check"
$PY -c "import sentencepiece" 2>/dev/null || $PY -m pip install -q sentencepiece==0.2.0 2>/dev/null || uv pip install -q --python $PY sentencepiece==0.2.0 || { say "STOP: sentencepiece install failed"; exit 1; }
HF_HUB_OFFLINE=0 $PY -c "from huggingface_hub import snapshot_download as s; print(s('google/gemma-2-2b-it', revision='299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8', allow_patterns=['*.json','*.safetensors','tokenizer*']))" || { say "STOP: download failed (Gemma licence on the token?)"; exit 1; }
export HF_HUB_OFFLINE=1
$PY tools/model_checks.py --write --models $M --md /tmp/gemma2b_checks.md || { say "STOP: model check failed"; exit 1; }
grep -E "letter|FAIL|NOT" /tmp/gemma2b_checks.md | head -20
grep -q "NOT CHECKED\|FAIL" /tmp/gemma2b_checks.md && { say "STOP: model check did not pass"; exit 1; }
if [ ! -f $PD/probe_train_noprefix.json ]; then
  $PY scripts/llama_readout_probe.py --model $M --split train_other --out probe_train_noprefix.json --threshold 0.95 || { say "STOP: probe crashed"; exit 1; }
fi
P0=$($PY -c "import json; print(json.load(open('$PD/probe_train_noprefix.json'))['rule_pass'])")
say "unprefixed probe rule_pass=$P0"
if [ "$P0" != "True" ] && ! grep -q '^assistant_prefix' harness/models/$M.yaml; then
  sed -i 's/^verified:/assistant_prefix: "Answer: ("   # GEMMA2B_PLAN.md readout rule: the unprefixed train probe failed (demo_out\/gemm\/probe_train_noprefix.json)\nverified:/' harness/models/$M.yaml
  $PY tools/model_checks.py --write --models $M --md /tmp/gemma2b_checks_prefix.md || { say "STOP: prefixed model check failed"; exit 1; }
  grep -q "NOT CHECKED\|FAIL" /tmp/gemma2b_checks_prefix.md && { say "STOP: prefixed model check did not pass"; exit 1; }
  $PY scripts/llama_readout_probe.py --model $M --split train_other --out probe_train_prefix_answer.json --threshold 0.95 || { say "STOP: probe crashed"; exit 1; }
  P1=$($PY -c "import json; print(json.load(open('$PD/probe_train_prefix_answer.json'))['rule_pass'])")
  say "prefixed probe rule_pass=$P1"
  [ "$P1" = "True" ] || { push "readout probe: both framings fail the rule; STOP before step 4"; exit 3; }
fi
push "readout probe and model check (GEMMA2B_PLAN.md readout rule)"

# ---------------- B
if ! ls runs/haggling/$M/notes_wrong_rule-train-* >/dev/null 2>&1; then
[ -f $PD/freegen_check.json ] || $PY scripts/llama_freegen_check.py --model $M || say "plain free-answer check failed (descriptive; continuing)"
$PY scripts/llama_step4.py --model $M; rc=$?
push "step 4 (plain, references, prompt arms; train and tune)"
[ $rc -eq 0 ] || { say "STOP: step 4 exit $rc"; backup; exit $rc; }
backup
fi

# ---------------- C
for f in runs/haggling/none/*.json; do   # step 4 rewrites the model-free references; keep the committed copy (DECISIONS.md M5)
  git ls-files --error-unmatch "$f" >/dev/null 2>&1 || { mkdir -p demo_out/_dup_refs; mv "$f" demo_out/_dup_refs/; say "moved duplicate reference $f"; }
done
for d in demo_out/adapters_harness/${M}_*; do   # crash rule (GEMMA2B_PLAN.md crash rule): a run dir with no adapter files is moved aside, logged
  [ -d "$d" ] && [ -z "$(ls -A "$d")" ] && { mkdir -p demo_out/adapters_harness/_failed; mv "$d" demo_out/adapters_harness/_failed/; say "moved empty $d to _failed/"; }
done
$PY scripts/llama_step5.py --model $M --budget-stop-h 3 > logs/gemma2b_step5.out 2>&1 &
S5=$!
seen=$(ls runs/haggling/$M | wc -l)
while kill -0 $S5 2>/dev/null; do
  sleep 120
  n=$(ls runs/haggling/$M | wc -l)
  if [ "$n" -gt "$seen" ]; then seen=$n; push "step 5: run records so far ($n files)"; backup; fi
done
wait $S5; rc=$?; say "step 5 exit $rc"; tail -5 logs/gemma2b_step5.out
$PY tools/model_report.py --model $M || say "report failed"
LR=$($PY -c "import json; print(format(json.load(open('$RJ'))['lr_choice']['chosen'], '.0e'))" 2>/dev/null)
for s in 0 1 2; do
  A=demo_out/adapters_harness/${M}_claude_examples_n100_lr${LR}_s$s
  F=$PD/freegen_check_${M}_claude_examples_n100_lr${LR}_s$s.json
  [ -d "$A" ] && [ ! -f "$F" ] && { $PY scripts/llama_freegen_check.py --model $M --adapter "$A" || say "free-answer check failed for $A"; }
done
$PY tools/model_report.py --model $M || say "report failed"
push "step 5 done, free-answer checks, report (tools/model_report.py)"
backup
say "ALL DONE"
