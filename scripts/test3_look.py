"""The one test3 look of the targeted experiment (TARGETED_PLAN.md step 7). Same mechanics as scripts/test2_look.py (whose checked functions
are imported unchanged): freeze file, clean tree and pin before anything is written, references once, one process per arm, a tune
preflight per adapter (max |dp| < 1e-3 against the committed tune record), one record per (arm, seed) on test3, a commit after each arm,
resume by scoring only arms without a record.

  python scripts/test3_look.py --freeze [--model qwen25_7b]     CPU, after training: demo/gen/test3_freeze_<model>.json
  python scripts/test3_look.py --dry    [--model qwen25_7b]     CPU: check the freeze; print the arms
  HARNESS_PIN_REF=scorer-pin-1 python scripts/test3_look.py --look --lock-token G3-OWNER-GO:<date> [--model qwen25_7b]

Arms: plain; A0 (examples-100, seeds 0-2, as frozen for test2); T, R, N (seeds 0-2, the selected adapters of the targeted runs).
Arm E is NOT in this look (G1 no-go; DECISIONS.md T3): it is redesigned as a follow-up with its own held-out set. Last-epoch adapters are
tune-only (not scored on test3)."""
from __future__ import annotations

import argparse
import glob
import hashlib
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
LR = {"qwen25_7b": "3e-04"}
FILES = ["harness/evaluate.py", "harness/task.py", "harness/records.py", "harness/tasks/haggling.py", "harness/tasks/haggling3.py",
         "harness/solvers/hf.py", "harness/solvers/cpu.py", "harness/protected/scorer.py", "harness/protected/payoffs/haggling.py",
         "tools/lock_protected.py", "tools/test3_report.py", "scripts/test3_look.py", "scripts/test2_look.py", "TARGETED_PLAN.md",
         "TARGETED_PREDICTIONS.md", "tools/llama_report.py", "harness/train_lora.py", "harness/solver.py", "harness/modelspec.py",
         "demo/gen/pool3_cases.jsonl", "demo/gen/pool3_cells.json", "tests/harness/test_test3_report.py", "tests/harness/test_test3_look.py",
         "demo/gen/test3_cases.jsonl", "demo/gen/test3_cells.json", "demo/gen/test3_fingerprints.json"]
REFS = ("oracle", "uniform", "baseline:cheapest", "baseline:stated_cost_rule")


def L():
  spec = importlib.util.spec_from_file_location("test2_look", os.path.join(ROOT, "scripts", "test2_look.py"))
  m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def freeze_path(model):
  return os.path.join(ROOT, "demo", "gen", f"test3_freeze_{model}.json")


def sha(p):
  return hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()


def build_freeze(model):
  if any(json.load(open(p)).get("split") == "test3" for p in glob.glob(os.path.join(ROOT, "runs", "haggling", "*", "*.json"))):
    raise SystemExit("test3 records exist: the freeze cannot be rebuilt after the look started")
  look = L()
  base = json.load(open(os.path.join(ROOT, "demo", "gen", f"test2_freeze_{model}.json")))
  arms = [a for a in base["arms"] if a["label"] in ("plain", "examples-100")]
  for a in arms:
    a["label"] = "A0" if a["label"] == "examples-100" else "plain"
  envs, missing = set(), []
  for X in ("T", "R", "N"):
    solver = f"lora:claude_examples_n150_{X}_lr{LR[model]}"
    for s in (0, 1, 2):
      hits = [p for p in glob.glob(os.path.join(ROOT, "runs", "haggling", model, "*.json"))
              if (lambda r: (r.get("split"), r.get("solver"), r.get("seed")) == ("tune", solver, s))(json.load(open(p)))]
      if len(hits) > 1:
        raise SystemExit(f"{solver} seed {s}: {len(hits)} tune records; the freeze needs exactly one")
      if not hits:
        missing.append(f"{X}_s{s}"); print(f"{X} seed {s}: no tune record; reported as missing, never rerun"); continue
      p = hits[0]
      r = json.load(open(p)); sc = r["solver_config"]; tr = sc["training"]
      assert tr["version"].startswith("selected") and tr.get("selection_split") == "select3", (p, tr["version"], tr.get("selection_split"))
      envs.add(json.dumps({k: r["environment"]["packages"][k] for k in look.PACKAGES}, sort_keys=True))
      arms.append({"label": X, "solver": solver, "seed": s, "tune_record": os.path.relpath(p, ROOT), "tune_record_sha256": look.sha_file(p),
                   "adapter": {"dir": sc["adapter_dir"], "weights_sha256": sc["adapter_weights_sha256"], "dir_sha256": sc["adapter_sha256"],
                               "best_epoch": tr["best_epoch"], "version": tr["version"]},
                   "training": {"seed": s, "arm": tr.get("arm"), "best_epoch": tr["best_epoch"], "version": tr["version"],
                                "selection_split": tr["selection_split"], "extra_key": tr.get("extra_key")}})
  if len(envs) > 1 or (envs and json.loads(envs.pop()) != base["environment"]["packages"]):
    raise SystemExit("the targeted runs' package versions differ from each other or from A0's; the preflight could not be exact")
  files = FILES + [f"harness/models/{model}.yaml", f"demo/gen/targeted_draws_{model}.json", f"demo/gen/targeted_labels_{model}.json",
                   f"demo/gen/targeting_rule_{model}.json"]
  if missing:
    raise SystemExit(f"arms missing from the freeze: {missing}; build it only with an explicit, logged exception list")
  if len(arms) != 13:
    raise SystemExit(f"the freeze needs plain + 3 A0 + 9 T/R/N arms; found {len(arms)}")
  head = look.git("rev-parse", "HEAD").stdout.strip()
  return {**{k: base[k] for k in ("model", "model_revision", "environment", "readout")}, "plan": "TARGETED_PLAN.md", "splits": ["test3"],
          "arms": arms, "references": list(REFS), "file_sha256": {f: sha(f) for f in files}, "code_commit_at_freeze": head,
          "preflight": {"split": "tune", "max_abs_prob_diff": 1e-3,
                        "policy": "all 13 preflights run in one pass before any test3 case is scored; any failure stops the look before scoring"}}


