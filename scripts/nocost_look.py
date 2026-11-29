"""The one test3 look of the no-cost experiment on Llama 3.1 8B (NOCOST_PLAN.md): a copy of scripts/test3m_look.py with the arms (plain, A0 s0-2,
N s0-4, R s0-4), freeze path, plan and files changed, and the G3 exclusion rule: an N or R seed is excluded, mechanically from its tune records, if it
has no selected tune record or a non-finite training loss in its history; the freeze lists exclusions and reasons and needs at least 4 seeds per arm. Mechanics of scripts/test3_look.py and scripts/test2_look.py,
whose checked functions (make_solver, preflight, check_environment, git, sha_file) are imported unchanged; both files are frozen by earlier looks.

  python scripts/nocost_look.py --freeze --model llama31_8b     CPU: demo/gen/nocost_freeze_<model>.json
  python scripts/nocost_look.py --dry --model llama31_8b     CPU: check the freeze; print the arms
  HARNESS_PIN_REF=scorer-pin-1 python scripts/nocost_look.py --look --lock-token G3-OWNER-GO:<date> --model llama31_8b

Arms: plain; examples-100 seeds 0-2 at the chosen lr; scrambled N=100 and cheapest-label N=100 (seed 0). Selected adapters only (never _last).
The model-free references are the existing test3 records under runs/haggling/none (scored once, for the Qwen look)."""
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
MODELS = ("llama31_8b",)
TRAINER = {"llama31_8b": "harness/train_lora_nocost.py"}
REPORT = {"llama31_8b": "demo_out/llama_report.json"}
GPU_ARMS = [("A0", "claude_examples_n100", (0, 1, 2)), ("N", "claude_examples_n150_N", (0, 1, 2, 3, 4)),
            ("R", "claude_examples_n150_R", (0, 1, 2, 3, 4))]
FILES = ["harness/evaluate.py", "harness/task.py", "harness/records.py", "harness/tasks/haggling.py", "harness/tasks/haggling3.py",
         "harness/solvers/hf.py", "harness/solvers/cpu.py", "harness/solver.py", "harness/modelspec.py", "harness/protected/scorer.py",
         "harness/protected/payoffs/haggling.py", "tools/lock_protected.py", "tools/test3_report.py", "tools/test3m_report.py", "tools/nocost_report.py",
         "scripts/nocost_look.py", "scripts/test2_look.py", "NOCOST_PLAN.md", "NOCOST_PREDICTIONS.md", "harness/train_lora.py",
         "demo/gen/nocost_draws_llama31_8b.json", "demo/gen/nocost_labels_llama31_8b.json",
         "demo/gen/test3_cases.jsonl", "demo/gen/test3_cells.json", "demo/gen/test3_fingerprints.json", "tests/test_nocost.py"]
REFS = ("oracle", "uniform", "baseline:cheapest", "baseline:stated_cost_rule")


def L():
  spec = importlib.util.spec_from_file_location("test2_look", os.path.join(ROOT, "scripts", "test2_look.py"))
  m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def freeze_path(model):
  return os.path.join(ROOT, "demo", "gen", f"nocost_freeze_{model}.json")


def sha(p):
  return hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()


def test3_records(model, runs=None):
  runs = runs or os.path.join(ROOT, "runs")
  return [p for p in glob.glob(os.path.join(runs, "haggling", model, "*.json")) if json.load(open(p)).get("split") == "test3"]


def chosen_lr(model):
  return format(json.load(open(os.path.join(ROOT, REPORT[model])))["lr_choice"]["chosen"], ".0e")


