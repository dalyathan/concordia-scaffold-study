#!/usr/bin/env bash
# Gemma 2 27B on an A100 80GB PCIe pod, per GEMMA27B_PLAN.md with its changes after G1 (DECISIONS.md P27). Tune and train only; no test split.
# Copy of scripts/pod_gemma2b.sh with the model, readout folder (demo_out/gemm27), GPU check, memory smoke, A100 anchor, run order and budget changed.
#   cd /workspace/concordia-scaffold-study && nohup setsid bash scripts/pod_gemma27b.sh > logs/gemma27b_pod.out 2>&1 < /dev/null &
# Tokens are read from files and never printed. Each phase skips work already on disk, so the script can be restarted.
set -uo pipefail
cd /workspace/concordia-scaffold-study
M=gemma2_27b
PD=demo_out/gemm27
RES=GEMMA27B_RESULTS.md
RJ=demo_out/gemma27b_report.json
BR=gemma27b
export HF_HOME=/workspace/.hf_home HF_TOKEN="$(cat /root/.hf_token)" HF_HUB_ENABLE_HF_TRANSFER=0
export CUBLAS_WORKSPACE_CONFIG=:4096:8 HARNESS_PROVIDER=runpod HARNESS_GPU_USD_PER_HOUR=${GPU_USD:-1.19} PYTHONPATH=concordia:.
PY=.venv/bin/python
say() { echo "[$(date -u +%H:%M:%S)] $*"; }
push() { for f in runs/haggling/$M $PD harness/models/$M.yaml $RES $RJ logs/${M}_step4.jsonl; do [ -e "$f" ] && git add -A "$f"; done
         git commit -qm "gemma27b: $1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SjA2Ux9AEULCBSbbRXi5bL" && git pull -q --rebase origin $BR && git push -q origin $BR && say "pushed: $1"; }
backup() { HF_HUB_OFFLINE=0 $PY scripts/backup_llama_artifacts.py --model $M > logs/backup-of-gemma27b.out 2>&1 && say "backup ok" || say "BACKUP FAILED (see logs/backup-of-gemma27b.out)"; }
gemm2b_hash() { find demo_out/gemm -type f -print0 2>/dev/null | sort -z | xargs -0 sha256sum | sha256sum | cut -c1-16; }
H2B=$(gemm2b_hash)

# ---------------- A: GPU, downloads, checks, readout
G=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
echo "$G" | grep -q "A100" && echo "$G" | grep -q "80GB" && echo "$G" | grep -qi "PCIe" || { say "STOP: GPU '$G' is not the pinned A100 80GB PCIe"; exit 1; }
say "A: GPU $G; downloads"
HF_HUB_OFFLINE=0 $PY -c "from huggingface_hub import snapshot_download as s; print(s('google/gemma-2-27b-it', revision='aaf20e6b9f4c0fcf043f6fb2a2068419086d77b0', allow_patterns=['*.json','*.safetensors','tokenizer*']))" || { say "STOP: 27B download failed"; exit 1; }
HF_HUB_OFFLINE=0 $PY -c "from huggingface_hub import snapshot_download as s; print(s('google/gemma-2-2b-it', revision='299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8', allow_patterns=['*.json','*.safetensors','tokenizer*']))" || { say "STOP: 2B download failed (anchor)"; exit 1; }
export HF_HUB_OFFLINE=1
$PY tools/model_checks.py --write --models $M --md /tmp/gemma27b_checks.md || { say "STOP: model check failed"; exit 1; }
grep -E "letter|FAIL|NOT" /tmp/gemma27b_checks.md | head -20
grep -q "NOT CHECKED\|FAIL" /tmp/gemma27b_checks.md && { say "STOP: model check did not pass (letter ids must equal the stored list)"; exit 1; }
mkdir -p $PD
if [ ! -f $PD/memory_smoke.json ] || grep -q '"oom"' $PD/memory_smoke.json; then
  $PY scripts/gemma27b_smoke.py --model $M; rc=$?
  cat $PD/memory_smoke.json 2>/dev/null
  [ $rc -eq 3 ] && { push "memory smoke: out of memory (infrastructure stop; no quantisation allowed)"; say "STOP: OOM in the memory smoke"; exit 3; }
  [ $rc -eq 0 ] || { push "memory smoke failed (exit $rc)"; say "STOP: memory smoke exit $rc"; exit $rc; }
fi
if [ ! -f $PD/probe_train_noprefix.json ]; then
  $PY scripts/llama_readout_probe.py --model $M --split train_other --out probe_train_noprefix.json --threshold 0.95 || { say "STOP: probe crashed"; exit 1; }