def check(model, committed=False, clean=False):
  look = L()
  fz = json.load(open(freeze_path(model)))
  problems = [f"frozen file changed: {f}" for f, h in fz["file_sha256"].items() if sha(f) != h]
  problems += [f"tune record changed: {a['tune_record']}" for a in fz["arms"] if look.sha_file(os.path.join(ROOT, a["tune_record"])) != a["tune_record_sha256"]]
  if committed:
    rel = [os.path.relpath(freeze_path(model), ROOT)] + list(fz["file_sha256"]) + [a["tune_record"] for a in fz["arms"]]
    if any(look.git("ls-files", "--error-unmatch", f).returncode for f in rel) or look.git("diff", "--quiet", "HEAD", "--", *rel).returncode:
      problems.append("frozen files not committed or differ from HEAD")
  if clean and look.git("status", "--porcelain").stdout.strip():
    problems.append("git tree not clean")
  return fz, problems


def has_record(model, solver, seed, runs):
  for p in glob.glob(os.path.join(runs, "haggling", model or "none", "*.json")):
    r = json.load(open(p))
    if (r.get("split"), r.get("solver")) == ("test3", solver) and (model is None or r.get("seed") == seed):
      return True
  return False


def preflight_all(model):
  """G3: every adapter's tune preflight, one process per arm, BEFORE any test3 case is scored (a failure stops the look with no test
  score on record, so no arm can be fixed and resumed after other arms' test scores are known)."""
  from harness import modelspec
  from harness.tasks.haggling3 import Haggling3Task
  fz, _ = check(model)
  look = L()
  look.check_environment(fz)
  spec, task = modelspec.load(model), Haggling3Task()
  out = {}
  for i, arm in enumerate(fz["arms"]):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--model", model, "--preflight-one", str(i)], cwd=ROOT, capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "", flush=True)
    if r.returncode:
      raise SystemExit(f"PREFLIGHT FAILED for {arm['label']} seed {arm['seed']}; no test3 case has been scored\n{r.stderr[-2000:]}")
  return out


def preflight_one(model, i):
  from harness import modelspec
  from harness.tasks.haggling3 import Haggling3Task
  look = L()
  fz, _ = check(model)
  arm = fz["arms"][i]
  spec, task = modelspec.load(model), Haggling3Task()
  s = look.make_solver(look.load_backend(spec), arm)
  dev = look.preflight(task, s, arm, spec)
  print(f"preflight ok: {arm['label']} seed {arm['seed']} max |dp| {dev:.2e}")