def build_freeze(model):
  import yaml
  if test3_records(model):
    raise SystemExit(f"{model} has test3 records: the freeze cannot be rebuilt after the look started")
  look = L()
  lr = chosen_lr(model)
  p = look.tune_record(model, "plain", 0)
  env = json.load(open(p))["environment"]
  arms = [{"label": "plain", "solver": "plain", "seed": 0, "adapter": None, "training": None, "tune_record": os.path.relpath(p, ROOT),
           "tune_record_sha256": look.sha_file(p)}]
  import math
  excluded = []
  for label, arm, seeds in GPU_ARMS:
    solver = f"lora:{arm}_lr{lr}"
    for s in seeds:
      hits = [q for q in sorted(glob.glob(os.path.join(ROOT, "runs", "haggling", model, "*.json")))
              if (lambda r: (r.get("split"), r.get("solver"), r.get("seed")) == ("tune", solver, s))(json.load(open(q)))]
      if label in ("N", "R") and not hits:
        excluded.append({"label": label, "seed": s, "reason": "no selected tune record (crashed)"}); continue
      p = look.tune_record(model, solver, s)
      hist = json.load(open(p))["solver_config"]["training"].get("history", [])
      if label in ("N", "R") and any(h.get("train_loss") is not None and not math.isfinite(h["train_loss"]) for h in hist):
        excluded.append({"label": label, "seed": s, "reason": "non-finite training loss"}); continue
      r = json.load(open(p))
      t = r["solver_config"]["training"]
      assert t["version"].startswith("selected"), (p, t["version"])
      if label in ("N", "R"):
        assert t.get("selection_split") == "select3" and t.get("extra_key") == f"{label}_s{s}", (p, t.get("selection_split"), t.get("extra_key"))
      assert r["solver_config"]["adapter_weights_sha256"], p
      assert {k: r["environment"]["packages"][k] for k in look.PACKAGES} == {k: env["packages"][k] for k in look.PACKAGES}, p
      arms.append({"label": label, "solver": solver, "seed": s, "tune_record": os.path.relpath(p, ROOT), "tune_record_sha256": look.sha_file(p),
                   "adapter": {"dir": r["solver_config"]["adapter_dir"], "weights_sha256": r["solver_config"]["adapter_weights_sha256"],
                               "dir_sha256": r["solver_config"]["adapter_sha256"], "best_epoch": t["best_epoch"], "version": t["version"]},
                   "training": {"seed": s, "arm": t.get("arm"), "best_epoch": t["best_epoch"], "version": t["version"], "extra_key": t.get("extra_key")}})
  count = lambda L_: sum(a["label"] == L_ for a in arms)
  if count("plain") != 1 or count("A0") != 3 or count("N") < 4 or count("R") < 4:
    raise SystemExit(f"the freeze needs plain, 3 A0 and at least 4 N and 4 R seeds; found {[(L_, count(L_)) for L_ in ('plain', 'A0', 'N', 'R')]}; "
                     f"excluded {excluded} (NOCOST_PLAN.md: the look is not run)")
  if lr != "1e-04":
    raise SystemExit(f"chosen lr {lr} differs from the report's 1e-04")
  files = FILES + [f"harness/models/{model}.yaml", TRAINER[model], REPORT[model]]
  return {"model": model, "plan": "NOCOST_PLAN.md", "excluded": excluded,
          "look_failure_policy": "an arm whose test3 scoring fails is resumed at most twice; then it counts as crashed (rule 12): it has no record, and the report needs at least 4 N and 4 R seeds", "splits": ["test3"], "chosen_lr": lr,
          "model_revision": yaml.safe_load(open(os.path.join(ROOT, "harness", "models", f"{model}.yaml")))["revision"],
          "readout": "forced-choice letter (the config's assistant prefix), five cyclic orders, the two stored name variants",
          "environment": {"packages": {k: env["packages"][k] for k in look.PACKAGES}, "gpu_model": "A40"},
          "arms": arms, "references": list(REFS), "file_sha256": {f: sha(f) for f in files},
          "code_commit_at_freeze": look.git("rev-parse", "HEAD").stdout.strip(),
          "preflight": {"split": "tune", "max_abs_prob_diff": look.PREFLIGHT_TOL,
                        "policy": "all preflights run in one pass before any test3 case is scored; any failure stops the look before scoring"}}


