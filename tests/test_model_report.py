"""tools/model_report.py (MISTRAL_PLAN.md, G1). Everything is written to scratch folders; real result files are never touched.
  - pass-through: model_report.main for Llama and Qwen writes byte-identical files to llama_report.main (same records, scratch outputs);
  - every M1-M13 path runs on real-shaped records (Qwen's, scored with the Mistral functions) and yields a verdict;
  - a Mistral build with no records works and keeps the Mistral paths (no silent reconfiguration)."""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARD = ["LLAMA_RESULTS.md", "QWEN_RESULTS.md", "MISTRAL_RESULTS.md", "demo_out/llama_report.json", "demo_out/qwen_report.json", "demo_out/mistral_report.json"]


def run(code):
  return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, check=True).stdout


def mtimes():
  return {p: os.path.getmtime(os.path.join(ROOT, p)) for p in GUARD if os.path.exists(os.path.join(ROOT, p))}


def scratch_main(entry, model, d):
  name = {"llama31_8b": "LLAMA", "qwen25_7b": "QWEN"}[model]
  shutil.copy(os.path.join(ROOT, f"{name}_RESULTS.md"), os.path.join(d, "r.md"))
  pre = ("import tools.model_report as M; R = M.R" if entry == "wrapper" else "import tools.llama_report as R")
  conf = "" if model == "llama31_8b" else ("R.configure('qwen25_7b'); " if entry == "direct" else "")
  call = "R.main([])" if entry == "direct" else (f"M.main(['--model', '{model}'])" if model != "llama31_8b" else "M.main([])")
  # the wrapper passes Qwen straight through to R.main, which configures itself; redirect outputs by patching configure's result
  return run(f"""{pre}
import os
orig = R.configure
def conf(m):
  orig(m); R.RESULTS = os.path.join({d!r}, 'r.md'); R.JSON_OUT = os.path.join({d!r}, 'r.json')
R.configure = conf
R.RESULTS = os.path.join({d!r}, 'r.md'); R.JSON_OUT = os.path.join({d!r}, 'r.json')
{conf.replace('R.configure', 'conf') if conf else ''}{call}
print(open(os.path.join({d!r}, 'r.md')).read() + open(os.path.join({d!r}, 'r.json')).read())""")


def test_passthrough_identical_llama_and_qwen():
  before = mtimes()
  for model in ("llama31_8b", "qwen25_7b"):
    d = tempfile.mkdtemp()
    a = scratch_main("direct", model, d); b = scratch_main("wrapper", model, d)
    assert a == b and len(a) > 1000, model
  assert mtimes() == before


def test_every_mistral_prediction_path_on_real_shaped_records():
  out = run("""import tools.model_report as M, tools.llama_report as R
R.configure('qwen25_7b'); R.qwen_predictions = M.mistral_predictions; R.three_model_table = M.four_model_table
body, J = R.build()
for p in J['predictions']: print(p['id'], '|', p['verdict'], '|', p['brier'])""")
  rows = {l.split(" | ")[0]: l for l in out.strip().splitlines()}
  assert set(rows) == {f"M{i}" for i in range(1, 14)}, rows
  assert not any("not testable" in v for v in rows.values()), rows
  assert "1 of 3" not in rows["M11"]


def test_mistral_build_in_scratch_keeps_paths():
  d = tempfile.mkdtemp(); before = mtimes()
  out = run(f"""import os, tools.model_report as M; M.configure('mistral7b_v03'); R = M.R
R.RESULTS = os.path.join({d!r}, 'MISTRAL_r.md'); R.JSON_OUT = os.path.join({d!r}, 'r.json'); R.main([]); print(R.MODEL, R.READOUT_DIR)""")
  last = out.strip().splitlines()[-1].split()
  assert last[0] == "mistral7b_v03" and last[1].endswith("demo_out/mist")
  txt = open(os.path.join(d, "MISTRAL_r.md")).read()
  assert "MISTRAL_PREDICTIONS.md" in txt
  assert mtimes() == before


def test_every_gemma2b_prediction_path_on_real_shaped_records():
  out = run("""import tools.model_report as M, tools.llama_report as R
R.configure('qwen25_7b'); R.qwen_predictions = M.gemma2b_predictions; R.three_model_table = M.five_model_table
body, J = R.build()
assert '## Five models' in body
for p in J['predictions']: print(p['id'], '|', p['verdict'], '|', p['brier'])""")
  rows = {l.split(" | ")[0]: l for l in out.strip().splitlines()}
  assert set(rows) == {f"S{i}" for i in range(1, 15)}, rows
  assert not any("not testable" in v for v in rows.values()), rows


def test_mistral_report_unchanged_by_later_models():
  d = tempfile.mkdtemp(); before = mtimes()
  run(f"""import os, shutil, tools.model_report as M; M.configure('mistral7b_v03'); R = M.R
shutil.copy(os.path.join({ROOT!r}, 'MISTRAL_RESULTS.md'), os.path.join({d!r}, 'r.md'))
R.RESULTS = os.path.join({d!r}, 'r.md'); R.JSON_OUT = os.path.join({d!r}, 'r.json'); R.main([])""")
  assert open(os.path.join(d, "r.md")).read() == open(os.path.join(ROOT, "MISTRAL_RESULTS.md")).read()
  assert mtimes() == before
