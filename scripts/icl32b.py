"""ICL32B_PLAN.md: in-context worked examples on plain Qwen 2.5 32B, tune cases only (never a locked split).

  PYTHONPATH=concordia:. .venv/bin/python scripts/icl32b.py [--model qwen25_32b] [--only icl_k10_claude_d0,...] [--dry]

Per draw one type-balanced sequence of 25 training cells (round-robin over the types, each triple shuffled, seeded by the draw); the k=10 arms use its first 10 cells,
so k=10 is nested in k=25 within a draw. Each shown cell is rendered in its first frozen order; the assistant answer is the letter of its labelled grid position."""
import argparse, collections, json, os, random, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# name, k, label arm, draw (fixed order, cheapest first). The first four are the arms the predictions I-1..I-8 are written about.
ARMS = [("icl_k10_claude_d0", 10, "claude_examples", 0), ("icl_k10_claude_d1", 10, "claude_examples", 1),
        ("icl_k10_scrambled_d0", 10, "shuffled_claude", 0), ("icl_k25_claude_d0", 25, "claude_examples", 0),
        ("icl_k10_scrambled_d1", 10, "shuffled_claude", 1), ("icl_k25_claude_d1", 25, "claude_examples", 1)]
TYPES = ("below", "at_or_above", "no_cost")
ARM_STOP_S, TOTAL_STOP_S, MASS_FLOOR, MAX_PROMPT_TOKENS = 3600.0, 10800.0, 0.95, 30000


