"""tools/test3m_report_g.py on stand-in records (Qwen's test3 records relabelled as a Gemma 2B look) in a scratch folder only."""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
from test_test3m import _stand_ins  # noqa: E402


def test_gemma_report_on_stand_ins():
  d = tempfile.mkdtemp(); _stand_ins(d, model="gemma2_2b")
  r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "test3m_report_g.py"), "--root", d], capture_output=True, text=True, cwd=ROOT,
                     env=dict(os.environ, PYTHONPATH=ROOT))
  assert r.returncode == 0, r.stderr[-2000:]
  txt = open(os.path.join(d, "TEST3M_GEMMA_RESULTS.md")).read()
  assert "plain Gemma 2B is better than uniform" in txt and "for both models" not in txt and "Model-free references:" in txt
  J = json.load(open(os.path.join(d, "demo_out", "test3m_gemma_report.json")))
  assert J["predictions_gemma"]["P4"]["outcome"] is True and J["predictions_gemma"]["P8"]["outcome"] is None
  assert J["models"]["gemma2_2b"]["planted_nocost_fail_seeds_distinct"] in (0, 1, 2, 3)
  assert not os.path.exists(os.path.join(ROOT, "TEST3M_GEMMA_RESULTS.md"))
