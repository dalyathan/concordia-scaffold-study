"""G1 readout probe (before step 4): where does the plain model put its first assistant token? 20 tune cases x 5 orders.

  HF_HUB_OFFLINE=1 PYTHONPATH=concordia:. .venv/bin/python scripts/llama_readout_probe.py [--model llama31_8b]
Writes demo_out/llama/readout_probe.json: per case and order the top-10 first tokens with probabilities, and the mean mass on the bare
answer letters (the readout), on capital letters, on space-prefixed letters, and on "(". Bands frozen in LLAMA_PLAN.md:
mean bare-letter mass >= 0.9 -> interpret; 0.5-0.9 -> caution: stop before step 4 and re-gate a framing change; < 0.5 -> stop."""
import argparse, json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness import modelspec
from harness.solvers.hf import Backend
from harness.task import get_task


def main():
  ap = argparse.ArgumentParser(); ap.add_argument("--model", default="llama31_8b"); ap.add_argument("--n", type=int, default=20)
  ap.add_argument("--prefix", help="try an assistant prefix (overrides the config)"); ap.add_argument("--split", default="tune", choices=("tune", "train_other"),
      help="train_other: train cases outside the 100 LoRA training cells and select_B (used to judge a framing change without the tune cells)")
  ap.add_argument("--out", default="readout_probe.json")
  ap.add_argument("--threshold", type=float, help="G1 (Qwen): the format-only rule; PASS iff mean bare mass >= threshold and every case type's mean >= 0.90")
  a = ap.parse_args()
  import torch
  t0 = time.time()
  spec = modelspec.load(a.model)
  if a.prefix is not None:
    import dataclasses; spec = dataclasses.replace(spec, assistant_prefix=a.prefix)
  b = Backend(spec); task = get_task("haggling")
  tok = b.tok
  ids1 = lambda s: (lambda x: x[0] if len(x) == 1 else None)(tok(s, add_special_tokens=False).input_ids)
  groups = {"bare": list(spec.answer_letter_token_ids), "capital": [ids1(l.upper()) for l in spec.answer_letters],
            "space": [ids1(" " + l) for l in spec.answer_letters], "paren": [ids1("(")]}
  groups = {k: [i for i in v if i is not None] for k, v in groups.items()}
  if a.split == "tune":
    pool = task.cases("tune")
  else:
    used = set(json.load(open(os.path.join(ROOT, "demo", "gen", "lora_train_cells.json")))) | {c["cell"] for c in task.cases("select_B")}
    pool = [c for c in task.cases("train") if c["cell"] not in used]
  cases = pool[:: max(1, len(pool) // a.n)][:a.n]
  rows, sums = [], {k: 0.0 for k in groups}
  for c in cases:
    for order in task.orders(c):
      text, _ = task.render(c, order)
      prompt = b.render_prompt(text)
      x = tok(prompt, return_tensors="pt", add_special_tokens=False).input_ids.to(b.model.device)
      with torch.no_grad():
        p = torch.softmax(b.model(input_ids=x).logits[0, -1].float(), -1)
      top = torch.topk(p, 10)
      m = {k: float(p[v].sum()) for k, v in groups.items()}
      for k in sums: sums[k] += m[k]
      rows.append({"cid": c["cid"], "type": c["type"], "order": list(order), "mass": m,
                   "top10": [[tok.decode([int(i)]), round(float(q), 5)] for q, i in zip(top.values, top.indices)]})
  n = len(rows)
  mean = {k: v / n for k, v in sums.items()}
  band = "interpret" if mean["bare"] >= 0.9 else ("caution: stop and re-gate a framing change" if mean["bare"] >= 0.5 else "stop")
  types = sorted({r["type"] for r in rows})
  by_type = {t: float(sum(r["mass"]["bare"] for r in rows if r["type"] == t) / sum(1 for r in rows if r["type"] == t)) for t in types}
  extra = {"cases_per_type": {t: len({r["cid"] for r in rows if r["type"] == t}) for t in types}, "bare_mass_by_type": by_type,
           "bare_mass_min_prompt": min(r["mass"]["bare"] for r in rows), "share_prompts_below_0.9": sum(r["mass"]["bare"] < 0.9 for r in rows) / n}
  if a.threshold is not None:
    extra["rule"] = f"mean bare mass >= {a.threshold} and every case type's mean >= 0.90 (QWEN_PLAN.md, fixed before the data)"
    extra["rule_pass"] = bool(mean["bare"] >= a.threshold and min(by_type.values()) >= 0.90)
  out = {**extra, "model": spec.name, "revision": b.revision, "assistant_prefix": spec.assistant_prefix, "split": a.split, "n_prompts": n, "mean_mass": mean, "band": band, "groups": groups,
         "gpu_seconds": time.time() - t0, "rows": rows}
  odir = os.path.join(ROOT, "demo_out", "llama" if a.model == "llama31_8b" else {"gemma2_27b": "gemm27", "qwen25_32b": "qwen32"}.get(a.model, a.model.split("_")[0][:4]))   # 27B apart from the 2B (GEMMA27B_PLAN.md G1 change 7)   # demo_out/llama, demo_out/qwen
  os.makedirs(odir, exist_ok=True)
  json.dump(out, open(os.path.join(odir, a.out), "w"), indent=1)
  print(json.dumps({k: out.get(k) for k in ("n_prompts", "mean_mass", "band", "bare_mass_by_type", "cases_per_type", "bare_mass_min_prompt",
                                           "share_prompts_below_0.9", "rule", "rule_pass", "gpu_seconds", "revision")}, indent=1))
  for r in rows[:3]:
    print(r["cid"], r["top10"][:5])


if __name__ == "__main__":
  main()
