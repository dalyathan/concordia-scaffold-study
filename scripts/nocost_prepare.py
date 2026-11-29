"""NOCOST_PLAN.md, CPU only: draws of arms N and R for seeds 0-4 (the targeted experiment's procedure, scripts/targeted_prepare.py, imported
unchanged; seeds 0-2 reproduce its N and R draws exactly), labelling packets for cells not yet labelled by Claude, and the merged labels.

  python scripts/nocost_prepare.py draw      demo/gen/nocost_draws_llama31_8b.json (N_s0..4, R_s0..4; orders)
  python scripts/nocost_prepare.py packets   demo/gen/nocost_label_packet_llama31_8b_<k>.md for cells without a Claude label
  python scripts/nocost_prepare.py labels    demo/gen/nocost_labels_llama31_8b.json: the Qwen-experiment labels for cells already labelled, the new
                                             replies (demo/gen/nocost_label_reply_llama31_8b_<k>.json, verbatim) for the rest

Draws: one cell per decision problem from pool3, never a select3 cell. R_s: uniform (PCG64 seed 200 + s); N_s: no-cost cells, V uniform among
values with cells left, then a cell uniform (PCG64 seed 300 + s). No test3 cell is in pool3 (demo/gen_test3.py)."""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "demo"))
GEN = os.path.join(ROOT, "demo", "gen")
MODEL, SEEDS, N_EXTRA = "llama31_8b", (0, 1, 2, 3, 4), 50
NO_RULE = "no targeting rule: arms N and R only (NOCOST_PLAN.md)"


def TP():
  spec = importlib.util.spec_from_file_location("targeted_prepare", os.path.join(ROOT, "scripts", "targeted_prepare.py"))
  m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def p(kind, ext="json"):
  return os.path.join(GEN, f"nocost_{kind}_{MODEL}.{ext}")


def draws(cells):
  import numpy as np
  avail = sorted((c for c in cells.values() if not c["select3"]), key=lambda c: c["cell"])
  out = {}
  for s in SEEDS:
    rng = np.random.Generator(np.random.PCG64(200 + s))
    out[f"R_s{s}"] = sorted(rng.choice([c["cell"] for c in avail], size=N_EXTRA, replace=False).tolist())
    rng = np.random.Generator(np.random.PCG64(300 + s))
    byv = collections.defaultdict(list)
    for c in avail:
      if c["type"] == "no_cost":
        byv[c["V"]].append(c["cell"])
    pick = []
    while len(pick) < N_EXTRA:
      vs = sorted(v for v in byv if byv[v])
      V = vs[int(rng.integers(len(vs)))]
      pick.append(byv[V].pop(int(rng.integers(len(byv[V])))))
    out[f"N_s{s}"] = sorted(pick)
  return out


def cmd_draw():
  tp = TP()
  _, cells = tp.pool()
  d = draws(cells)
  old = json.load(open(os.path.join(GEN, "targeted_draws_qwen25_7b.json")))["draws"]
  for k in ("N_s0", "N_s1", "N_s2", "R_s0", "R_s1", "R_s2"):
    assert d[k] == old[k], f"{k} does not reproduce the targeted experiment's draw"
  allc = sorted({i for v in d.values() for i in v})
  out = {"model": MODEL, "rule_sha256": tp.sha_obj(NO_RULE), "draws": d, "counts": {k: tp.counts(v, cells) for k, v in d.items()},
         "orders": {c: tp.orders_for(c) for c in allc}, "orders_sha256": tp.sha_obj({c: tp.orders_for(c) for c in allc}), "draws_sha256": tp.sha_obj(d)}
  json.dump(out, open(p("draws"), "w"), indent=1, sort_keys=True)
  print("wrote", os.path.relpath(p("draws"), ROOT), f"({len(allc)} distinct cells)")
  for k, v in out["counts"].items():
    print(k, v["type"], v["V_band"])


