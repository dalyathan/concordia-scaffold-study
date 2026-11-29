#!/usr/bin/env bash
# Waits for the Gemma 2B driver to finish (shared git tree), then runs the one Mistral test3 look (TEST3M_PLAN.md; owner's go DECISIONS.md O1,
# G3 DECISIONS.md O2) and pushes the records.   nohup setsid bash scripts/pod_test3m_mistral.sh > logs/test3m_mistral.out 2>&1 < /dev/null &
set -uo pipefail
cd /workspace/concordia-scaffold-study
say() { echo "[$(date -u +%H:%M:%S)] $*"; }
while pgrep -f pod_gemma2b.sh > /dev/null; do sleep 60; done
say "Gemma 2B driver finished; starting the Mistral test3 look"
git pull -q --rebase origin gemma2b || { say "STOP: pull failed"; exit 1; }
export HF_HOME=/workspace/.hf_home HF_HUB_OFFLINE=1 CUBLAS_WORKSPACE_CONFIG=:4096:8 HARNESS_PROVIDER=runpod HARNESS_GPU_USD_PER_HOUR=0.60 PYTHONPATH=concordia:.
HARNESS_PIN_REF=scorer-pin-1 .venv/bin/python scripts/test3m_look.py --look --lock-token G3-OWNER-GO:2026-11-29-overnight --model mistral7b_v03; rc=$?
say "look exit $rc"
git pull -q --rebase origin gemma2b && git push -q origin gemma2b && say "pushed records" || say "PUSH FAILED"
say "ALL DONE"