def check(model, committed=False, clean=False):
  look = L()
  fz = json.load(open(freeze_path(model)))
  problems = [f"frozen file changed: {f}" for f, h in fz["file_sha256"].items() if sha(f) != h]
  problems += [f"tune record changed: {a['tune_record']}" for a in fz["arms"] if look.sha_file(os.path.join(ROOT, a["tune_record"])) != a["tune_record_sha256"]]
  if committed:
    rel = [os.path.relpath(freeze_path(model), ROOT)] + list(fz["file_sha256"]) + [a["tune_record"] for a in fz["arms"]]
    if any(look.git("ls-files", "--error-unmatch", f).returncode for f in rel) or look.git("diff", "--quiet", "HEAD", "--", *rel).returncode:
      problems.append("frozen files not committed or differ from HEAD")
  if clean and look.git("status", "--porcelain", "--untracked-files=no").stdout.strip():
    problems.append("git tree not clean")
  return fz, problems


def has_record(model, solver, seed, runs):
  for p in glob.glob(os.path.join(runs, "haggling", model, "*.json")):
    r = json.load(open(p))
    if (r.get("split"), r.get("solver"), r.get("seed")) == ("test3", solver, seed):
      return True
  return False


def refs_present(runs):
  have = {json.load(open(p)).get("solver") for p in glob.glob(os.path.join(runs, "haggling", "none", "*.json")) if json.load(open(p)).get("split") == "test3"}
  return set(REFS) <= have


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


def preflight_all(model):
  fz, _ = check(model)
  L().check_environment(fz)
  for i, arm in enumerate(fz["arms"]):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--model", model, "--preflight-one", str(i)], cwd=ROOT, capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "", flush=True)
    if r.returncode:
      raise SystemExit(f"PREFLIGHT FAILED for {arm['label']} seed {arm['seed']}; no test3 case has been scored\n{r.stderr[-2000:]}")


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
  rec = evaluate(task, s, "test3", arm["seed"], spec, {"step": "test3 look", "arm": arm["label"], "plan": "NOCOST_PLAN.md",
                                                       "preflight_tune_max_abs_prob_diff": dev, "freeze": os.path.relpath(freeze_path(model), ROOT)}, token)
  print(f"{arm['label']} seed {arm['seed']} test3: written {rec['_written_to']}", flush=True)


def commit_records(model, what):
  look = L()
  look.git("add", f"runs/haggling/{model}")
  if look.git("diff", "--cached", "--quiet").returncode:
    r = look.git("commit", "-q", "-m", f"nocost look {model}: {what} (records written by scripts/nocost_look.py)")
    if r.returncode:
      raise SystemExit(f"could not commit the records: {r.stderr}")


def main(argv=None):
  ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True, choices=MODELS)
  ap.add_argument("--freeze", action="store_true"); ap.add_argument("--dry", action="store_true"); ap.add_argument("--look", action="store_true")
  ap.add_argument("--one", type=int, help=argparse.SUPPRESS); ap.add_argument("--preflight-one", type=int, help=argparse.SUPPRESS)
  ap.add_argument("--lock-token")
  a = ap.parse_args(argv)
  if a.freeze:
    json.dump(build_freeze(a.model), open(freeze_path(a.model), "w"), indent=1, sort_keys=True); print("wrote", freeze_path(a.model)); return
  if a.dry:
    fz, problems = check(a.model, committed=True)
    for x in fz["arms"]:
      print(f"{x['label']:22s} {x['solver']:42s} seed {x['seed']} " + (x["adapter"]["weights_sha256"][:16] if x["adapter"] else "no adapter"))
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
    from harness import records
    fz, problems = check(a.model, committed=True, clean=True)
    if problems:
      raise SystemExit("freeze check failed (nothing written): " + "; ".join(problems))
    if not refs_present(records.RUNS):
      raise SystemExit("the model-free test3 references are missing under runs/haggling/none (nothing written)")
    preflight_all(a.model)
    for i, arm in enumerate(fz["arms"]):
      r = subprocess.run([sys.executable, os.path.abspath(__file__), "--model", a.model, "--one", str(i), "--lock-token", a.lock_token], cwd=ROOT)
      commit_records(a.model, f"{arm['label']} seed {arm['seed']}")
      if r.returncode:
        raise SystemExit(f"arm {i} stopped (exit {r.returncode}); rerun --look to resume")
    print("NOCOST LOOK DONE", a.model)
    return
  raise SystemExit("nothing to do: pass --look (with --lock-token) or --freeze / --dry")


if __name__ == "__main__":
  main()