def run_one(model, i, token):
  from harness import modelspec, records
  from harness.evaluate import evaluate
  from harness.tasks.haggling3 import Haggling3Task
  look = L()
  fz, problems = check(model, committed=True)
  if problems:
    raise SystemExit("freeze check failed: " + "; ".join(problems))
  arm = fz["arms"][i]
  if has_record(model, arm["solver"], arm["seed"], records.RUNS):
    print(arm["label"], arm["seed"], "already recorded"); return
  look.check_environment(fz)
  spec, task = modelspec.load(model), Haggling3Task()
  s = look.make_solver(look.load_backend(spec), arm)
  dev = look.preflight(task, s, arm, spec)
  rec = evaluate(task, s, "test3", arm["seed"], spec, {"step": "test3 look", "arm": arm["label"], "preflight_tune_max_abs_prob_diff": dev,
                                                       "freeze": os.path.relpath(freeze_path(model), ROOT)}, token)
  print(f"{arm['label']} seed {arm['seed']} test3: written {rec['_written_to']}", flush=True)


def references(token):
  from harness import records
  from harness.evaluate import evaluate
  from harness.solvers import cpu
  from harness.tasks.haggling3 import Haggling3Task
  mk = {"oracle": cpu.OracleSolver, "uniform": cpu.UniformSolver, "baseline:cheapest": lambda: cpu.BaselineSolver(policy="cheapest"),
        "baseline:stated_cost_rule": lambda: cpu.BaselineSolver(policy="stated_cost_rule")}
  for name in REFS:
    if has_record(None, name, 0, records.RUNS):
      continue
    rec = evaluate(Haggling3Task(), mk[name](), "test3", 0, None, {"step": "test3 look reference"}, token)
    if name == "oracle" and not rec["planted"]["all_ok"]:
      raise SystemExit("STOP: the oracle fails a planted case")


def commit_records(model, what):
  look = L()
  look.git("add", "runs/haggling/none", f"runs/haggling/{model}")
  if look.git("diff", "--cached", "--quiet").returncode:
    r = look.git("commit", "-q", "-m", f"test3 look {model}: {what} (records written by scripts/test3_look.py)")
    if r.returncode:
      raise SystemExit(f"could not commit the records: {r.stderr}")


def main(argv=None):
  ap = argparse.ArgumentParser(); ap.add_argument("--model", default="qwen25_7b")
  ap.add_argument("--freeze", action="store_true"); ap.add_argument("--dry", action="store_true"); ap.add_argument("--look", action="store_true")
  ap.add_argument("--one", type=int, help=argparse.SUPPRESS); ap.add_argument("--preflight-one", type=int, help=argparse.SUPPRESS)
  ap.add_argument("--lock-token")
  a = ap.parse_args(argv)
  look = L()
  if a.freeze:
    json.dump(build_freeze(a.model), open(freeze_path(a.model), "w"), indent=1, sort_keys=True); print("wrote", freeze_path(a.model)); return
  if a.dry:
    fz, problems = check(a.model, committed=True)
    for x in fz["arms"]:
      print(f"{x['label']:6s} {x['solver']:40s} seed {x['seed']} " + (x["adapter"]["weights_sha256"][:16] if x["adapter"] else "no adapter"))
    print("problems:", problems or "none")
    if problems:
      raise SystemExit(1)
    return
  if a.preflight_one is not None:
    preflight_one(a.model, a.preflight_one); return
  if not (a.lock_token or "").startswith("G3-OWNER-GO:") or not os.environ.get("HARNESS_PIN_REF"):
    raise SystemExit("the look needs --lock-token G3-OWNER-GO:<date> and HARNESS_PIN_REF")
  if a.one is not None:
    run_one(a.model, a.one, a.lock_token); return
  if a.look:
    fz, problems = check(a.model, committed=True, clean=True)
    if problems:
      raise SystemExit("freeze check failed (nothing written): " + "; ".join(problems))
    preflight_all(a.model)             # all adapters reproduce their tune records before any test3 case is scored
    references(a.lock_token); commit_records(a.model, "references")
    for i, arm in enumerate(fz["arms"]):
      r = subprocess.run([sys.executable, os.path.abspath(__file__), "--model", a.model, "--one", str(i), "--lock-token", a.lock_token], cwd=ROOT)
      commit_records(a.model, f"{arm['label']} seed {arm['seed']}")
      if r.returncode:
        raise SystemExit(f"arm {i} stopped (exit {r.returncode}); rerun --look to resume")
    print("TEST3 LOOK DONE")
    return
  raise SystemExit("nothing to do: pass --look (with --lock-token) or --freeze / --dry")


if __name__ == "__main__":
  main()
