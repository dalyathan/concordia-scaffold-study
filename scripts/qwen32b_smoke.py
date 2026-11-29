"""Memory smoke for Qwen 2.5 32B (QWEN32B_PLAN.md, copy of scripts/gemma27b_smoke.py). Infrastructure, not a run: no record, no adapter kept.

  HF_HUB_OFFLINE=1 PYTHONPATH=concordia:. .venv/bin/python scripts/qwen32b_smoke.py [--model qwen25_32b]

The frozen trainer's path (harness/train_lora.py: LoRA r=4 on the spec's modules, trainable weights in fp32, gradient checkpointing,
single-row head then soft-cap) is rebuilt here without editing the trainer: one forward and backward pass on the longest training prompt
(each step of the trainer is one example at a time), then the path check against the scoring path. Prints and writes peak memory, the
parity value and the seconds per forward/backward to demo_out/qwen32/memory_smoke.json. Exit 3 on out-of-memory (an infrastructure stop:
gradient checkpointing is already on; no quantisation is allowed)."""
import argparse, json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
  ap = argparse.ArgumentParser(); ap.add_argument("--model", default="qwen25_32b"); a = ap.parse_args()
  import numpy as np
  import torch
  from harness import modelspec
  from harness.solvers.hf import Backend
  from harness.task import get_task
  from harness.train_lora import TRAIN_CELLS
  spec, task = modelspec.load(a.model), get_task("haggling")
  _, allcases = task.build_all()
  by_id = {c["cid"]: c for c in allcases}
  tspec = json.load(open(TRAIN_CELLS))
  train = [by_id[f"{k}-n{v['name_variant']}"] for k, v in tspec.items()]
  t0 = time.time(); b = Backend(spec); load_s = time.time() - t0
  orders = list(task.orders(train[0]))
  texts = [task.render(c, orders[oi])[0] for c in train for oi in tspec[c["cell"]]["orders"]]
  lens = [len(b.tok(b.render_prompt(t), add_special_tokens=False).input_ids) for t in texts]
  longest = texts[int(np.argmax(lens))]
  model = b.model
  letter_ix = torch.tensor(list(spec.answer_letter_token_ids))
  from peft import LoraConfig, get_peft_model
  torch.manual_seed(0)
  cfg = LoraConfig(r=4, lora_alpha=8, lora_dropout=0.0, bias="none", target_modules=list(spec.lora_target_modules), task_type="CAUSAL_LM")
  pm = get_peft_model(model, cfg)
  for _, p in pm.named_parameters():
    if p.requires_grad:
      p.data = p.data.float()
  b.peft = pm
  model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
  cap = getattr(model.config, "final_logit_softcapping", None)

  def letter_lp(ids):
    hidden = model.model(input_ids=ids[None].to(model.device), use_cache=False).last_hidden_state[:, -1]
    logits = model.lm_head(hidden).float()
    if cap:
      logits = torch.tanh(logits / cap) * cap
    return torch.log_softmax(logits, dim=-1)[0, letter_ix.to(logits.device)]

  ids = b.tok(b.render_prompt(longest), return_tensors="pt", add_special_tokens=False).input_ids[0]
  out = {"model": a.model, "gpu": torch.cuda.get_device_name(0), "load_seconds": load_s, "longest_prompt_tokens": int(ids.shape[0]),
         "n_examples": len(texts), "weights_gb_allocated": torch.cuda.memory_allocated() / 1e9}
  model.eval()
  with torch.no_grad():
    lp = letter_lp(ids).cpu().numpy()
    ref, _ = b.next_letter_logprobs(longest)
    out["path_check_nats"] = float(np.max(np.abs(lp - np.array([ref[l] for l in spec.answer_letters]))))
  model.train()
  torch.cuda.reset_peak_memory_stats()
  try:
    times = []
    opt = torch.optim.AdamW([p for p in pm.parameters() if p.requires_grad], lr=1e-4)      # the trainer's optimizer state is part of the peak
    for _ in range(3):
      torch.cuda.synchronize(); t = time.time()
      loss = -letter_lp(ids)[0]; loss.backward(); opt.step(); opt.zero_grad(set_to_none=True)
      torch.cuda.synchronize(); times.append(time.time() - t)
  except torch.cuda.OutOfMemoryError as e:
    out["oom"] = str(e)[:300]; out["pass"] = False
    print(json.dumps(out), flush=True); write(out); sys.exit(3)
  out["peak_gb"] = torch.cuda.max_memory_allocated() / 1e9
  out["total_gb"] = torch.cuda.get_device_properties(0).total_memory / 1e9
  out["seconds_per_fwd_bwd_longest"] = times[-1]
  out["est_train_epoch_hours_upper"] = times[-1] * len(texts) / 3600      # every example at the longest length: an upper bound
  out["pass"] = bool(out["path_check_nats"] < 1e-2)       # the driver requires pass: true (a restart must not skip a failed smoke)
  print(json.dumps(out), flush=True); write(out)
  if not out["pass"]:
    sys.exit(f"path check {out['path_check_nats']} nats >= 1e-2 (the trainer would stop on the same check)")


def write(out):
  d = os.path.join(ROOT, "demo_out", "qwen32"); os.makedirs(d, exist_ok=True)
  json.dump(out, open(os.path.join(d, "memory_smoke.json"), "w"), indent=1)


if __name__ == "__main__":
  main()
