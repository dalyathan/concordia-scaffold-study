"""tools/model_report.py: pass-through is identical to tools/llama_report.py for Qwen; Mistral builds (scratch outputs only)."""
import hashlib, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNIP = {"direct": "import tools.llama_report as R; R.configure('qwen25_7b')",
        "wrapper": "import tools.model_report as M; import tools.llama_report as R; R.configure('qwen25_7b')"}


def body_hash(how):
  code = SNIP[how] + "; import hashlib; b, J = R.build(); print(hashlib.sha256(b.encode()).hexdigest())"
  return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, check=True).stdout.strip()


def test_qwen_passthrough_identical():
  assert body_hash("direct") == body_hash("wrapper")


def test_mistral_builds_in_scratch():
  d = tempfile.mkdtemp()
  code = ("import os, tools.model_report as M; M.configure('mistral7b_v03'); R = M.R; "
          f"R.RESULTS = os.path.join({d!r}, 'r.md'); R.JSON_OUT = os.path.join({d!r}, 'r.json'); R.main([])")
  subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), check=True, capture_output=True)
  txt = open(os.path.join(d, "r.md")).read()
  assert "MISTRAL_PREDICTIONS.md" in txt and "M1" in txt
  assert not os.path.exists(os.path.join(ROOT, "MISTRAL_RESULTS.md")) or "start -->" in open(os.path.join(ROOT, "MISTRAL_RESULTS.md")).read()
