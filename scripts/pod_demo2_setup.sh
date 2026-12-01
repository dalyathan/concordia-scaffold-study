#!/usr/bin/env bash
# Fresh RunPod A40 pod for the Dec 2 live market demo (DEMO2_PLAN.md). Run once after the owner has put the tokens in
# /root/.hf_token and /root/.gh_token (never printed).
#   curl -sL https://raw.githubusercontent.com/dalyathan/concordia-scaffold-study/demo2/scripts/pod_demo2_setup.sh | bash
# Steps: repo (branch demo2) + concordia at the pinned commit; Python 3.11 venv with the locked versions (torch 2.4.1 cu121);
# the 9B adapters and records from the HF artifact repo (sha256 checked against artifacts_manifest.json); Gemma 2 9B at its
# pinned revision (shard hashes checked); GenEngine start-up check; then the rehearsal (R1-R27), pushed to origin/demo2.
set -euo pipefail
[ -s /root/.hf_token ] && [ -s /root/.gh_token ] || { echo "STOP: /root/.hf_token and /root/.gh_token are needed"; exit 1; }
export HF_TOKEN="$(cat /root/.hf_token)"
G=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1); echo "GPU: $G"
echo "$G" | grep -q "A40" || { echo "STOP: GPU is '$G'; DEMO2_PLAN.md uses an A40 (NEW_MODEL_RULES 4)"; exit 1; }
W=/workspace; mkdir -p $W && cd $W; df -h $W | tail -1
git config --global credential.helper store
printf 'https://x-access-token:%s@github.com\n' "$(cat /root/.gh_token)" > /root/.git-credentials; chmod 600 /root/.git-credentials
git config --global user.name "claude-pod"; git config --global user.email "noreply@anthropic.com"
[ -d concordia-scaffold-study/.git ] || git clone -q -b demo2 https://github.com/dalyathan/concordia-scaffold-study
cd concordia-scaffold-study && git pull -q --ff-only origin demo2 && git log --oneline -1
C=3643ac0466f748b8055b61feb0b7908411f73d84
[ -d concordia/.git ] || git clone -q https://github.com/google-deepmind/concordia.git concordia
git -C concordia checkout -q $C && [ "$(git -C concordia rev-parse HEAD)" = "$C" ]
command -v uv >/dev/null || python3 -m pip install -q --break-system-packages uv || pip install -q uv
[ -x .venv/bin/python ] || uv venv -q --python 3.11 .venv
uv pip install -q --python .venv/bin/python --extra-index-url https://download.pytorch.org/whl/cu121 --index-strategy unsafe-best-match -r requirements.gpu.lock
.venv/bin/python -c "import torch, transformers, peft; assert torch.__version__.startswith('2.4.1'); assert torch.cuda.is_available(); print('torch', torch.__version__, transformers.__version__, peft.__version__, torch.cuda.get_device_name(0))"
export HF_HUB_ENABLE_HF_TRANSFER=0
.venv/bin/python - <<'PYEOF'
import json, os
from huggingface_hub import snapshot_download
paths = [f["path"] for f in json.load(open("artifacts_manifest.json"))["files"]]
want = [p for p in paths if p.startswith(("demo_out/adapters/gen_", "demo_out/gen_lora/"))]
snapshot_download("dalyathan/concordia-scaffold-artifacts", repo_type="model", local_dir=".", allow_patterns=want, token=os.environ["HF_TOKEN"])
import hashlib
bad = [p for p in want if hashlib.sha256(open(p, "rb").read()).hexdigest() != next(f["sha256"] for f in json.load(open("artifacts_manifest.json"))["files"] if f["path"] == p)]
print(f"artifacts: {len(want)} files, {len(bad)} sha256 mismatches"); assert not bad, bad[:5]
PYEOF
rm -rf .cache 2>/dev/null || true
.venv/bin/python scripts/download_models.py
mkdir -p logs
# GPU deviation (DEMO2_PLAN.md, after G1): stored tune probabilities come from the A10G; A10G and A40 differ by up to ~6e-2
# per case (NEW_MODEL_RULES 4). The bit-for-bit adapter-off check is unchanged; the stored-probability check uses 0.1 here
# and the largest difference is printed and kept in the log.
export FLOOR_ADAPTER_TOL=0.1
PYTHONPATH=concordia:. .venv/bin/python demo/market.py --rehearse 2>&1 | tee logs/market_rehearsal_pod.out
git add -f demo_out/market_rehearsal.json logs/market_rehearsal_pod.out && git commit -q -m "demo2: rehearsal R1-R27 on the A40 pod (display only)" && git push -q origin demo2
echo "REHEARSAL DONE"
