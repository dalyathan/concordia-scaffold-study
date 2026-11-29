#!/usr/bin/env bash
# NOCOST_PLAN.md training on the A40 pod: waits for the Mistral test3 look wrapper to finish (shared GPU and git tree), then the ten N/R runs on
# Llama with a push and a verified backup after every new run record.
#   nohup setsid bash scripts/pod_nocost.sh > logs/nocost_pod.out 2>&1 < /dev/null &
set -uo pipefail
cd /workspace/concordia-scaffold-study
M=llama31_8b
export HF_HOME=/workspace/.hf_home HF_TOKEN="$(cat /root/.hf_token)" HF_HUB_ENABLE_HF_TRANSFER=0 HF_HUB_OFFLINE=1
export CUBLAS_WORKSPACE_CONFIG=:4096:8 HARNESS_PROVIDER=runpod HARNESS_GPU_USD_PER_HOUR=0.60 PYTHONPATH=concordia:.
PY=.venv/bin/python
say() { echo "[$(date -u +%H:%M:%S)] $*"; }
push() { git add -A runs/haggling/$M llama_artifacts_manifest.json; git commit -qm "nocost: $1

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SjA2Ux9AEULCBSbbRXi5bL" && git pull -q --rebase origin gemma2b && git push -q origin gemma2b && say "pushed: $1"; }
backup() { HF_HUB_OFFLINE=0 $PY scripts/backup_llama_artifacts.py --model $M > logs/backup-of-nocost.out 2>&1 && say "backup ok" || say "BACKUP FAILED (logs/backup-of-nocost.out)"; }
while pgrep -f "test3m_mistral.sh|pod_gemma2b.sh" > /dev/null; do sleep 60; done
say "GPU free; pulling"
git pull -q --rebase origin gemma2b || { say "STOP: pull failed"; exit 1; }
$PY scripts/nocost_train.py > logs/nocost_train.out 2>&1 &
S=$!
seen=$(ls runs/haggling/$M | wc -l)
while kill -0 $S 2>/dev/null; do
  sleep 120
  n=$(ls runs/haggling/$M | wc -l)
  if [ "$n" -gt "$seen" ]; then seen=$n; push "run records so far ($n files)"; backup; fi
done
wait $S; say "training exit $?"; tail -3 logs/nocost_train.out
push "training done"; backup
say "ALL DONE"
