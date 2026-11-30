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


def _report_with(src_commit, model, d):
  """the report for `model` written to scratch by tools/model_report.py as of `src_commit` (or the working tree when None)"""
  mod = "tools.model_report"
  if src_commit:
    os.makedirs(os.path.join(d, "old"), exist_ok=True)
    open(os.path.join(d, "old", "mr_old.py"), "w").write(subprocess.run(["git", "show", f"{src_commit}:tools/model_report.py"], cwd=ROOT,
                                                                        capture_output=True, text=True, check=True).stdout)
    mod = "mr_old"
  out = os.path.join(d, "old" if src_commit else "new"); os.makedirs(out, exist_ok=True)
  res = {"mistral7b_v03": "MISTRAL_RESULTS.md", "gemma2_2b": "GEMMA2B_RESULTS.md"}[model]
  run(f"""import os, sys, shutil; sys.path.insert(0, {os.path.join(d, 'old')!r}); import {mod} as M; M.ROOT = {ROOT!r}; M.configure({model!r}); R = M.R
R.RESULTS = os.path.join({out!r}, 'r.md'); R.JSON_OUT = os.path.join({out!r}, 'r.json')
shutil.copy(os.path.join({ROOT!r}, {res!r}), R.RESULTS); R.main([])""")
  return open(os.path.join(out, "r.md")).read() + open(os.path.join(out, "r.json")).read()


PRE_27B = "a529880"   # last commit before the 27B report entries (the reports the looks froze were written by this code's behaviour)


def test_mistral_report_unchanged_by_later_models():
  d = tempfile.mkdtemp(); before = mtimes()
  assert _report_with(PRE_27B, "mistral7b_v03", d) == _report_with(None, "mistral7b_v03", d)
  assert mtimes() == before


GUARD += ["GEMMA2B_RESULTS.md", "demo_out/gemma2b_report.json"]


def test_every_gemma27b_prediction_path_on_real_shaped_records():
  out = run("""import tools.model_report as M, tools.llama_report as R
R.configure('qwen25_7b'); R.qwen_predictions = M.gemma27b_predictions; R.three_model_table = M.six_model_table
body, J = R.build()
assert '## Six models' in body and 'A100' in body
for p in J['predictions']: print(p['id'], '|', p['verdict'], '|', p['brier'])""")
  rows = {l.split(" | ")[0]: l for l in out.strip().splitlines()}
  assert set(rows) == {f"P27-G{i}" for i in range(1, 11)}, rows
  assert not any("not testable" in v for v in rows.values()), rows


def test_gemma27b_cut_arms_are_not_testable():
  """an arm the 8 GPU-h stop cuts leaves its predictions 'not testable', never scored on fewer seeds (GEMMA27B_PLAN.md G1 change 4)"""
  out = run("""import tools.model_report as M, tools.llama_report as R
R.configure('qwen25_7b')
arms, L, gem, J = {}, {}, {}, {}
body, J0 = R.build()
class Cut(dict):
  def get(self, k, d=None): return None if k in ('ex100', 'scrambled N=100') else dict.get(self, k, d)
import inspect
src = inspect.getsource(R.build)
J = {}
M.R.qwen_predictions = M.gemma27b_predictions
out = M.gemma27b_predictions({}, Cut(), {}, J)
for p in J['predictions']: print(p['id'], '|', p['verdict'])""")
  rows = {l.split(" | ")[0]: l for l in out.strip().splitlines()}
  assert set(rows) == {f"P27-G{i}" for i in range(1, 11)}
  assert all("not testable" in v for v in rows.values()), rows


