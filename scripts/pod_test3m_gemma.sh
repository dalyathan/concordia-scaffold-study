#!/usr/bin/env bash
# Waits for the no-cost training driver (shared GPU and git tree), then runs the one Gemma 2B test3 look (TEST3M_PLAN.md + TEST3M_GEMMA_ADDENDUM.md;
# owner's go DECISIONS.md O1/O5) with the exact token and pin, writes the Gemma report and pushes.
#   nohup setsid bash scripts/pod_test3m_gemma.sh > logs/test3m_gemma.out 2>&1 < /dev/null &
set -uo pipefail
cd /workspace/concordia-scaffold-study
say() { echo "[$(date -u +%H:%M:%S)] $*"; }
while pgrep -f "pod_nocost.sh|nocost_train.py|pod_nocost_look.sh|nocost_look.py" > /dev/null; do sleep 60; done
say "no-cost training finished; starting the Gemma 2B test3 look"
git checkout -q -- llama_artifacts_manifest.json 2>/dev/null
ls $HF_HOME/hub 2>/dev/null | grep -q gemma-2-2b-it || HF_HOME=/workspace/.cache/huggingface
git pull -q --rebase origin gemma2b || { say "STOP: pull failed"; exit 1; }
# Gemma 2B was downloaded into /workspace/.cache/huggingface (DECISIONS O8)
export HF_HOME=/workspace/.cache/huggingface HF_HUB_OFFLINE=1 CUBLAS_WORKSPACE_CONFIG=:4096:8 HARNESS_PROVIDER=runpod HARNESS_GPU_USD_PER_HOUR=0.60 PYTHONPATH=concordia:.
.venv/bin/python scripts/test3m_look.py --dry --model gemma2_2b || { say "STOP: freeze check failed"; exit 1; }
HARNESS_PIN_REF=scorer-pin-1 .venv/bin/python scripts/test3m_look.py --look --lock-token G3-OWNER-GO:2026-11-29-overnight --model gemma2_2b; rc=$?
say "look exit $rc"
if [ $rc -eq 0 ]; then
  .venv/bin/python tools/test3m_report_g.py > /dev/null && git add TEST3M_GEMMA_RESULTS.md demo_out/test3m_gemma_report.json && git commit -qm "test3m: Gemma 2B test3 report (tools/test3m_report_g.py)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SjA2Ux9AEULCBSbbRXi5bL"
fi
git pull -q --rebase origin gemma2b && git push -q origin gemma2b && say "pushed" || say "PUSH FAILED"
say "ALL DONE"