def pick_sequence(by_type, draw, n=25):
  """n cells, type-balanced in every prefix of length 3m (round-robin over TYPES, each consecutive triple shuffled), seeded by the draw alone."""
  rng = random.Random(f"icl32b:{draw}")
  pools = {t: rng.sample(sorted(by_type[t]), len(by_type[t])) for t in TYPES}
  out = []
  for i in range((n + 2) // 3):
    triple = [pools[t][i] for t in TYPES]
    rng.shuffle(triple)
    out += triple
  return out[:n]


def build_shots(task, spec, train_cells, labels, k, draw, orders_of):
  by_type = {t: [c["cid"] for c in train_cells if c["type"] == t] for t in TYPES}
  ids = pick_sequence(by_type, draw)[:k]
  by_id = {c["cid"]: c for c in train_cells}
  orders = list(task.orders(train_cells[0]))          # the five cyclic orders do not depend on the case
  shots, used = [], []
  for cid in ids:
    c = by_id[cid]
    oi = orders_of[c["cell"]][0]
    text, l2o = task.render(c, orders[oi])
    letter = next(l for l, o in l2o.items() if o == labels[cid])
    assert letter in spec.answer_letters
    shots.append((text, letter))
    used.append({"cid": cid, "type": c["type"], "order": oi, "label": labels[cid], "letter": letter})
  return shots, {"cells": used, "k": k, "draw": draw}


def shot_stats(info, claude, tune_vg, by_id):
  """Per arm: label histogram by grid position, the share of shown cells whose label differs from Claude's, and how many shown cells share (V, grid) with a tune cluster."""
  cells = info["cells"]
  return {"label_hist": dict(sorted(collections.Counter(c["label"] for c in cells).items())),
          "disagree_with_claude_shown": sum(c["label"] != claude[c["cid"]] for c in cells) / len(cells),
          "last_shot_label": cells[-1]["label"],
          "shared_V_grid_with_tune": sum((by_id[c["cid"]]["V"] if "V" in by_id[c["cid"]] else by_id[c["cid"]]["inputs"]["V"], by_id[c["cid"]]["grid_name"]) in tune_vg for c in cells)}


def diagnostics(rec, last_label):
  """From the run record: model's mean probability on the cheapest option (position 0), share of cases whose top option is the cheapest and is the last shot's position, by type."""
  by = collections.defaultdict(list)
  for c in rec["cases"]:
    if c.get("split") == "planted":
      continue
    p = c["probs"]; top = max(range(len(p)), key=lambda i: p[i])
    by[c["type"]].append((p[0], top == 0, top == last_label))
  return {t: {"mass_on_cheapest": sum(x[0] for x in v) / len(v), "top_is_cheapest": sum(x[1] for x in v) / len(v), "top_is_last_shot_position": sum(x[2] for x in v) / len(v), "n": len(v)} for t, v in by.items()}


def main():
  ap = argparse.ArgumentParser(); ap.add_argument("--model", default="qwen25_32b"); ap.add_argument("--only"); ap.add_argument("--dry", action="store_true")
  a = ap.parse_args()
  from harness import modelspec
  from harness.evaluate import evaluate
  from harness.task import get_task
  from harness import train_lora as T
  spec = modelspec.load(a.model)
  task = get_task("haggling")
  _, allcases = task.build_all()
  by_id = {c["cid"]: c for c in allcases}
  tspec = json.load(open(T.TRAIN_CELLS))
  full_ids = [f"{k}-n{v['name_variant']}" for k, v in tspec.items()]
  train = [by_id[i] for i in full_ids]
  assert len(train) == 100 and all(c["split"] == "train" for c in train)
  tune_cases = task.cases("tune")
  tune_cells = {c["cell"] for c in tune_cases}; sel_cells = {c["cell"] for c in task.cases("select_B")}
  assert not (tune_cells | sel_cells) & {c["cell"] for c in train}, "shown cells overlap tune or select_B"
  tune_vg = {(c["V"] if "V" in c else c["inputs"]["V"], c["grid_name"]) for c in tune_cases}
  orders_of = {c["cell"]: tspec[c["cell"]]["orders"] for c in train}
  only = a.only.split(",") if a.only else None
  log = open(os.path.join(ROOT, "logs", "icl32b.jsonl"), "a") if not a.dry and os.path.isdir(os.path.join(ROOT, "logs")) else None
  def note(**kw):
    kw["t"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()); print(json.dumps(kw), flush=True)
    if log: log.write(json.dumps(kw) + "\n"); log.flush()
  plan = []
  for name, k, arm, draw in ARMS:
    if only and name not in only:
      continue
    labels, claude = T.build_labels(arm, by_id, full_ids)
    shots, info = build_shots(task, spec, train, labels, k, draw, orders_of)
    info.update({"label_arm": arm, **shot_stats(info, claude, tune_vg, by_id)})
    plan.append((name, shots, info))
  if a.dry:
    for name, shots, info in plan:
      print(name, len(shots), {k_: v for k_, v in info.items() if k_ != "cells"})
    return 0
  from harness.solvers.hf import Backend, PlainSolver
  from harness.solvers.fewshot import InContextSolver, with_shots
  t0 = time.time(); b = Backend(spec); note(event="model loaded", seconds=time.time() - t0, revision=b.revision)
  zero, plain = InContextSolver(b, "parity", [], {}), PlainSolver(b)           # parity: no shots must give plain's prompt and probabilities
  for c in tune_cases[:3]:
    o = list(task.orders(c))[0]
    x, y = zero.letter_probs(task, c, o), plain.letter_probs(task, c, o)
    ok = x["prompt_sha256"] == y["prompt_sha256"] and all(abs(x["probs"][l] - y["probs"][l]) < 1e-9 for l in x["probs"])
    note(event="parity zero-shot vs plain", cid=c["cid"], ok=ok)
    if not ok:
      note(event="STOP: zero-shot prompt differs from plain"); return 2
  # readout parity of the two heads on a k=10 prompt (the k=10 arms ran with the Backend default, the k=25 arms use the last-position head)
  sh0 = plan[0][1][:10]
  for c in tune_cases[:3]:
    o = list(task.orders(c))[0]
    full, last = InContextSolver(b, "p1", sh0, {}), InContextSolver(b, "p2", sh0, {}, last_position=True)
    x, y = full.letter_probs(task, c, o), last.letter_probs(task, c, o)
    note(event="head parity (k10 prompt)", cid=c["cid"], max_abs_prob_diff=max(abs(x["probs"][l] - y["probs"][l]) for l in x["probs"]), same_prompt=x["prompt_sha256"] == y["prompt_sha256"])
  ctx_limit = min(MAX_PROMPT_TOKENS, getattr(b.model.config, "max_position_embeddings", MAX_PROMPT_TOKENS))
  total_s = 0.0
  for name, shots, info in plan:
    longest = max(tune_cases, key=lambda c: len(task.render(c, list(task.orders(c))[0])[0]))     # the longest tune prompt by text; token counts below are for it
    q = task.render(longest, list(task.orders(longest))[0])[0]
    with with_shots(b, shots):
      prompt = b.render_prompt(q)
    n_tok = len(b.tok(prompt, add_special_tokens=False).input_ids)
    assert all(u in prompt for u, _ in shots) and prompt.rstrip().endswith((spec.assistant_prefix or "").rstrip()) and q in prompt, f"{name}: shots or question missing from the rendered prompt"
    note(event="prompt check", solver=name, longest_tune_prompt_tokens=n_tok, limit=ctx_limit, **{k_: v for k_, v in info.items() if k_ != "cells"})
    if n_tok > ctx_limit:
      note(event="STOP: prompt longer than the context limit", solver=name); return 2
    s = InContextSolver(b, name, shots, info, last_position=name.startswith("icl_k25"))   # k=25 prompts (15k tokens) need the last-position head: full logits ran out of memory
    r = evaluate(task, s, "tune", 0, spec, {"step": "icl32b", "arm": name})
    gpu = r["timing"]["gpu_seconds"]; total_s += gpu
    mass = r["letter_mass"]["mean"]
    note(solver=name, soft=r["summary"]["soft_regret_mean"], by_type={k_: v["soft_regret_mean"] for k_, v in r["summary"]["by_type"].items()},
         mass=mass, format_invalid=bool(mass < MASS_FLOOR), planted=f"{r['planted']['n_ok']}/{r['planted']['n']}", gpu_s=gpu, total_gpu_s=total_s,
         diagnostics=diagnostics(r, info["cells"][-1]["label"]), path=r["_written_to"])
    if gpu > ARM_STOP_S or total_s > TOTAL_STOP_S:
      note(event="STOP: GPU budget (1 h per arm, 3 h total)", solver=name); return 3
  note(event="done", seconds=time.time() - t0, total_gpu_s=total_s)
  return 0


if __name__ == "__main__":
  sys.exit(main())
