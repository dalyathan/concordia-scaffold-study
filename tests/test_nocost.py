"""tools/nocost_report.py (NOCOST_PLAN.md; NEW_MODEL_RULES rule 15): built on stand-in records in a scratch folder only. Stand-ins are Qwen's real
test3 records relabelled as a Llama look: Qwen N s0-2 + T s0-1 -> N s0-4; Qwen R s0-2 + A0 s0-1 -> R s0-4; Qwen A0 s0-2 -> A0; plain -> plain."""
import glob, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = {("lora:claude_examples_n150_N_lr3e-04", s): ("lora:claude_examples_n150_N_lr1e-04", s) for s in (0, 1, 2)}
MAP.update({("lora:claude_examples_n150_T_lr3e-04", 0): ("lora:claude_examples_n150_N_lr1e-04", 3), ("lora:claude_examples_n150_T_lr3e-04", 1): ("lora:claude_examples_n150_N_lr1e-04", 4)})
MAP.update({("lora:claude_examples_n150_R_lr3e-04", s): ("lora:claude_examples_n150_R_lr1e-04", s) for s in (0, 1, 2)})
MAP.update({("lora:claude_examples_n150_T_lr3e-04", 2): ("lora:claude_examples_n150_R_lr1e-04", 3)})


def _stand_ins(root, drop_a0_as_r4=False):
  os.makedirs(os.path.join(root, "runs", "haggling", "llama31_8b")); os.makedirs(os.path.join(root, "demo", "gen"))
  shutil.copytree(os.path.join(ROOT, "runs", "haggling", "none"), os.path.join(root, "runs", "haggling", "none"))
  arms = []
  for p in glob.glob(os.path.join(ROOT, "runs", "haggling", "qwen25_7b", "*.json")):
    r = json.load(open(p))
    if r.get("split") != "test3":
      continue
    k = (r["solver"], r["seed"])
    if k in MAP:
      r["solver"], r["seed"] = MAP[k]
    elif r["solver"] == "lora:claude_examples_n100_lr3e-04":
      r["solver"] = "lora:claude_examples_n100_lr1e-04"
      if r["seed"] == 0 and not drop_a0_as_r4:
        r2 = json.loads(json.dumps(r)); r2["solver"], r2["seed"] = "lora:claude_examples_n150_R_lr1e-04", 4
        r2["model"] = "llama31_8b"; r2["config"] = {**r2["config"], "plan": "NOCOST_PLAN.md"}
        json.dump(r2, open(os.path.join(root, "runs", "haggling", "llama31_8b", "r4_" + os.path.basename(p)), "w"))
        arms.append({"solver": r2["solver"], "seed": 4, "adapter": {"weights_sha256": r2["solver_config"].get("adapter_weights_sha256")}})
    elif r["solver"] != "plain":
      continue
    r["model"] = "llama31_8b"; r["config"] = {**r["config"], "plan": "NOCOST_PLAN.md"}
    json.dump(r, open(os.path.join(root, "runs", "haggling", "llama31_8b", os.path.basename(p)), "w"))
    arms.append({"solver": r["solver"], "seed": r["seed"], "adapter": None if r["solver"] == "plain" else {"weights_sha256": r["solver_config"].get("adapter_weights_sha256")}})
  json.dump({"chosen_lr": "1e-04", "arms": arms}, open(os.path.join(root, "demo", "gen", "nocost_freeze_llama31_8b.json"), "w"))


def _run(d):
  return subprocess.run([sys.executable, os.path.join(ROOT, "tools", "nocost_report.py"), "--root", d], capture_output=True, text=True, cwd=ROOT,
                        env=dict(os.environ, PYTHONPATH=ROOT))


def test_report_on_stand_ins_scratch_only():
  d = tempfile.mkdtemp(); _stand_ins(d)
  r = _run(d); assert r.returncode == 0, r.stderr[-2000:]
  J = json.load(open(os.path.join(d, "demo_out", "nocost_report.json")))
  assert J["look"] == "done" and set(J["predictions"]) == {f"N{i}" for i in range(1, 9)}
  assert set(J["H"]["conditions"]) == {"mean < 0", "interval below 0", "p < 0.05", "worst N seed below best R seed"}
  assert len(J["H"]["N_seed_means"]) == 5 and len(J["H"]["R_seed_means"]) == 5
  assert not os.path.exists(os.path.join(ROOT, "NOCOST_RESULTS.md"))


def test_report_refuses_records_outside_the_freeze():
  d = tempfile.mkdtemp(); _stand_ins(d)
  fp = os.path.join(d, "demo", "gen", "nocost_freeze_llama31_8b.json"); fz = json.load(open(fp)); fz["arms"] = fz["arms"][1:]; json.dump(fz, open(fp, "w"))
  r = _run(d); assert r.returncode != 0 and "differ from the freeze" in (r.stderr + r.stdout)


def test_four_seeds_after_a_crash_still_concludes():
  d = tempfile.mkdtemp(); _stand_ins(d)
  p = [q for q in glob.glob(os.path.join(d, "runs", "haggling", "llama31_8b", "*.json"))
       if (lambda r: (r["solver"], r["seed"]) == ("lora:claude_examples_n150_N_lr1e-04", 4))(json.load(open(q)))][0]
  os.remove(p)
  r = _run(d); assert r.returncode == 0, r.stderr[-1500:]
  J = json.load(open(os.path.join(d, "demo_out", "nocost_report.json")))
  assert J["look"] == "done" and len(J["H"]["N_seed_means"]) == 4


def test_gate_failure_is_not_concluded_and_unscored():
  d = tempfile.mkdtemp(); _stand_ins(d)
  for q in glob.glob(os.path.join(d, "runs", "haggling", "llama31_8b", "*.json")):
    r = json.load(open(q))
    if r["solver"] == "lora:claude_examples_n150_N_lr1e-04" and r["seed"] == 0:
      for x in r["cases"]:
        x["letter_mass"] = [0.5 for _ in x["letter_mass"]]
      json.dump(r, open(q, "w"))
  r = _run(d); assert r.returncode == 0, r.stderr[-1500:]
  J = json.load(open(os.path.join(d, "demo_out", "nocost_report.json")))
  assert J["H"]["readout_ok"] is False and J["predictions"]["N1"]["outcome"] is None and J["predictions"]["N5"]["outcome"] is None
  assert "not concluded" in open(os.path.join(d, "NOCOST_RESULTS.md")).read()


def test_changed_frozen_file_refuses():
  d = tempfile.mkdtemp(); _stand_ins(d)
  f = os.path.join(d, "frozen.txt"); open(f, "w").write("a")
  fp = os.path.join(d, "demo", "gen", "nocost_freeze_llama31_8b.json"); fz = json.load(open(fp))
  import hashlib
  fz["file_sha256"] = {"frozen.txt": hashlib.sha256(b"a").hexdigest()}; json.dump(fz, open(fp, "w"))
  assert _run(d).returncode == 0
  open(f, "w").write("b")
  r = _run(d); assert r.returncode != 0 and "frozen files changed" in (r.stderr + r.stdout)