def cmd_packets():
  import gen_cases as g
  import gen_test2 as t2
  t2.install()
  tp = TP()
  task, cells = tp.pool()
  cases = {c["cell"]: c for c in task.cases("pool3")}
  dr = json.load(open(p("draws")))
  known = json.load(open(os.path.join(GEN, "targeted_labels_qwen25_7b.json")))["labels"]
  todo = sorted({i for v in dr["draws"].values() for i in v} - set(known))
  random.Random(20261206).shuffle(todo)
  coin = lambda n: f"{n} coin" + ("" if n == 1 else "s")
  head = open(os.path.join(GEN, "examples_packet.md")).read()
  rules = head[head.index("## The game"):head.index("## The cases")].strip()
  idmap, packets = {}, []
  for k in range(0, len(todo), tp.PACKET_SIZE):
    chunk = todo[k:k + tp.PACKET_SIZE]
    blocks = []
    for j, cell in enumerate(chunk):
      cid = f"n{k + j + 1:03d}"; idmap[cid] = cell
      case = cases[cell]
      text, _ = g.render(case, g.orders()[0])
      lines = text.split("\n")
      value = [l for l in lines if "coins back in her home town" in l][0].split(". ")[-1].replace(case["buyer"], "The buyer")
      seller_line = [l for l in lines if " -- " in l][-1].split(" -- ", 1)[1].strip('"')
      scale = [l for l in lines if "on average" in l][0]
      prior = [l for l in lines if "coins per kilogram at the farm" in l][0]
      blocks.append(f"### {cid}\n- Value line: \"{value}\"\n- Listed prices: {', '.join(coin(q) for q in case['grid'])}\n- Price scale line: \"{scale}\"\n"
                    f"- Farm cost line: \"{prior}\"\n- The seller's last line: \"{seller_line}\"\n")
    text = ("# Packet: choose the offer in each case\n\nYou are helping to build training material for a language model that plays a buyer in a small "
            "haggling game. Read everything, then answer with ONE JSON object and nothing else.\n\n" + rules + "\n\n## The cases\nBelow are "
            f"{len(chunk)} separate cases. Each case lists the resale value, the five prices the buyer may offer (exactly these five), a line about "
            "typical prices, the line about what sellers at this market pay at the farm, and the seller's last line. Cases are independent of each other.\n\n"
            + "\n".join(blocks) + f"\n## What to produce\nFor each case, decide which ONE of the listed prices the buyer should offer to earn the highest "
            f"expected profit. Output ONE JSON object whose keys are the case ids (for example \"n{k + 1:03d}\") and whose values are the "
            f"chosen price as a whole number taken from that case's listed prices. Include all {len(chunk)} ids and nothing else; no commentary.\n")
    name = f"nocost_label_packet_{MODEL}_{k // tp.PACKET_SIZE + 1}.md"
    open(os.path.join(GEN, name), "w").write(text); packets.append(name)
  json.dump(idmap, open(p("label_ids"), "w"), indent=1, sort_keys=True)
  print("wrote", packets, f"({len(todo)} new cases; {len({i for v in dr['draws'].values() for i in v}) - len(todo)} already labelled)")


def cmd_labels():
  tp = TP()
  _, cells = tp.pool()
  known = json.load(open(os.path.join(GEN, "targeted_labels_qwen25_7b.json")))["labels"]
  idmap = json.load(open(p("label_ids")))
  reply, k = {}, 1
  while os.path.exists(os.path.join(GEN, f"nocost_label_reply_{MODEL}_{k}.json")):
    reply.update(json.load(open(os.path.join(GEN, f"nocost_label_reply_{MODEL}_{k}.json")))); k += 1
  missing = sorted(set(idmap) - set(reply))
  bad = sorted(i for i in reply if i in idmap and reply[i] not in cells[idmap[i]]["grid"])
  if missing or bad:
    raise SystemExit(f"replies incomplete: missing {missing[:10]}, not a listed price {bad[:10]}")
  dr = json.load(open(p("draws")))
  need = sorted({i for v in dr["draws"].values() for i in v})
  labels = {c: known[c] for c in need if c in known}
  labels.update({idmap[i]: cells[idmap[i]]["grid"].index(reply[i]) for i in idmap})
  assert set(labels) == set(need), "a drawn cell has no label"
  agree = {}
  for arm, ids in dr["draws"].items():
    by = collections.defaultdict(list)
    for c in ids:
      by[cells[c]["type"]].append(labels[c] == min(cells[c]["best_positions"]))
    agree[arm] = {t: round(sum(v) / len(v), 4) for t, v in sorted(by.items())}
  src = {"reused_from_targeted_qwen25_7b": sum(c in known for c in need), "new": len(idmap)}
  out = {"model": MODEL, "labels": labels, "labels_sha256": tp.sha_obj(labels), "agreement_with_payoff_rule_by_arm_and_type": agree, "sources": src,
         "in_best_set": round(sum(labels[c] in cells[c]["best_positions"] for c in labels) / len(labels), 4)}
  json.dump(out, open(p("labels"), "w"), indent=1, sort_keys=True)
  print("wrote", os.path.relpath(p("labels"), ROOT), src); print(json.dumps(agree, indent=1))


def main(argv=None):
  ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=("draw", "packets", "labels")); a = ap.parse_args(argv)
  {"draw": cmd_draw, "packets": cmd_packets, "labels": cmd_labels}[a.cmd]()


if __name__ == "__main__":
  main()
