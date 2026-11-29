"""tools/test3m_report.py and scripts/test3m_look.py (TEST3M_PLAN.md; NEW_MODEL_RULES rule 15): the report is built on stand-in records in a
scratch folder only. Stand-ins are Qwen's real test3 records relabelled as a Mistral look (A0 -> examples-100, R seed 0 -> scrambled,
N seed 0 -> cheapest-label); no file outside the scratch folder is written."""
import glob, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def _stand_ins(root, model="mistral7b_v03", lr="1e-04"):
  os.makedirs(os.path.join(root, "runs", "haggling", model)); os.makedirs(os.path.join(root, "demo", "gen"))
  shutil.copytree(os.path.join(ROOT, "runs", "haggling", "none"), os.path.join(root, "runs", "haggling", "none"))
  ren = {"lora:claude_examples_n100_lr3e-04": f"lora:claude_examples_n100_lr{lr}", "plain": "plain"}
  for p in glob.glob(os.path.join(ROOT, "runs", "haggling", "qwen25_7b", "*.json")):
    r = json.load(open(p))
    if r.get("split") != "test3":
      continue
    s = ren.get(r["solver"])
    if s is None and r["seed"] == 0 and r["solver"].endswith("_R_lr3e-04"):
      s = f"lora:shuffled_claude_n100_lr{lr}"
    if s is None and r["seed"] == 0 and r["solver"].endswith("_N_lr3e-04"):
      s = f"lora:cheapest_label_n100_lr{lr}"
    if s is None:
      continue
    r["solver"], r["model"] = s, model
    r["config"] = {**r["config"], "plan": "TEST3M_PLAN.md"}
    json.dump(r, open(os.path.join(root, "runs", "haggling", model, os.path.basename(p)), "w"))
  arms = []
  for q in glob.glob(os.path.join(root, "runs", "haggling", model, "*.json")):
    r = json.load(open(q))
    ad = {"weights_sha256": r["solver_config"].get("adapter_weights_sha256")} if r["solver"] != "plain" else None
    arms.append({"solver": r["solver"], "seed": r["seed"], "adapter": ad})
  json.dump({"chosen_lr": lr, "arms": arms}, open(os.path.join(root, "demo", "gen", f"test3m_freeze_{model}.json"), "w"))


def _guard():
  return {p: os.path.getmtime(p) for p in glob.glob(os.path.join(ROOT, "runs", "haggling", "*", "*.json"))[:50]}


def test_report_on_stand_ins_scratch_only():
  d = tempfile.mkdtemp(); before = _guard()
  _stand_ins(d)
  subprocess.run([sys.executable, os.path.join(ROOT, "tools", "test3m_report.py"), "--root", d], check=True, capture_output=True, cwd=ROOT,
                 env=dict(os.environ, PYTHONPATH=ROOT))
  txt = open(os.path.join(d, "TEST3M_RESULTS.md")).read()
  J = json.load(open(os.path.join(d, "demo_out", "test3m_report.json")))
  m = J["models"]["mistral7b_v03"]
  assert set(m["rules"]) == {"K1", "K2", "K3"} and J["models"]["gemma2_2b"] is None
  # the stand-in examples-100 are Qwen's A0: all-case mean 0.330, plain 2.557, no-cost 0.433 vs the rule 0.974 (TARGETED_TEST3_RESULTS.md)
  assert abs(m["arm_means"]["ex100"] - 0.330) < 2e-3 and abs(m["arm_means"]["plain"] - 2.557) < 2e-3
  assert m["rules"]["K1"]["holds"] and m["rules"]["K2"]["holds"]
  assert "Look not run." in txt and "wording fixed before the look" in txt
  assert J["predictions"]["P1"]["outcome"] is True and J["predictions"]["P4"]["outcome"] is None
  assert _guard() == before and not os.path.exists(os.path.join(ROOT, "TEST3M_RESULTS.md"))


def test_look_script_refuses_without_token_and_pin():
  r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "test3m_look.py"), "--model", "mistral7b_v03", "--look"], cwd=ROOT,
                     capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != "HARNESS_PIN_REF"})
  assert r.returncode != 0 and "lock-token" in (r.stderr + r.stdout)


def _report(d):
  return subprocess.run([sys.executable, os.path.join(ROOT, "tools", "test3m_report.py"), "--root", d], capture_output=True, text=True, cwd=ROOT,
                        env=dict(os.environ, PYTHONPATH=ROOT))


def test_report_refuses_misaligned_cases():
  d = tempfile.mkdtemp(); _stand_ins(d)
  p = sorted(q for q in glob.glob(os.path.join(d, "runs", "haggling", "mistral7b_v03", "*.json")) if "shuffled" in json.load(open(q))["solver"])[0]
  r = json.load(open(p)); r["cases"] = [x for x in r["cases"] if x["planted"]] + [x for x in r["cases"] if not x["planted"]][1:]
  json.dump(r, open(p, "w"))
  out = _report(d)
  assert out.returncode != 0 and "different test3 cases" in (out.stderr + out.stdout)


def test_report_refuses_records_not_in_the_freeze():
  d = tempfile.mkdtemp(); _stand_ins(d)
  fp = os.path.join(d, "demo", "gen", "test3m_freeze_mistral7b_v03.json")
  fz = json.load(open(fp)); fz["arms"] = fz["arms"][1:]; json.dump(fz, open(fp, "w"))
  out = _report(d)
  assert out.returncode != 0 and "differ from the freeze" in (out.stderr + out.stdout)
