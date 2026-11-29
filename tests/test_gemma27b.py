"""Gemma 27B code items (GEMMA27B_PLAN.md, G1 changes 4 and 7). CPU only; nothing is written outside scratch."""
import importlib, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _order(argv):
  code = f"""import sys; sys.argv = {argv!r}
import scripts.llama_step5 as S
calls = []
S.run = lambda arm, n, lr, seed: calls.append((arm, n, seed))
S.select_b = lambda lr: 0.1
S.main(); print(calls)"""
  out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, check=True).stdout
  return eval(out.strip().splitlines()[-1])


def test_g27_order_controls_before_examples25():
  c = _order(["x", "--model", "gemma2_27b", "--order", "g27", "--budget-stop-h", "8"])
  assert c == [("claude_examples", 100, 0), ("claude_examples", 100, 0), ("claude_examples", 100, 1), ("claude_examples", 100, 2),
               ("cheapest_label", 100, 0), ("cheapest_label", 25, 0), ("shuffled_claude", 100, 0), ("claude_examples", 25, 0)]


def test_default_order_unchanged():
  c = _order(["x", "--model", "gemma2_2b"])
  assert c[4:] == [("claude_examples", 25, 0), ("cheapest_label", 25, 0), ("cheapest_label", 100, 0), ("shuffled_claude", 100, 0)]


def test_backup_prefixes():
  for model, tag, probe in (("gemma2_27b", "gemma27b", "gemm27"), ("gemma2_2b", "gemma2b", "gemm"), ("mistral7b_v03", "mistral", "mist")):
    out = subprocess.run([sys.executable, "-c", "import sys; sys.argv=['x','--model',%r]; __file__='scripts/backup_llama_artifacts.py'; exec(open(__file__).read().split('def sha')[0]); print(TAG, PROBE_DIR)" % model],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    assert out == [tag, probe], (model, out)
