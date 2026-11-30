"""In-context worked examples (ICL32B_PLAN.md): the plain model with k labelled training examples shown as earlier chat turns, after the fixed two-turn
framing and before the question. No weights change. A new module: harness/solvers/hf.py is not edited; the extra turns are inserted by swapping the
backend's `messages` method for the duration of one letter_probs call.

Each shown example is the rendered prompt of one training cell (in one of its frozen orders) as a user turn, and the letter that shows the labelled grid
position as the assistant turn: the same prompt-answer pairs the LoRA arms train on, with the same read-out letter."""
from __future__ import annotations

import hashlib
import json

from harness.solvers.hf import _HFSolver, FEW_SHOT, SYSTEM


def _sha(b: bytes) -> str:
  return hashlib.sha256(b).hexdigest()


def messages_with_shots(spec, user: str, shots, lesson=None):
  """Same as hf.Backend.messages, with `shots` = [(user_text, assistant_letter), ...] inserted after the fixed two-turn framing."""
  text = user if lesson is None else lesson.rstrip() + "\n\n" + user
  msgs = [{"role": "system", "content": SYSTEM}] if spec.system_role else []
  for i, (u, a) in enumerate(FEW_SHOT):
    msgs += [{"role": "user", "content": (SYSTEM + "\n\n" + u) if (i == 0 and not spec.system_role) else u}, {"role": "assistant", "content": a}]
  for u, a in shots:
    msgs += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
  return msgs + [{"role": "user", "content": text}]


import contextlib


@contextlib.contextmanager
def with_shots(backend, shots, lesson_ignored=None):
  """Swap the backend's `messages` for the shots version inside the block and restore it afterwards, also on an exception."""
  had = "messages" in vars(backend)
  old = vars(backend).get("messages")
  backend.messages = lambda user, lesson=None: messages_with_shots(backend.spec, user, shots, lesson)
  try:
    yield backend
  finally:
    if had:
      backend.messages = old
    else:
      del backend.messages


class InContextSolver(_HFSolver):
  """name: icl:<label> (one solver name per arm and draw, so records never pool). shots: list of (user_text, assistant_letter); info: what they are (cell ids,
  orders, label arm, draw), recorded in the run record with a hash of the shots."""
  name = "icl"

  def __init__(self, backend, label: str, shots, info: dict):
    super().__init__(backend)
    self.name = "icl:" + label
    self.shots = [(u, a) for u, a in shots]
    self.info = info

  def _extra(self):
    return {"n_shots": len(self.shots), "shots_sha256": _sha(json.dumps(self.shots, sort_keys=True).encode()), "placement": "earlier chat turns after the fixed framing", **self.info}

  def letter_probs(self, task, case, order):
    with with_shots(self.b, self.shots):
      return super().letter_probs(task, case, order)
