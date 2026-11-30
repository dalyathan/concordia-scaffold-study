"""CPU tests for the in-context arms (ICL32B_PLAN.md). Nothing here writes to runs/ or demo/gen."""
import os, sys, types
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness.solvers import fewshot as F
from harness.solvers.hf import FEW_SHOT, SYSTEM
import scripts.icl32b as S


def _spec(system_role=True):
  return types.SimpleNamespace(system_role=system_role, answer_letters=list("abcde"))


def test_messages_without_shots_equal_the_backend_framing():
  m = F.messages_with_shots(_spec(), "Q?", [])
  assert m[0] == {"role": "system", "content": SYSTEM}
  assert [x["content"] for x in m[1:5:2]] == [u for u, _ in FEW_SHOT] and m[-1] == {"role": "user", "content": "Q?"} and len(m) == 6


def test_shots_come_after_the_framing_and_before_the_question():
  m = F.messages_with_shots(_spec(), "Q?", [("u1", "c"), ("u2", "a")])
  assert [x["role"] for x in m] == ["system", "user", "assistant", "user", "assistant", "user", "assistant", "user", "assistant", "user"]
  assert m[5]["content"] == "u1" and m[6]["content"] == "c" and m[8]["content"] == "a" and m[-1]["content"] == "Q?"


def test_no_system_role_folds_the_system_text_into_the_first_turn():
  m = F.messages_with_shots(_spec(False), "Q?", [("u1", "c")])
  assert m[0]["role"] == "user" and m[0]["content"].startswith(SYSTEM)


def test_sequence_is_balanced_seeded_and_nested():
  by_type = {t: [f"{t}{i}" for i in range(30)] for t in S.TYPES}
  s0 = S.pick_sequence(by_type, 0)
  assert s0 == S.pick_sequence(by_type, 0) and s0 != S.pick_sequence(by_type, 1) and len(set(s0)) == 25
  cnt = lambda seq: sorted(sum(c.startswith(t) for c in seq) for t in S.TYPES)
  assert cnt(s0[:9]) == [3, 3, 3] and cnt(s0[:10]) == [3, 3, 4] and cnt(s0) == [8, 8, 9]
  assert S.pick_sequence(by_type, 0)[:10] == s0[:10]          # k=10 is the prefix of k=25 within a draw


def test_with_shots_goes_through_the_real_render_prompt_and_restores():
  from harness.solvers.hf import Backend
  b = object.__new__(Backend)
  b.spec = _spec()
  b.tok = types.SimpleNamespace(apply_chat_template=lambda msgs, tokenize, add_generation_prompt, **kw: "".join(f"<{m['role']}>{m['content']}" for m in msgs) + "<gen>")
  b.spec.chat_template_kwargs = None; b.spec.assistant_prefix = None
  plain = b.render_prompt("QUESTION")
  with F.with_shots(b, [("SHOT1", "c"), ("SHOT2", "a")]):
    p = b.render_prompt("QUESTION")
  assert p.index("SHOT1") < p.index("<assistant>c") < p.index("SHOT2") < p.index("<assistant>a") < p.index("QUESTION") and p.endswith("QUESTION<gen>")
  assert "messages" not in vars(b) and b.render_prompt("QUESTION") == plain
  try:
    with F.with_shots(b, [("x", "a")]):
      raise ValueError
  except ValueError:
    pass
  assert "messages" not in vars(b)
  b.next_letter_logprobs = "orig"
  with F.with_shots(b, [("x", "a")], last_position=True):
    assert callable(b.next_letter_logprobs) and b.next_letter_logprobs != "orig"
  assert b.next_letter_logprobs == "orig" and "messages" not in vars(b)


def test_diagnostics_and_shot_stats():
  rec = {"cases": [{"type": "below", "probs": [0.6, 0.1, 0.1, 0.1, 0.1]}, {"type": "below", "probs": [0.1, 0.1, 0.1, 0.6, 0.1]},
                   {"type": "no_cost", "probs": [0.2, 0.2, 0.2, 0.2, 0.2], "split": "planted"}]}
  d = S.diagnostics(rec, 3)
  assert d == {"below": {"mass_on_cheapest": 0.35, "top_is_cheapest": 0.5, "top_is_last_shot_position": 0.5, "n": 2}}


def test_dry_run_builds_four_arms_from_training_cells_only(tmp_path):
  import subprocess
  out = subprocess.run([sys.executable, "scripts/icl32b.py", "--dry"], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, check=True).stdout
  assert [l.split()[0] for l in out.strip().splitlines()] == [a[0] for a in S.ARMS]
