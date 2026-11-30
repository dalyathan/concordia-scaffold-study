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


def lastpos_logprobs(b, user, lesson=None, hooks=(), prefix=None):
  """Same readout as hf.Backend.next_letter_logprobs for a model without a final logit soft-cap, but the output head is applied to the last position only
  (the hidden states of the whole prompt are still computed). Backend.next_letter_logprobs asks for logits at every position, which for a 15k-token prompt
  are 15k x 152k float32 values (9 GB) and ran the 32B out of memory (ICL32B_PLAN.md, deviation 1)."""
  torch = b.torch
  prompt = b.render_prompt(user, lesson, prefix)
  ids = b.tok(prompt, return_tensors="pt", add_special_tokens=False).input_ids.to(b.model.device)
  assert not hooks and getattr(b.model.config, "final_logit_softcapping", None) is None
  with torch.no_grad():
    hid = b.model.get_decoder()(input_ids=ids, use_cache=False).last_hidden_state[:, -1:]
    logits = b.model.get_output_embeddings()(hid).float()[0, 0]
  lp = torch.log_softmax(logits, dim=-1)
  return {l: float(lp[i]) for l, i in zip(b.spec.answer_letters, b.spec.answer_letter_token_ids)}, prompt


@contextlib.contextmanager
def with_shots(backend, shots, last_position=False):
  """Swap the backend's `messages` (and, with last_position, its `next_letter_logprobs`) inside the block and restore them afterwards, also on an exception."""
  names = ["messages"] + (["next_letter_logprobs"] if last_position else [])
  had = {n: n in vars(backend) for n in names}
  old = {n: vars(backend).get(n) for n in names}
  backend.messages = lambda user, lesson=None: messages_with_shots(backend.spec, user, shots, lesson)
  if last_position:
    backend.next_letter_logprobs = lambda user, lesson=None, hooks=(), prefix=None: lastpos_logprobs(backend, user, lesson, hooks, prefix)
  try:
    yield backend
  finally:
    for n in names:
      if had[n]:
        setattr(backend, n, old[n])
      else:
        delattr(backend, n)


class InContextSolver(_HFSolver):
  """name: icl:<label> (one solver name per arm and draw, so records never pool). shots: list of (user_text, assistant_letter); info: what they are (cell ids,
  orders, label arm, draw), recorded in the run record with a hash of the shots."""
  name = "icl"

  def __init__(self, backend, label: str, shots, info: dict, last_position: bool = False):
    super().__init__(backend)
    self.last_position = last_position
    self.name = "icl:" + label
    self.shots = [(u, a) for u, a in shots]
    self.info = info

  def _extra(self):
    return {"n_shots": len(self.shots), "shots_sha256": _sha(json.dumps(self.shots, sort_keys=True).encode()), "placement": "earlier chat turns after the fixed framing", "readout_head": "last position only" if self.last_position else "all positions (Backend default)", **self.info}

  def letter_probs(self, task, case, order):
    with with_shots(self.b, self.shots, self.last_position):
      return super().letter_probs(task, case, order)