def test_gemma27b_readout_folder_is_separate_from_the_2b():
  import re
  for f in ("scripts/llama_readout_probe.py", "scripts/llama_freegen_check.py"):
    line = next(l for l in open(os.path.join(ROOT, f)) if l.strip().startswith("odir = "))
    expr = re.search(r"odir = (.*?)\s*(#|$)", line.strip()).group(1)
    for model, want in (("gemma2_27b", "gemm27"), ("gemma2_2b", "gemm"), ("mistral7b_v03", "mist"), ("qwen25_7b", "qwen"), ("llama31_8b", "llama")):
      a = type("A", (), {"model": model})
      assert eval(expr, {"os": os, "ROOT": ROOT, "a": a}) == os.path.join(ROOT, "demo_out", want), (f, model)
  assert __import__("tools.model_report", fromlist=["NEW"]).NEW["gemma2_27b"][1] == "gemm27"


def test_gemma2b_report_unchanged_by_the_27b_entries():
  d = tempfile.mkdtemp(); before = mtimes()
  assert _report_with(PRE_27B, "gemma2_2b", d) == _report_with(None, "gemma2_2b", d)
  assert mtimes() == before


def test_every_qwen32b_prediction_path_on_real_shaped_records():
  out = run("""import tools.model_report as M, tools.llama_report as R
R.configure('qwen25_7b'); R.qwen_predictions = M.qwen32b_predictions; R.three_model_table = M.seven_model_table
body, J = R.build()
assert '## Seven models' in body and 'Gemma 27B' in body
for p in J['predictions']: print(p['id'], '|', p['verdict'], '|', p['brier'])""")
  rows = {l.split(" | ")[0]: l for l in out.strip().splitlines()}
  assert set(rows) == {f"Q32-{i}" for i in range(1, 12)}, rows
  smoke = os.path.exists(os.path.join(ROOT, "demo_out", "qwen32", "memory_smoke.json"))
  assert [k for k, v in rows.items() if "not testable" in v] == ([] if smoke else ["Q32-10"]), rows      # Q32-10 needs the smoke file


def test_qwen32b_cut_arms_are_not_testable():
  out = run("""import tempfile, tools.model_report as M
M.ROOT = tempfile.mkdtemp()   # no memory_smoke.json here
class Cut(dict):
  def get(self, k, d=None): return None if k in ('ex100', 'scrambled N=100') else dict.get(self, k, d)
J = {}
M.qwen32b_predictions({}, Cut(), {}, J)
for p in J['predictions']: print(p['id'], '|', p['verdict'])""")
  rows = {l.split(" | ")[0]: l for l in out.strip().splitlines()}
  assert set(rows) == {f"Q32-{i}" for i in range(1, 12)}
  assert all("not testable" in v for v in rows.values()), rows


def test_qwen32b_memory_item_reads_the_smoke_file():
  out = run("""import json, os, tempfile, tools.model_report as M
d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, 'demo_out', 'qwen32'))
M.ROOT = d
for smoke in ({'peak_gb': 70.1, 'total_gb': 85.1}, {'oom': 'x'}):
  json.dump(smoke, open(os.path.join(d, 'demo_out', 'qwen32', 'memory_smoke.json'), 'w'))
  J = {}; M.qwen32b_predictions({}, {}, {}, J)
  print([p['observed'] + ' | ' + p['brier'] for p in J['predictions'] if p['id'] == 'Q32-10'][0])""")
  a, b = out.strip().splitlines()[-2:]
  assert a.startswith("peak 70.1 of 85.1 GB") and "0.090 (p 0.7, outcome yes)" in a, a
  assert b.startswith("out of memory") and "0.490 (p 0.7, outcome no)" in b, b


def test_cli_entry_point_is_last_so_every_model_configures():
  """the 32B functions were once defined after the __main__ guard (NameError at run time); every model must configure from the script itself"""
  src = open(os.path.join(ROOT, "tools", "model_report.py")).read()
  assert src.rstrip().endswith('sys.exit(main(sys.argv[1:]))')
  out = run("""import tools.model_report as M
for m in ('mistral7b_v03', 'gemma2_2b', 'gemma2_27b', 'qwen25_32b'): M.configure(m); print(m, 'ok')""")
  assert out.count(" ok") == 4, out