fi
P0=$($PY -c "import json; print(json.load(open('$PD/probe_train_noprefix.json'))['rule_pass'])")
say "unprefixed probe rule_pass=$P0"
if [ "$P0" != "True" ] && ! grep -q '^assistant_prefix' harness/models/$M.yaml; then
  sed -i 's/^verified:/assistant_prefix: "Answer: ("   # GEMMA27B_PLAN.md readout rule (as GEMMA2B_PLAN.md): the unprefixed train probe failed (demo_out\/gemm27\/probe_train_noprefix.json)\nverified:/' harness/models/$M.yaml
  $PY tools/model_checks.py --write --models $M --md /tmp/gemma27b_checks_prefix.md || { say "STOP: prefixed model check failed"; exit 1; }
  grep -q "NOT CHECKED\|FAIL" /tmp/gemma27b_checks_prefix.md && { say "STOP: prefixed model check did not pass"; exit 1; }
  $PY scripts/llama_readout_probe.py --model $M --split train_other --out probe_train_prefix_answer.json --threshold 0.95 || { say "STOP: probe crashed"; exit 1; }
  P1=$($PY -c "import json; print(json.load(open('$PD/probe_train_prefix_answer.json'))['rule_pass'])")
  say "prefixed probe rule_pass=$P1"
  [ "$P1" = "True" ] || { push "readout probe: both framings fail the rule; STOP before step 4"; exit 3; }
fi
[ "$(gemm2b_hash)" = "$H2B" ] || { say "STOP: demo_out/gemm (the 2B readout files) changed"; exit 4; }
push "memory smoke, model check, readout probe (GEMMA27B_PLAN.md)"

# ---------------- A2: A100 anchor (Gemma 2B rescored; descriptive)
if [ ! -f $PD/gpu_anchor.json ]; then
  HF_HUB_OFFLINE=0 $PY scripts/gpu_anchor.py --restore || say "anchor restore failed (descriptive; continuing)"
  $PY scripts/gpu_anchor.py || say "anchor failed (descriptive; continuing)"
  [ -n "$(git status --porcelain runs/haggling/gemma2_2b)" ] && { say "STOP: the anchor touched the 2B records"; exit 4; }
  push "A100 anchor: Gemma 2B plain and examples-100 rescored vs A40"
fi

# ---------------- B: plain free answers, step 4
if ! ls runs/haggling/$M/notes_wrong_rule-train-* >/dev/null 2>&1; then
  [ -f $PD/freegen_check.json ] || $PY scripts/llama_freegen_check.py --model $M || say "plain free-answer check failed (descriptive; continuing)"
  $PY scripts/llama_step4.py --model $M; rc=$?
  push "step 4 (plain, references, prompt arms; train and tune)"
  [ $rc -eq 0 ] || { say "STOP: step 4 exit $rc"; backup; exit $rc; }
  backup
fi
$PY tools/gpu_ledger.py >/dev/null 2>&1; grep -i "gemma2_27b\|27B" GPU_LEDGER.md | head -3

# ---------------- C: step 5 (order and 8 GPU-h stop: G1 change 4)
for f in runs/haggling/none/*.json; do
  git ls-files --error-unmatch "$f" >/dev/null 2>&1 || { mkdir -p demo_out/_dup_refs; mv "$f" demo_out/_dup_refs/; say "moved duplicate reference $f"; }
done
for d in demo_out/adapters_harness/${M}_*; do
  [ -d "$d" ] && [ -z "$(ls -A "$d")" ] && { mkdir -p demo_out/adapters_harness/_failed; mv "$d" demo_out/adapters_harness/_failed/; say "moved empty $d to _failed/"; }
done
$PY scripts/llama_step5.py --model $M --order g27 --budget-stop-h 8 > logs/gemma27b_step5.out 2>&1 &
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
print(f'GPU-h so far {h:.2f} of the 8.0 stop')"
  fi
done
wait $S5; rc=$?; say "step 5 exit $rc"; tail -5 logs/gemma27b_step5.out

# ---------------- D: adapter free answers (dropped first under the stop), report
$PY tools/model_report.py --model $M || say "report failed"
LR=$($PY -c "import json; print(format(json.load(open('$RJ'))['lr_choice']['chosen'], '.0e'))" 2>/dev/null)
H=$($PY -c "
import glob, json
rs=[json.load(open(p)) for p in glob.glob('runs/haggling/$M/*.json')]
print(sum((r.get('timing') or {}).get('gpu_seconds') or 0 for r in rs if not r['solver'].endswith('_last'))/3600)")
if $PY -c "import sys; sys.exit(0 if float('$H') < 8.0 else 1)"; then
  for s in 0 1 2; do
    A=demo_out/adapters_harness/${M}_claude_examples_n100_lr${LR}_s$s
    F=$PD/freegen_check_${M}_claude_examples_n100_lr${LR}_s$s.json
    [ -d "$A" ] && [ ! -f "$F" ] && { $PY scripts/llama_freegen_check.py --model $M --adapter "$A" || say "free-answer check failed for $A"; }
  done
else say "adapter free-answer checks dropped (budget stop reached: $H GPU-h)"; fi
$PY tools/model_report.py --model $M || say "report failed"
[ "$(gemm2b_hash)" = "$H2B" ] || say "WARNING: demo_out/gemm changed"
push "step 5 done, free-answer checks, report (tools/model_report.py)"
backup
say "ALL DONE"
