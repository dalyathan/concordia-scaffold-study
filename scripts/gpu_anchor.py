"""A100 anchor for the Gemma 27B run (GEMMA27B_PLAN.md G1 change 2; a logged rule-4 deviation, DECISIONS.md P27). No record is written.

  PYTHONPATH=concordia:. .venv/bin/python scripts/gpu_anchor.py --restore        # fetch the three Gemma 2B examples-100 adapters from the HF backup
  HF_HUB_OFFLINE=1 PYTHONPATH=concordia:. .venv/bin/python scripts/gpu_anchor.py  # rescore, one process per arm; writes demo_out/gemm27/gpu_anchor.json

Rescores Gemma 2 2B plain and its three examples-100 adapters (chosen lr 1e-04) on the 84 tune cases on this GPU and compares every
averaged option probability per case with the committed A40 tune record (max and mean |dp|, and both soft-regret means). Descriptive: it
says how far an A100 number may sit from the A40 one; nothing stops on it. The adapters' files are checked against the backup manifest."""
import argparse, glob, hashlib, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
MODEL = "gemma2_2b"
REPO = "dalyathan/concordia-scaffold-artifacts"
OUT = os.path.join(ROOT, "demo_out", "gemm27", "gpu_anchor.json")


def arms():
  out = []
  for solver, label in (("plain", "plain"), ("lora:claude_examples_n100_lr1e-04", "examples-100")):
    for p in sorted(glob.glob(os.path.join(ROOT, "runs", "haggling", MODEL, "*-tune-*.json"))):
      r = json.load(open(p))
      if r["solver"] == solver and r["split"] == "tune":
        out.append({"label": f"{label} s{r['seed']}", "record": os.path.relpath(p, ROOT), "seed": r["seed"],
                    "adapter": (r.get("solver_config") or {}).get("adapter_dir")})
  assert [a["label"] for a in out] == ["plain s0", "examples-100 s0", "examples-100 s1", "examples-100 s2"], [a["label"] for a in out]
  return out


def sha(p):
  h = hashlib.sha256()
  with open(p, "rb") as f:
    for b in iter(lambda: f.read(1 << 20), b""):
      h.update(b)
  return h.hexdigest()


def restore():
  from huggingface_hub import hf_hub_download
  man = json.load(open(hf_hub_download(REPO, "gemma2b/gemma2b_artifacts_manifest.json")))
  files = man["files"] if isinstance(man, dict) and "files" in man else man
  want = {a["adapter"] for a in arms() if a["adapter"]}
  n = 0
  for f in files:
    local = f.get("local_path") or f.get("local")
    if not any(local.startswith(w + "/") for w in want):
      continue
    dst = os.path.join(ROOT, local)
    if not (os.path.exists(dst) and sha(dst) == f["sha256"]):
      os.makedirs(os.path.dirname(dst), exist_ok=True)
      src = hf_hub_download(REPO, f.get("repo_path") or f.get("path_in_repo"))
      subprocess.run(["cp", src, dst], check=True)
    assert sha(dst) == f["sha256"], f"sha mismatch {local}"
    n += 1
  assert n >= 3, f"only {n} adapter files restored"
  print(f"restored and checked {n} adapter files", flush=True)


def one(i):
  import numpy as np
  from harness import modelspec
  from harness.evaluate import evaluate
  from harness.solvers.hf import Backend, LoRASolver, PlainSolver
  from harness.task import get_task
  a = arms()[i]
  spec = modelspec.load(MODEL)
  b = Backend(spec)
  s = PlainSolver(b) if a["adapter"] is None else LoRASolver(b, os.path.join(ROOT, a["adapter"]))
  stored = json.load(open(os.path.join(ROOT, a["record"])))
  rec = evaluate(get_task("haggling"), s, "tune", a["seed"], spec, write=False)
  want = {x["cid"]: x["probs"] for x in stored["cases"]}
  got = {x["cid"]: x["probs"] for x in rec["cases"]}
  assert set(got) == set(want), "case ids differ from the A40 record"
  d = [abs(u - v) for c in got for u, v in zip(got[c], want[c])]
  import torch
  res = {"label": a["label"], "record": a["record"], "max_abs_dp": max(d), "mean_abs_dp": float(np.mean(d)), "n_cases": len(got),
         "soft_a100": rec["summary"]["soft_regret_mean"], "soft_a40": stored["summary"]["soft_regret_mean"], "gpu": torch.cuda.get_device_name(0)}
  print("ANCHOR " + json.dumps(res), flush=True)


def main():
  ap = argparse.ArgumentParser(); ap.add_argument("--restore", action="store_true"); ap.add_argument("--one", type=int); a = ap.parse_args()
  if a.restore:
    return restore()
  if a.one is not None:
    return one(a.one)
  out = []
  for i, arm in enumerate(arms()):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", str(i)], cwd=ROOT, capture_output=True, text=True)
    line = [l for l in r.stdout.splitlines() if l.startswith("ANCHOR ")]
    if r.returncode or not line:
      sys.exit(f"anchor failed for {arm['label']}: {r.stderr[-1500:]}")
    out.append(json.loads(line[0][7:])); print(line[0], flush=True)
  os.makedirs(os.path.dirname(OUT), exist_ok=True)
  json.dump({"note": "GEMMA27B_PLAN.md G1 change 2 (rule-4 deviation, DECISIONS.md P27); descriptive", "arms": out}, open(OUT, "w"), indent=1)


if __name__ == "__main__":
  main()
