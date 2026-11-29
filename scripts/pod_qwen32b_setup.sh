#!/usr/bin/env bash
# Fresh A100 80GB pod for Qwen 2.5 32B (QWEN32B_PLAN.md). Run once after the owner has put the tokens in /root/.hf_token and /root/.gh_token
# (never printed). Then starts scripts/pod_qwen32b.sh detached.
#   bash pod_qwen32b_setup.sh            (fetch this one file with: curl -sL <raw URL> or paste it)
set -euo pipefail
[ -s /root/.hf_token ] && [ -s /root/.gh_token ] || { echo "STOP: /root/.hf_token and /root/.gh_token are needed"; exit 1; }
G=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
echo "$G" | grep -q "A100-SXM4-80GB" || { echo "STOP: GPU is '$G', the plan needs an A100 80GB (the pod of DECISIONS.md P29 is an A100 SXM4 80GB)"; exit 1; }
df -BG /workspace | tail -1
cd /workspace
git config --global credential.helper store
printf 'https://x-access-token:%s@github.com\n' "$(cat /root/.gh_token)" > /root/.git-credentials; chmod 600 /root/.git-credentials
git config --global user.name "claude-pod"; git config --global user.email "noreply@anthropic.com"
[ -d concordia-scaffold-study ] || git clone -q -b qwen32b https://github.com/dalyathan/concordia-scaffold-study
cd concordia-scaffold-study
git fetch -q origin qwen32b && git checkout -q qwen32b && git pull -q --ff-only origin qwen32b   # the pod repo may still be on the 27B branch
git stash list | head -1
[ -d concordia ] || { git clone -q https://github.com/google-deepmind/concordia && git -C concordia checkout -q 3643ac0466f748b8055b61feb0b7908411f73d84; }
# Python 3.11 as on the A40 pod (records: python 3.11.18, torch 2.4.1+cu121)
command -v uv >/dev/null || python3 -m pip install -q --break-system-packages uv || pip install -q uv
[ -x .venv/bin/python ] || uv venv -q --python 3.11 .venv
uv pip install -q --python .venv/bin/python -r requirements.gpu.lock
.venv/bin/python -c "import torch, transformers, peft; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0)); print('transformers', transformers.__version__, 'peft', peft.__version__)"
mkdir -p logs
nohup setsid bash scripts/pod_qwen32b.sh > logs/qwen32b_pod.out 2>&1 < /dev/null &
echo "driver started; tail -f /workspace/concordia-scaffold-study/logs/qwen32b_pod.out"
