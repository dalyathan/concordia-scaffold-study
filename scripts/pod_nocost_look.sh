#!/usr/bin/env bash
# NOCOST_PLAN.md look on the A40 pod: waits for the no-cost training and the Gemma 2B test3 look (shared GPU and git tree), then builds the freeze
# from the training records (mechanical exclusions; >= 4 seeds per arm), commits it, runs the one test3 look (owner's go DECISIONS.md O1, G3 O7),
# writes the report and pushes.   nohup setsid bash scripts/pod_nocost_look.sh > logs/nocost_look.out 2>&1 < /dev/null &
set -uo pipefail
cd /workspace/concordia-scaffold-study
say() { echo "[$(date -u +%H:%M:%S)] $*"; }
while pgrep -f "pod_nocost.sh|nocost_train.py|test3m_gemma.sh" > /dev/null; do sleep 60; done
say "training and the Gemma look finished; building the no-cost freeze"
git checkout -q -- llama_artifacts_manifest.json 2>/dev/null
git pull -q --rebase origin gemma2b || { say "STOP: pull failed"; exit 1; }
export HF_HOME=/workspace/.hf_home HF_HUB_OFFLINE=1 CUBLAS_WORKSPACE_CONFIG=:4096:8 HARNESS_PROVIDER=runpod HARNESS_GPU_USD_PER_HOUR=0.60 PYTHONPATH=concordia:.
PY=.venv/bin/python
$PY scripts/nocost_look.py --freeze --model llama31_8b || { say "STOP: freeze not built (see above; fewer than 4 seeds means no look)"; exit 1; }
git add demo/gen/nocost_freeze_llama31_8b.json && git commit -qm "nocost: freeze built from the training records (mechanical exclusions)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SjA2Ux9AEULCBSbbRXi5bL"
$PY scripts/nocost_look.py --dry --model llama31_8b || { say "STOP: freeze check failed"; git push -q origin gemma2b; exit 1; }
git pull -q --rebase origin gemma2b && git push -q origin gemma2b
for attempt in 1 2 3; do       # the look itself resumes only arms without a record; at most two resumes (NOCOST_PLAN.md G3 item 1)
  HARNESS_PIN_REF=scorer-pin-1 $PY scripts/nocost_look.py --look --lock-token G3-OWNER-GO:2026-11-29-overnight --model llama31_8b && { rc=0; break; } || rc=$?
  say "look attempt $attempt exit $rc"
done
$PY tools/nocost_report.py > /dev/null && git add NOCOST_RESULTS.md demo_out/nocost_report.json && git commit -qm "nocost: report (tools/nocost_report.py)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01SjA2Ux9AEULCBSbbRXi5bL"
git pull -q --rebase origin gemma2b && git push -q origin gemma2b && say "pushed" || say "PUSH FAILED"
say "ALL DONE"
