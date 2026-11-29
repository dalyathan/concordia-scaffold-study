"""Diagnostic (GPU, no records written): where does train_lora's zero-adapter forward differ from the scoring path?
  HF_HUB_OFFLINE=1 PYTHONPATH=concordia:. .venv/bin/python scripts/diag_train_parity.py --model mistral7b_v03
Prints the max |difference| in letter log-probs (nats) on three train prompts after each setup step of harness/train_lora.py."""
import argparse, sys, os

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import modelspec
from harness.solvers.hf import Backend
from harness.tasks.haggling import HagglingTask

ap = argparse.ArgumentParser(); ap.add_argument("--model", default="mistral7b_v03"); a = ap.parse_args()
spec = modelspec.load(a.model)
b = Backend(spec)
model, tok = b.model, b.tok
L = torch.tensor(list(spec.answer_letter_token_ids))
task = HagglingTask()
cases = task.cases("train")[:3]
texts = [task.render(c, list(task.orders(c))[0])[0] for c in cases]
ids_ = [tok(b.render_prompt(t), return_tensors="pt", add_special_tokens=False).input_ids[0] for t in texts]


def train_path(ids, use_cache=False):
  h = model.model(input_ids=ids[None].to(model.device), use_cache=use_cache).last_hidden_state[:, -1]
  return torch.log_softmax(model.lm_head(h).float(), -1)[0, L.to(model.device)].cpu().numpy()


def full_path(ids, use_cache=None):
  kw = {} if use_cache is None else {"use_cache": use_cache}
  lg = model(input_ids=ids[None].to(model.device), **kw).logits[0, -1].float()
  return torch.log_softmax(lg, -1)[L.to(model.device)].cpu().numpy()


def report(stage):
  model.eval()
  with torch.no_grad():
    rows = []
    for t, ids in zip(texts, ids_):
      ref, _ = b.next_letter_logprobs(t)
      ref = np.array([ref[l] for l in spec.answer_letters])
      rows.append((np.abs(train_path(ids) - ref).max(), np.abs(train_path(ids, True) - ref).max(),
                   np.abs(full_path(ids, False) - ref).max(), np.abs(full_path(ids) - ref).max()))
  r = np.max(rows, axis=0)
  print(f"{stage:38s} train(use_cache=False) {r[0]:.4f} | train(cache) {r[1]:.4f} | full(use_cache=False) {r[2]:.4f} | full(default) {r[3]:.4f}", flush=True)


print("config: sliding_window", getattr(model.config, "sliding_window", None), "attn", model.config._attn_implementation,
      "prompt tokens", [len(x) for x in ids_], flush=True)
report("plain model")
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
report("after gradient_checkpointing_enable")
from peft import LoraConfig, get_peft_model
pm = get_peft_model(model, LoraConfig(r=4, lora_alpha=8, lora_dropout=0.0, bias="none", target_modules=list(spec.lora_target_modules), task_type="CAUSAL_LM"))
for _, p in pm.named_parameters():
  if p.requires_grad:
    p.data = p.data.float()
b.peft = pm
report("after peft wrap (fp32 LoRA, zero B)")
