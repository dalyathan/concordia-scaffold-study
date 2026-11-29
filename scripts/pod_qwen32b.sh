#!/usr/bin/env bash
# Qwen 2.5 32B on an A100 80GB pod, per QWEN32B_PLAN.md. Tune and train only; no test split.
# Copy of scripts/pod_gemma27b.sh (27B) with the model, readout folder (demo_out/qwen32), download and budget (9 GPU-h) changed; no A100 anchor (done for the 27B); no ledger call (it dirtied the tree).
#   cd /workspace/concordia-scaffold-study && nohup setsid bash scripts/pod_qwen32b.sh > logs/qwen32b_pod.out 2>&1 < /dev/null &
# Tokens are read from files and never printed. Each phase skips work already on disk, so the script can be restarted.
set -uo pipefail
cd /workspace/concordia-scaffold-study
M=qwen25_32b
PD=demo_out/qwen32
RES=QWEN32B_RESULTS.md
RJ=demo_out/qwen32b_report.json
BR=qwen32b
export HF_HOME=/workspace/.hf_home HF_TOKEN="$(cat /root/.hf_token)" HF_HUB_ENABLE_HF_TRANSFER=0
export CUBLAS_WORKSPACE_CONFIG=:4096:8 HARNESS_PROVIDER=runpod HARNESS_GPU_USD_PER_HOUR=${GPU_USD:-2.22} PYTHONPATH=concordia:.
PY=.venv/bin/python
B=$(git rev-parse --abbrev-ref HEAD); [ "$B" = "$BR" ] || { echo "STOP: branch is $B, not $BR"; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "STOP: working tree not clean"; git status --short | head; exit 1; }
t0=$(date +%s)
qhash() { find demo_out/qwen -type f -print0 2>/dev/null | sort -z | xargs -0 sha256sum | sha256sum | cut -c1-16; }
HQ=$(qhash)
say() { echo "[$(date -u +%H:%M:%S)] $*"; }
push() { for f in runs/haggling/$M $PD harness/models/$M.yaml $RES $RJ logs/${M}_step4.jsonl; do [ -e "$f" ] && git add -A "$f"; done
         git commit -qm "qwen32b: $1

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SjA2Ux9AEULCBSbbRXi5bL" && git pull -q --rebase --autostash origin $BR && git push -q origin $BR && say "pushed: $1"; }
backup() { HF_HUB_OFFLINE=0 $PY scripts/backup_llama_artifacts.py --model $M > logs/backup-of-qwen32b.out 2>&1 && say "backup ok" || say "BACKUP FAILED (see logs/backup-of-qwen32b.out)"; }

# ---------------- A: GPU, downloads, checks, readout
G=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
echo "$G" | grep -q "A100-SXM4-80GB" || { say "STOP: GPU '$G' is not the A100-SXM4-80GB of the 27B run (DECISIONS.md P29)"; exit 1; }
say "A: GPU $G; downloads"
HF_HUB_OFFLINE=0 $PY -c "from huggingface_hub import snapshot_download as s; print(s('Qwen/Qwen2.5-32B-Instruct', revision='5ede1c97bbab6ce5cda5812749b4c0bdf79b18dd', allow_patterns=['*.json','*.safetensors','tokenizer*','merges.txt','vocab.json']))" || { say "STOP: 32B download failed"; exit 1; }
export HF_HUB_OFFLINE=1
$PY tools/model_checks.py --write --models $M --md /tmp/qwen32b_checks.md || { say "STOP: model check failed"; exit 1; }
grep -E "letter|FAIL|NOT" /tmp/qwen32b_checks.md | head -20
grep -q "NOT CHECKED\|FAIL" /tmp/qwen32b_checks.md && { say "STOP: model check did not pass (letter ids must equal the stored list)"; exit 1; }
mkdir -p $PD
if [ ! -f $PD/memory_smoke.json ] || ! grep -q '"pass": true' $PD/memory_smoke.json; then
  $PY scripts/qwen32b_smoke.py --model $M; rc=$?
  cat $PD/memory_smoke.json 2>/dev/null
  [ $rc -eq 3 ] && { push "memory smoke: out of memory (infrastructure stop; no quantisation allowed)"; say "STOP: OOM in the memory smoke"; exit 3; }
  [ $rc -eq 0 ] || { push "memory smoke failed (exit $rc)"; say "STOP: memory smoke exit $rc"; exit $rc; }
fi
if [ ! -f $PD/probe_train_noprefix.json ]; then
  $PY scripts/llama_readout_probe.py --model $M --split train_other --out probe_train_noprefix.json --threshold 0.95 || { say "STOP: probe crashed"; exit 1; }
fi
grep -q "^assistant_prefix" harness/models/$M.yaml && { say "STOP: the yaml carries a prefix before the unprefixed probe"; exit 1; }
P0=$($PY -c "import json; print(json.load(open('$PD/probe_train_noprefix.json'))['rule_pass'])")
say "unprefixed probe rule_pass=$P0"
if [ "$P0" != "True" ] && ! grep -q '^assistant_prefix' harness/models/$M.yaml; then
  sed -i 's/^verified:/assistant_prefix: "Answer: ("   # QWEN32B_PLAN.md readout rule (as QWEN_PLAN.md): the unprefixed train probe failed (demo_out\/qwen32\/probe_train_noprefix.json)\nverified:/' harness/models/$M.yaml
  $PY tools/model_checks.py --write --models $M --md /tmp/qwen32b_checks_prefix.md || { say "STOP: prefixed model check failed"; exit 1; }
  grep -q "NOT CHECKED\|FAIL" /tmp/qwen32b_checks_prefix.md && { say "STOP: prefixed model check did not pass"; exit 1; }
  $PY scripts/llama_readout_probe.py --model $M --split train_other --out probe_train_prefix_answer.json --threshold 0.95 || { say "STOP: probe crashed"; exit 1; }
  P1=$($PY -c "import json; print(json.load(open('$PD/probe_train_prefix_answer.json'))['rule_pass'])")
  say "prefixed probe rule_pass=$P1"
  [ "$P1" = "True" ] || { push "readout probe: both framings fail the rule; STOP before step 4"; exit 3; }
fi
[ "$(qhash)" = "$HQ" ] || { say "STOP: demo_out/qwen (the 7B readout files) changed"; exit 4; }
push "memory smoke, model check, readout probe (QWEN32B_PLAN.md)"


# ---------------- B: plain free answers, step 4
if ! ls runs/haggling/$M/notes_wrong_rule-train-* >/dev/null 2>&1; then
  [ -f $PD/freegen_check.json ] || $PY scripts/llama_freegen_check.py --model $M || say "plain free-answer check failed (descriptive; continuing)"
  $PY scripts/llama_step4.py --model $M; rc=$?
  push "step 4 (plain, references, prompt arms; train and tune)"
  [ $rc -eq 0 ] || { say "STOP: step 4 exit $rc"; backup; exit $rc; }
  backup
fi

# ---------------- C: step 5 (order and 9 GPU-h stop: G1 change 4)
for f in runs/haggling/none/*.json; do
  git ls-files --error-unmatch "$f" >/dev/null 2>&1 || { mkdir -p demo_out/_dup_refs; mv "$f" demo_out/_dup_refs/; say "moved duplicate reference $f"; }
done
for d in demo_out/adapters_harness/${M}_*; do
  [ -d "$d" ] && [ -z "$(ls -A "$d")" ] && { mkdir -p demo_out/adapters_harness/_failed; mv "$d" demo_out/adapters_harness/_failed/; say "moved empty $d to _failed/"; }
done
$PY scripts/llama_step5.py --model $M --order g27 --budget-stop-h 9 > logs/qwen32b_step5.out 2>&1 &
S5=$!
seen=$(ls runs/haggling/$M | wc -l)
while kill -0 $S5 2>/dev/null; do
  sleep 120
  n=$(ls runs/haggling/$M | wc -l)
  if [ "$n" -gt "$seen" ]; then seen=$n; push "step 5: run records so far ($n files)"; backup
    $PY -c "
import glob, json
rs=[json.load(open(p)) for p in glob.glob('runs/haggling/$M/*.json')]
h=sum((r.get('timing') or {}).get('gpu_seconds') or 0 for r in rs if not r['solver'].endswith('_last'))/3600
print(f'GPU-h so far {h:.2f} of the 9.0 stop')"
  fi
done
wait $S5; rc=$?; say "step 5 exit $rc"; tail -5 logs/qwen32b_step5.out

# ---------------- D: adapter free answers (dropped first under the stop), report
$PY tools/model_report.py --model $M || say "report failed"
LR=$($PY -c "import json; print(format(json.load(open('$RJ'))['lr_choice']['chosen'], '.0e'))" 2>/dev/null)
[ -n "$LR" ] || say "LR empty (report failed?): adapter free-answer checks skipped"
H=$($PY -c "
import glob, json
rs=[json.load(open(p)) for p in glob.glob('runs/haggling/$M/*.json')]
print(sum((r.get('timing') or {}).get('gpu_seconds') or 0 for r in rs if not r['solver'].endswith('_last'))/3600)")
if $PY -c "import sys; sys.exit(0 if float('$H') < 9.0 else 1)"; then
  for s in 0 1 2; do
    A=demo_out/adapters_harness/${M}_claude_examples_n100_lr${LR}_s$s
    F=$PD/freegen_check_${M}_claude_examples_n100_lr${LR}_s$s.json
    [ -d "$A" ] || say "adapter dir missing: $A (free-answer check skipped)"
    [ -d "$A" ] && [ ! -f "$F" ] && { $PY scripts/llama_freegen_check.py --model $M --adapter "$A" || say "free-answer check failed for $A"; }
  done
else say "adapter free-answer checks dropped (budget stop reached: $H GPU-h)"; fi
$PY tools/model_report.py --model $M || say "report failed"
push "step 5 done, free-answer checks, report (tools/model_report.py)"
backup
say "ALL DONE (pod wall-clock $(( ($(date +%s) - t0) / 60 )) min since the driver started)"
