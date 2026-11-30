#!/usr/bin/env python3
"""Report wrapper for models after Qwen (MISTRAL_PLAN.md). tools/llama_report.py is frozen by hash (test2 look), so it is imported, not edited.

  python tools/model_report.py --model mistral7b_v03 [--check]   MISTRAL_RESULTS.md, demo_out/mistral_report.json (readout files in demo_out/mist/)
  python tools/model_report.py [--model qwen25_7b] [--check]     passes straight through to tools/llama_report.py (byte-identical output)

For Mistral it reuses llama_report.build() unchanged and replaces two pieces only:
  - the prediction scoring (MISTRAL_PREDICTIONS.md, each item by its own definition, with the Qwen precedence: UNCLEAR whenever the 95%
    interval contains a range edge, else HELD inside, else FAILED; a probability gets a Brier term on its own stated event);
  - the cross-model table, which gets a Qwen column (four models)."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import tools.llama_report as R  # noqa: E402

NEW = {"mistral7b_v03": ("Mistral", "mist"), "gemma2_2b": ("Gemma2B", "gemm"), "gemma2_27b": ("Gemma27B", "gemm27"), "qwen25_32b": ("Qwen32B", "qwen32")}   # 27B readout: demo_out/gemm27 (GEMMA27B_PLAN.md G1 change 7)   # model -> (name, readout dir under demo_out/, as the probe scripts write it)


def configure(model):
  name, rdir = NEW[model]
  R.MODEL, R.NAME = model, name
  R.RESULTS = os.path.join(ROOT, f"{name.upper()}_RESULTS.md")
  R.JSON_OUT = os.path.join(ROOT, "demo_out", f"{name.lower()}_report.json")
  R.READOUT_DIR = os.path.join(ROOT, "demo_out", rdir)
  R.qwen_predictions = {"mistral7b_v03": mistral_predictions, "gemma2_2b": gemma2b_predictions, "gemma2_27b": gemma27b_predictions, "qwen25_32b": qwen32b_predictions}[model]
  R.three_model_table = {"mistral7b_v03": four_model_table, "gemma2_2b": five_model_table, "gemma2_27b": six_model_table, "qwen25_32b": seven_model_table}[model]
  build = R.build
  def relabelled():   # labels the frozen tool hard-codes for Qwen (G2 Mistral, DECISIONS.md M6); numbers untouched
    body, J = build()
    body = body.replace("**Regret of Qwen's own free answers**", f"**Regret of {name}'s own free answers**")
    body = body.replace("## Checks added after the Qwen G2 review (descriptive; CPU, existing records)",
                        "## Checks carried over from the Qwen G2 review (descriptive; CPU, existing records)")
    return body, J
  R.build = relabelled


def four_model_table(arms, L, gem, J):
  """Gemma (stored records), Llama, Qwen and this model on the same tune cells, each LoRA arm at that model's chosen lr."""
  lr = lambda m: json.load(open(os.path.join(ROOT, "demo_out", f"{m}_report.json")))["lr_choice"]["chosen"]
  lr_l, lr_q = lr("llama"), lr("qwen")
  gm = lambda *names: (float(R.np.mean([R.Arm([gem[n]], n).mean() for n in names])) if all(n in gem for n in names) else None)
  gs = lambda arm, seeds, gpu_: [f"legacy-gemma-{arm}-tune-s{s_}-{gpu_}" for s_ in seeds]
  om = lambda model, solver, seed=None: (lambda a: a.mean() if a else None)(R.other_model_arm(model, solver, seed))
  me = lambda key: L[key].mean() if key in L else None
  P, S, C = arms.get(("plain", "tune")), arms.get(("baseline:stated_cost_rule", "tune")), arms.get(("baseline:cheapest", "tune"))
  lo = lambda arm, n, lr_: f"lora:{arm}_n{n}_lr{lr_:.0e}"
  rows = [("plain", gm("legacy-plain-tune-s0"), om("llama31_8b", "plain"), om("qwen25_7b", "plain"), P and P.mean()),
          ("always-cheapest (no model)", C and C.mean(), C and C.mean(), C and C.mean(), C and C.mean()),
          ("stated-cost rule (no model)", S and S.mean(), S and S.mean(), S and S.mean(), S and S.mean())]
  for n in R.NOTES:
    a = arms.get((f"notes:{n}", "tune"))
    rows.append((R.NOTE_LABEL[n], gm(f"legacy-gemma-notes_{n}-tune-s0-a10g"), om("llama31_8b", f"notes:{n}"), om("qwen25_7b", f"notes:{n}"), a and a.mean()))
  for lab, arm, n, seeds, key in (("examples-100, 3-seed mean", "claude_examples", 100, None, "ex100"), ("examples-25, seed 0", "claude_examples", 25, 0, "examples-25"),
                                  ("cheapest-label N=25", "cheapest_label", 25, None, "cheapest-label N=25"),
                                  ("cheapest-label N=100", "cheapest_label", 100, None, "cheapest-label N=100"),
                                  ("scrambled N=100", "shuffled_claude", 100, None, "scrambled N=100")):
    gseeds = (0, 1, 2) if n == 100 and arm == "claude_examples" else (0,)
    rows.append((lab, gm(*gs(f"{arm}_n{n}", gseeds, "a10g")), om("llama31_8b", lo(arm, n, lr_l), seeds), om("qwen25_7b", lo(arm, n, lr_q), seeds), me(key)))
  U = arms.get(("uniform", "tune"))
  out = [f"## Four models on the same 42 tune cells: Gemma 2 9B, Llama 3.1 8B, Qwen 2.5 7B, {R.NAME}", "",
         f"Gemma: imported records of the pre-refactor code (A10G). Llama, Qwen and {R.NAME}: harness, A40, at each model's chosen lr (Llama {lr_l:.0e}, Qwen {lr_q:.0e}, "
         f"{R.NAME} {J.get('lr_choice', {}).get('chosen', float('nan')):.0e}). Uniform guessing: {R.f3(U and U.mean())}. Code check: {R.LIMITATION}. "
         f"Framing differs by model: Gemma and {R.NAME} have no system role (the system sentence is folded into the first user turn); Llama and Qwen get a real system message. "
         f"The assistant prefix used for each model is in its readout table. All values are forced-choice letters.", "",
         f"| arm | Gemma A10G | Llama A40 | Qwen A40 | {R.NAME} A40 |", "| --- | --- | --- | --- | --- |"]
  for nm, g, l_, q, m in rows:
    out.append(f"| {nm} | {R.f3(g)} | {R.f3(l_)} | {R.f3(q)} | {R.f3(m)} |")
    J[f"four_models/{nm}"] = {"gemma_a10g": g, "llama": l_, "qwen": q, R.NAME.lower(): m}
  return out + [""]


def five_model_table(arms, L, gem, J):
  """Gemma 2 9B (stored records), Llama, Qwen, Mistral and this model on the same tune cells (GEMMA2B_PLAN.md); each LoRA arm at that model's lr."""
  lr = lambda m: json.load(open(os.path.join(ROOT, "demo_out", f"{m}_report.json")))["lr_choice"]["chosen"]
  others = [("Llama", "llama31_8b", lr("llama")), ("Qwen", "qwen25_7b", lr("qwen")), ("Mistral", "mistral7b_v03", lr("mistral"))]
  gm = lambda *names: (float(R.np.mean([R.Arm([gem[n]], n).mean() for n in names])) if all(n in gem for n in names) else None)
  gs = lambda arm, seeds, gpu_: [f"legacy-gemma-{arm}-tune-s{s_}-{gpu_}" for s_ in seeds]
  om = lambda model, solver, seed=None: (lambda a: a.mean() if a else None)(R.other_model_arm(model, solver, seed))
  me = lambda key: L[key].mean() if key in L else None
  P, S, C = arms.get(("plain", "tune")), arms.get(("baseline:stated_cost_rule", "tune")), arms.get(("baseline:cheapest", "tune"))
  lo = lambda arm, n, lr_: f"lora:{arm}_n{n}_lr{lr_:.0e}"
  rows = [("plain", gm("legacy-plain-tune-s0"), *[om(m, "plain") for _, m, _ in others], P and P.mean()),
          ("always-cheapest (no model)", *[C and C.mean()] * (len(others) + 2)),
          ("stated-cost rule (no model)", *[S and S.mean()] * (len(others) + 2))]
  for n in R.NOTES:
    a = arms.get((f"notes:{n}", "tune"))
    rows.append((R.NOTE_LABEL[n], gm(f"legacy-gemma-notes_{n}-tune-s0-a10g"), *[om(m, f"notes:{n}") for _, m, _ in others], a and a.mean()))
  for lab, arm, n, seeds, key in (("examples-100, 3-seed mean", "claude_examples", 100, None, "ex100"), ("examples-25, seed 0", "claude_examples", 25, 0, "examples-25"),
                                  ("cheapest-label N=25", "cheapest_label", 25, None, "cheapest-label N=25"),
                                  ("cheapest-label N=100", "cheapest_label", 100, None, "cheapest-label N=100"),
                                  ("scrambled N=100", "shuffled_claude", 100, None, "scrambled N=100")):
    gseeds = (0, 1, 2) if n == 100 and arm == "claude_examples" else (0,)
    if arm == "shuffled_claude":   # G2 (Qwen32B): print the selected-epoch and last-epoch versions in separate rows for every model, never a mix
      own_lr = J.get("lr_choice", {}).get("chosen")
      own = lambda suffix: (lambda a: a.mean() if a else None)(R.other_model_arm(R.MODEL, lo(arm, n, own_lr) + suffix)) if own_lr is not None else None
      rows.append((lab + ", selected epoch", gm(*gs(f"{arm}_n{n}", gseeds, "a10g")), *[om(m, lo(arm, n, l_), seeds) for _, m, l_ in others], own("")))
      rows.append((lab + ", last epoch", None, *[om(m, lo(arm, n, l_) + "_last", seeds) for _, m, l_ in others], own("_last")))
      continue
    rows.append((lab, gm(*gs(f"{arm}_n{n}", gseeds, "a10g")), *[om(m, lo(arm, n, l_), seeds) for _, m, l_ in others], me(key)))
  U = arms.get(("uniform", "tune"))
  out = [f"## Five models on the same 42 tune cells: Gemma 2 9B, Llama 3.1 8B, Qwen 2.5 7B, Mistral 7B, {R.NAME}", "",
         f"Gemma 2 9B: imported records of the pre-refactor code (A10G). The others: harness, A40, at each model's chosen lr ("
         + ", ".join(f"{nm} {l_:.0e}" for nm, _, l_ in others) + f", {R.NAME} {J.get('lr_choice', {}).get('chosen', float('nan')):.0e}). "
         f"Uniform guessing: {R.f3(U and U.mean())}. Code check: {R.LIMITATION}. Framing differs by model: Gemma 2 9B, Mistral and {R.NAME} have no system role; "
         f"Llama and Qwen get a real system message. Mistral was trained with harness/train_lora_v2.py (DECISIONS.md M4), the others with harness/train_lora.py. "
         f"The assistant prefix used for each model is in its readout table. All values are forced-choice letters.", "",
         f"| arm | Gemma 2 9B A10G | " + " | ".join(f"{nm} A40" for nm, _, _ in others) + f" | {R.NAME} A40 |", "| --- |" + " --- |" * (len(others) + 2)]
  for row in rows:
    out.append(f"| {row[0]} | " + " | ".join(R.f3(v) for v in row[1:]) + " |")
    J[f"five_models/{row[0]}"] = dict(zip(["gemma2_9b_a10g"] + [m for _, m, _ in others] + [R.MODEL], row[1:]))
  return out + [""]


def gemma2b_predictions(arms, L, gem, J):
  """GEMMA2B_PREDICTIONS.md S1-S14, each by its own definition (Qwen precedence for ranges; a Brier term on every stated event)."""
  P, U, CH = arms.get(("plain", "tune")), arms.get(("uniform", "tune")), arms.get(("baseline:cheapest", "tune"))
  e, S, C100, e25 = L.get("ex100"), L.get("scrambled N=100"), L.get("cheapest-label N=100"), L.get("examples-25")
  res = []

  def rng(lo, hi, t):
    if t is None:
      return "not testable"
    if any(t[1] <= x <= t[2] for x in (lo, hi) if x is not None):
      return "UNCLEAR"
    return "HELD" if (lo is None or t[0] >= lo) and (hi is None or t[0] <= hi) else "FAILED"
  br = lambda p, o: f"{(p - (1.0 if o else 0.0)) ** 2:.3f} (p {p}, outcome {'yes' if o else 'no'})"
  nt = "not testable (not run)"
  m0 = J.get("readout/probe_train_noprefix.json")
  res.append(("S1", "needs a prefix: unprefixed train-probe mass < 0.95 (p 0.25)", f"{m0:.4f}" if m0 is not None else "-", "probability only" if m0 is not None else nt,
              br(0.25, m0 < 0.95) if m0 is not None else "-"))
  if P:
    t = R.ci_mean(P.soft, P.case)
    res.append(("S2", "plain 0.8-1.6 (p 0.7)", R.fci(t), rng(0.8, 1.6, t), br(0.7, 0.8 <= t[0] <= 1.6)))
    res.append(("S3", "plain worse than Gemma 2 9B plain (0.657) by >= 0.15 (p 0.75)", f"{P.mean():.3f}", "probability only", br(0.75, P.mean() - 0.657 >= 0.15)))
    res.append(("S4", "plain worse than uniform (p 0.35)", f"plain {P.mean():.3f}; uniform {R.f3(U and U.mean())}", "probability only", br(0.35, bool(U) and P.mean() > U.mean())))
  dm = J.get("diff/tune/notes:method_original", {}).get("minus_plain")
  if dm:
    res.append(("S5", "written rule lowers regret: written minus plain interval below 0 (p 0.6)", R.fci(dm), "probability only", br(0.6, dm[2] < 0)))
  W, M = arms.get(("notes:wrong_rule", "tune")), arms.get(("notes:method_original", "tune"))
  if W and M:
    res.append(("S6", "wrong rule <= written rule, point estimates (p 0.5)", f"wrong {W.mean():.3f}; written {M.mean():.3f}", "probability only", br(0.5, W.mean() <= M.mean())))
  if e:
    t = R.ci_mean(e.soft, e.case)
    res.append(("S7", "examples-100 0.03-0.20 (p 0.75)", R.fci(t), rng(0.03, 0.20, t), br(0.75, 0.03 <= t[0] <= 0.20)))
    if P:
      res.append(("S8", "every examples-100 seed below plain (p 0.95)", ", ".join(f"{v:.3f}" for v in e.seed_soft), "probability only", br(0.95, all(v < P.mean() for v in e.seed_soft))))
    res.append(("S9", "examples-100 mean above Gemma 2 9B's 0.032 (p 0.75)", f"{e.mean():.3f}", "probability only", br(0.75, e.mean() > 0.032)))
    if S:
      res.append(("S10", "scrambled at least 0.15 worse than examples-100 (p 0.9)", f"{S.mean() - e.mean():+.3f}", "probability only", br(0.9, S.mean() - e.mean() >= 0.15)))
  if C100 and CH:
    res.append(("S11", "cheapest-label N=100 within 0.01 of always-cheapest (p 0.85)", f"{C100.mean():.3f} vs {CH.mean():.3f}", "probability only",
                br(0.85, abs(C100.mean() - CH.mean()) <= 0.01)))
  if e:
    fails = len({r["seed"] for r in e.recs for x in r["cases"] if x["cid"] == "planted-nocost" and not x["planted_ok"]})
    res.append(("S12", "examples-100 fail planted no-cost in >= 2 of 3 seeds (p 0.75)", f"{fails} of {len(e.recs)} fail", "probability only", br(0.75, fails >= 2)))
    if e25:
      res.append(("S13", "examples-25 within 0.05 of the examples-100 mean (p 0.5)", f"{e25.mean():.3f} vs {e.mean():.3f}", "probability only",
                  br(0.5, abs(e25.mean() - e.mean()) <= 0.05)))
  fg = J.get("freegen")
  res.append(("S14", "plain free-answer agreement < 0.70 (p 0.65); agreement on parsed answers (letter-parsed and parse rate alongside)",
              f"{fg['agreement_on_parsed']:.2f} (letter-parsed {R.f3(fg.get('agreement_on_letter_parsed'))}, parse rate {R.f3(fg.get('parse_rate'))})" if fg else "-",
              "probability only" if fg else nt, br(0.65, fg["agreement_on_parsed"] < 0.70) if fg else "-"))
  briers = [float(r[4].split()[0]) for r in res if r[4] != "-"]
  J["predictions"] = [dict(zip(("id", "statement", "observed", "verdict", "brier"), r)) for r in res]
  J["predictions_brier_mean"] = sum(briers) / len(briers) if briers else None
  out = [f"## Predictions ({R.NAME.upper()}_PREDICTIONS.md), scored mechanically", "",
         "Each item by its own definition. Ranges use the Qwen precedence (UNCLEAR whenever the 95% interval contains a range edge, else HELD if the point is inside, "
         "else FAILED); every item also gets a Brier term on its stated event (lower is better; 0.25 = a coin flip at p 0.5). S1 is scored on the unprefixed train probe.", "",
         "| id | statement | observed | range verdict | Brier |", "| --- | --- | --- | --- | --- |"]
  out += [f"| {a} | {b} | {c} | {d} | {e_} |" for a, b, c, d, e_ in res]
  out += ["", f"Mean Brier over scored items: {R.f3(J['predictions_brier_mean'])} (descriptive: several items move together, so this is not a calibration claim).", ""]
  return out


def mistral_predictions(arms, L, gem, J):
  """MISTRAL_PREDICTIONS.md M1-M13, each by its own definition."""
  P, U, ST = arms.get(("plain", "tune")), arms.get(("uniform", "tune")), arms.get(("baseline:stated_cost_rule", "tune"))
  CH = arms.get(("baseline:cheapest", "tune"))
  e, S, C100 = L.get("ex100"), L.get("scrambled N=100"), L.get("cheapest-label N=100")
  res = []

  def rng(lo, hi, t):
    if t is None:
      return "not testable"
    if any(t[1] <= x <= t[2] for x in (lo, hi) if x is not None):
      return "UNCLEAR"
    return "HELD" if (lo is None or t[0] >= lo) and (hi is None or t[0] <= hi) else "FAILED"
  br = lambda p, o: f"{(p - (1.0 if o else 0.0)) ** 2:.3f} (p {p}, outcome {'yes' if o else 'no'})"
  nt = "not testable (not run)"

  m0 = J.get("readout/probe_train_noprefix.json")
  res.append(("M1", "needs a prefix: unprefixed train-probe mass < 0.95 (p 0.6)", f"{m0:.4f}" if m0 is not None else "-", "probability only" if m0 is not None else nt,
              br(0.6, m0 < 0.95) if m0 is not None else "-"))
  if P:
    t = R.ci_mean(P.soft, P.case)
    res.append(("M2", "plain 0.9-1.8 (p 0.7)", R.fci(t), rng(0.9, 1.8, t), br(0.7, 0.9 <= t[0] <= 1.8)))
    res.append(("M3", "plain worse than uniform (p 0.4)", f"plain {P.mean():.3f}; uniform {R.f3(U and U.mean())}", "probability only", br(0.4, bool(U) and P.mean() > U.mean())))
  W, M = arms.get(("notes:wrong_rule", "tune")), arms.get(("notes:method_original", "tune"))
  if W and M:
    res.append(("M4", "wrong rule <= our method paragraph (p 0.55)", f"wrong {W.mean():.3f}; method {M.mean():.3f}", "probability only", br(0.55, W.mean() <= M.mean())))
  na = [arms.get((f"notes:{n}", "tune")) for n in R.NOTES]
  if all(na) and ST:
    res.append(("M5", "every prompt arm above the stated-cost rule (p 0.9)", ", ".join(f"{a.mean():.3f}" for a in na) + f" vs {ST.mean():.3f}", "probability only",
                br(0.9, all(a.mean() > ST.mean() for a in na))))
  if e:
    t = R.ci_mean(e.soft, e.case)
    res.append(("M6", "examples-100 0.02-0.12 (p 0.75)", R.fci(t), rng(0.02, 0.12, t), br(0.75, 0.02 <= t[0] <= 0.12)))
    if P:
      res.append(("M7", "every examples-100 seed below plain (p 0.95)", ", ".join(f"{v:.3f}" for v in e.seed_soft), "probability only", br(0.95, all(v < P.mean() for v in e.seed_soft))))
  if S:
    t = R.ci_mean(S.soft, S.case)
    res.append(("M8", "scrambled N=100 0.40-1.00 (p 0.75)", R.fci(t), rng(0.40, 1.00, t), br(0.75, 0.40 <= t[0] <= 1.00)))
    if e:
      res.append(("M9", "scrambled at least 0.15 worse than examples-100 (p 0.9)", f"{S.mean() - e.mean():+.3f}", "probability only", br(0.9, S.mean() - e.mean() >= 0.15)))
  if C100 and CH:
    res.append(("M10", "cheapest-label N=100 within 0.01 of always-cheapest (p 0.9)", f"{C100.mean():.3f} vs {CH.mean():.3f}", "probability only",
                br(0.9, abs(C100.mean() - CH.mean()) <= 0.01)))
  if e:
    fails = len({r["seed"] for r in e.recs for x in r["cases"] if x["cid"] == "planted-nocost" and not x["planted_ok"]})   # seeds with a failure (G1)
    res.append(("M11", "examples-100 fail planted no-cost in >= 2 of 3 seeds (p 0.7)", f"{fails} of {len(e.recs)} fail", "probability only", br(0.7, fails >= 2)))
  fg = J.get("freegen")
  res.append(("M12", "plain free-answer agreement < 0.70 (p 0.6); agreement on parsed answers (letter-parsed and parse rate alongside)",
              f"{fg['agreement_on_parsed']:.2f} (letter-parsed {R.f3(fg.get('agreement_on_letter_parsed'))}, parse rate {R.f3(fg.get('parse_rate'))})" if fg else "-", "probability only" if fg else nt,
              br(0.6, fg["agreement_on_parsed"] < 0.70) if fg else "-"))
  lr_c = J.get("lr_choice", {}).get("chosen")     # only the chosen lr's three main adapters (G1); exactly 3 values or not testable
  tag = f"claude_examples_n100_lr{lr_c:.0e}_s" if lr_c is not None else None
  ag = sorted((k, v["agreement_on_parsed"], v.get("agreement_on_letter_parsed")) for k, v in J.items()
              if tag and k.startswith("freegen_adapter/") and tag in k and "_last" not in k)
  ok13 = len(ag) == 3
  res.append(("M13", "examples-100 free-answer agreement >= 0.85 every seed (p 0.7); agreement on parsed answers, letter-parsed in brackets",
              ", ".join(f"{a:.2f} ({R.f3(b)})" for _, a, b in ag) if ag else "-", "probability only" if ok13 else f"not testable ({len(ag)} of 3 seeds)",
              br(0.7, all(a >= 0.85 for _, a, _b in ag)) if ok13 else "-"))
  briers = [float(r[4].split()[0]) for r in res if r[4] != "-"]
  J["predictions"] = [dict(zip(("id", "statement", "observed", "verdict", "brier"), r)) for r in res]
  J["predictions_brier_mean"] = sum(briers) / len(briers) if briers else None   # descriptive; the items are correlated, no calibration claim
  out = [f"## Predictions ({R.NAME.upper()}_PREDICTIONS.md), scored mechanically", "",
         "Each item by its own definition. Ranges use the Qwen precedence (UNCLEAR whenever the 95% interval contains a range edge, else HELD if the point is inside, "
         "else FAILED); every item also gets a Brier term on its stated event (lower is better; 0.25 = a coin flip at p 0.5). M1 is scored on the unprefixed train probe.", "",
         "| id | statement | observed | range verdict | Brier |", "| --- | --- | --- | --- | --- |"]
  out += [f"| {a} | {b} | {c} | {d} | {e_} |" for a, b, c, d, e_ in res]
  out += ["", f"Mean Brier over scored items: {R.f3(J['predictions_brier_mean'])} (descriptive: several items move together, so this is not a calibration claim).", ""]
  return out


def six_model_table(arms, L, gem, J):
  """Gemma 2 9B (stored records), Llama, Qwen, Mistral, Gemma 2B and Gemma 27B on the same tune cells (GEMMA27B_PLAN.md), with the GPU per column.
  The 27B ran on an A100 80GB, the others on the A40 (9B: A10G): cross-model comparisons are on means only, labelled "A100 vs A40" (rule 4)."""
  lr = lambda m: json.load(open(os.path.join(ROOT, "demo_out", f"{m}_report.json")))["lr_choice"]["chosen"]
  others = [("Llama", "llama31_8b", lr("llama")), ("Qwen", "qwen25_7b", lr("qwen")), ("Mistral", "mistral7b_v03", lr("mistral")), ("Gemma 2B", "gemma2_2b", lr("gemma2b"))]
  gm = lambda *names: (float(R.np.mean([R.Arm([gem[n]], n).mean() for n in names])) if all(n in gem for n in names) else None)
  gs = lambda arm, seeds, gpu_: [f"legacy-gemma-{arm}-tune-s{s_}-{gpu_}" for s_ in seeds]
  om = lambda model, solver, seed=None: (lambda a: a.mean() if a else None)(R.other_model_arm(model, solver, seed))
  me = lambda key: L[key].mean() if key in L else None
  P, S, C = arms.get(("plain", "tune")), arms.get(("baseline:stated_cost_rule", "tune")), arms.get(("baseline:cheapest", "tune"))
  lo = lambda arm, n, lr_: f"lora:{arm}_n{n}_lr{lr_:.0e}"
  rows = [("plain", gm("legacy-plain-tune-s0"), *[om(m, "plain") for _, m, _ in others], P and P.mean()),
          ("always-cheapest (no model)", *[C and C.mean()] * (len(others) + 2)),
          ("stated-cost rule (no model)", *[S and S.mean()] * (len(others) + 2))]
  for n in R.NOTES:
    a = arms.get((f"notes:{n}", "tune"))
    rows.append((R.NOTE_LABEL[n], gm(f"legacy-gemma-notes_{n}-tune-s0-a10g"), *[om(m, f"notes:{n}") for _, m, _ in others], a and a.mean()))
  for lab, arm, n, seeds, key in (("examples-100, 3-seed mean", "claude_examples", 100, None, "ex100"), ("examples-25, seed 0", "claude_examples", 25, 0, "examples-25"),
                                  ("cheapest-label N=25", "cheapest_label", 25, None, "cheapest-label N=25"),
                                  ("cheapest-label N=100", "cheapest_label", 100, None, "cheapest-label N=100"),
                                  ("scrambled N=100", "shuffled_claude", 100, None, "scrambled N=100")):
    gseeds = (0, 1, 2) if n == 100 and arm == "claude_examples" else (0,)
    if arm == "shuffled_claude":   # G2 (Qwen32B): print the selected-epoch and last-epoch versions in separate rows for every model, never a mix
      own_lr = J.get("lr_choice", {}).get("chosen")
      own = lambda suffix: (lambda a: a.mean() if a else None)(R.other_model_arm(R.MODEL, lo(arm, n, own_lr) + suffix)) if own_lr is not None else None
      rows.append((lab + ", selected epoch", gm(*gs(f"{arm}_n{n}", gseeds, "a10g")), *[om(m, lo(arm, n, l_), seeds) for _, m, l_ in others], own("")))
      rows.append((lab + ", last epoch", None, *[om(m, lo(arm, n, l_) + "_last", seeds) for _, m, l_ in others], own("_last")))
      continue
    rows.append((lab, gm(*gs(f"{arm}_n{n}", gseeds, "a10g")), *[om(m, lo(arm, n, l_), seeds) for _, m, l_ in others], me(key)))
  U = arms.get(("uniform", "tune"))
  out = [f"## Six models on the same 42 tune cells: Gemma 2 9B, Llama 3.1 8B, Qwen 2.5 7B, Mistral 7B, Gemma 2 2B, {R.NAME}", "",
         f"GPU per column: Gemma 2 9B imported records of the pre-refactor code (A10G); Llama, Qwen, Mistral and Gemma 2B harness on the A40; {R.NAME} harness on an "
         f"A100 80GB (NEW_MODEL_RULES rule 4: compare with the others on means only, \"A100 vs A40\"; the A100 anchor rescoring of Gemma 2B is reported above). "
         f"Each model at its chosen lr (" + ", ".join(f"{nm} {l_:.0e}" for nm, _, l_ in others) + f", {R.NAME} {J.get('lr_choice', {}).get('chosen', float('nan')):.0e}). "
         f"Uniform guessing: {R.f3(U and U.mean())}. Code check: {R.LIMITATION}. Framing differs by model: the Gemma models and Mistral have no system role; "
         f"Llama and Qwen get a real system message. Mistral was trained with harness/train_lora_v2.py (DECISIONS.md M4), the others with harness/train_lora.py. "
         f"The assistant prefix used for each model is in its readout table. All values are forced-choice letters.", "",
         f"| arm | Gemma 2 9B A10G | " + " | ".join(f"{nm} A40" for nm, _, _ in others) + f" | {R.NAME} A100 |", "| --- |" + " --- |" * (len(others) + 2)]
  for row in rows:
    out.append(f"| {row[0]} | " + " | ".join(R.f3(v) for v in row[1:]) + " |")
    J[f"six_models/{row[0]}"] = dict(zip(["gemma2_9b_a10g"] + [m for _, m, _ in others] + [R.MODEL], row[1:]))
  an = os.path.join(ROOT, "demo_out", "gemm27", "gpu_anchor.json")
  if os.path.exists(an):
    A = json.load(open(an))
    out += [f"A100 anchor (rule-4 deviation, DECISIONS.md P27): Gemma 2B rescored on the A100 against its A40 tune records: " +
            "; ".join(f"{x['label']} max |dp| {x['max_abs_dp']:.2e}, mean {x['mean_abs_dp']:.2e}, soft {x['soft_a100']:.3f} vs {x['soft_a40']:.3f}" for x in A["arms"]) + ".", ""]
    J["gpu_anchor"] = A
  return out + [""]


def seven_model_table(arms, L, gem, J):
  """Gemma 2 9B (stored records), Llama, Qwen 7B, Mistral, Gemma 2B, Gemma 27B and this model on the same tune cells (QWEN32B_PLAN.md), with the GPU per column.
  The 27B and the 32B ran on an A100 80GB, the others on the A40 (9B: A10G): cross-model comparisons are on means only, labelled "A100 vs A40" (rule 4)."""
  lr = lambda m: json.load(open(os.path.join(ROOT, "demo_out", f"{m}_report.json")))["lr_choice"]["chosen"]
  others = [("Llama", "llama31_8b", lr("llama")), ("Qwen", "qwen25_7b", lr("qwen")), ("Mistral", "mistral7b_v03", lr("mistral")), ("Gemma 2B", "gemma2_2b", lr("gemma2b")), ("Gemma 27B", "gemma2_27b", lr("gemma27b"))]
  gm = lambda *names: (float(R.np.mean([R.Arm([gem[n]], n).mean() for n in names])) if all(n in gem for n in names) else None)
  gs = lambda arm, seeds, gpu_: [f"legacy-gemma-{arm}-tune-s{s_}-{gpu_}" for s_ in seeds]
  om = lambda model, solver, seed=None: (lambda a: a.mean() if a else None)(R.other_model_arm(model, solver, seed))
  me = lambda key: L[key].mean() if key in L else None
  P, S, C = arms.get(("plain", "tune")), arms.get(("baseline:stated_cost_rule", "tune")), arms.get(("baseline:cheapest", "tune"))
  lo = lambda arm, n, lr_: f"lora:{arm}_n{n}_lr{lr_:.0e}"
  rows = [("plain", gm("legacy-plain-tune-s0"), *[om(m, "plain") for _, m, _ in others], P and P.mean()),
          ("always-cheapest (no model)", *[C and C.mean()] * (len(others) + 2)),
          ("stated-cost rule (no model)", *[S and S.mean()] * (len(others) + 2))]
  for n in R.NOTES:
    a = arms.get((f"notes:{n}", "tune"))
    rows.append((R.NOTE_LABEL[n], gm(f"legacy-gemma-notes_{n}-tune-s0-a10g"), *[om(m, f"notes:{n}") for _, m, _ in others], a and a.mean()))
  for lab, arm, n, seeds, key in (("examples-100, 3-seed mean", "claude_examples", 100, None, "ex100"), ("examples-25, seed 0", "claude_examples", 25, 0, "examples-25"),
                                  ("cheapest-label N=25", "cheapest_label", 25, None, "cheapest-label N=25"),
                                  ("cheapest-label N=100", "cheapest_label", 100, None, "cheapest-label N=100"),
                                  ("scrambled N=100", "shuffled_claude", 100, None, "scrambled N=100")):
    gseeds = (0, 1, 2) if n == 100 and arm == "claude_examples" else (0,)
    if arm == "shuffled_claude":   # G2 (Qwen32B): print the selected-epoch and last-epoch versions in separate rows for every model, never a mix
      own_lr = J.get("lr_choice", {}).get("chosen")
      own = lambda suffix: (lambda a: a.mean() if a else None)(R.other_model_arm(R.MODEL, lo(arm, n, own_lr) + suffix)) if own_lr is not None else None
      rows.append((lab + ", selected epoch", gm(*gs(f"{arm}_n{n}", gseeds, "a10g")), *[om(m, lo(arm, n, l_), seeds) for _, m, l_ in others], own("")))
      rows.append((lab + ", last epoch", None, *[om(m, lo(arm, n, l_) + "_last", seeds) for _, m, l_ in others], own("_last")))
      continue
    rows.append((lab, gm(*gs(f"{arm}_n{n}", gseeds, "a10g")), *[om(m, lo(arm, n, l_), seeds) for _, m, l_ in others], me(key)))
  U = arms.get(("uniform", "tune"))
  out = [f"## Seven models on the same 42 tune cells: Gemma 2 9B, Llama 3.1 8B, Qwen 2.5 7B, Mistral 7B, Gemma 2 2B, Gemma 2 27B, {R.NAME}", "",
         f"GPU per column: Gemma 2 9B imported records of the pre-refactor code (A10G); Llama, Qwen 7B, Mistral and Gemma 2B harness on the A40; Gemma 27B and {R.NAME} harness on an "
         f"A100 80GB (NEW_MODEL_RULES rule 4: compare with the A40 models on means only, \"A100 vs A40\"; the A100 anchor rescoring of Gemma 2B is in GEMMA27B_RESULTS.md). "
         f"Each model at its chosen lr (" + ", ".join(f"{nm} {l_:.0e}" for nm, _, l_ in others) + f", {R.NAME} {J.get('lr_choice', {}).get('chosen', float('nan')):.0e}). "
         f"Uniform guessing: {R.f3(U and U.mean())}. Code check: {R.LIMITATION}. Framing differs by model: the Gemma models and Mistral have no system role; "
         f"Llama and Qwen get a real system message. Mistral was trained with harness/train_lora_v2.py (DECISIONS.md M4), the others with harness/train_lora.py. "
         f"The assistant prefix used for each model is in its readout table. All values are forced-choice letters.", "",
         f"| arm | Gemma 2 9B A10G | " + " | ".join(f"{nm} {'A100' if nm == 'Gemma 27B' else 'A40'}" for nm, _, _ in others) + f" | {R.NAME} A100 |", "| --- |" + " --- |" * (len(others) + 2)]
  for row in rows:
    out.append(f"| {row[0]} | " + " | ".join(R.f3(v) for v in row[1:]) + " |")
    J[f"seven_models/{row[0]}"] = dict(zip(["gemma2_9b_a10g"] + [m for _, m, _ in others] + [R.MODEL], row[1:]))
  return out + [""]


def gemma27b_predictions(arms, L, gem, J):
  """GEMMA27B_PREDICTIONS.md G1-G10 (ids prefixed P27- in the output, G1 change), each by its own definition; an arm cut by the budget stop is not testable."""
  P, ST = arms.get(("plain", "tune")), arms.get(("baseline:stated_cost_rule", "tune"))
  e, S = L.get("ex100"), L.get("scrambled N=100")
  res = []

  def rng(lo, hi, t):
    if t is None:
      return "not testable"
    if any(t[1] <= x <= t[2] for x in (lo, hi) if x is not None):
      return "UNCLEAR"
    return "HELD" if (lo is None or t[0] >= lo) and (hi is None or t[0] <= hi) else "FAILED"
  br = lambda p, o: f"{(p - (1.0 if o else 0.0)) ** 2:.3f} (p {p}, outcome {'yes' if o else 'no'})"
  nt = "not testable (not run)"
  m0 = J.get("readout/probe_train_noprefix.json")
  res.append(("P27-G1", "needs a prefix: unprefixed train-probe mass < 0.95 (p 0.2)", f"{m0:.4f}" if m0 is not None else "-", "probability only" if m0 is not None else nt,
              br(0.2, m0 < 0.95) if m0 is not None else "-"))
  if P:
    t = R.ci_mean(P.soft, P.case)
    res.append(("P27-G2", "plain 0.25-0.80 (p 0.65)", R.fci(t), rng(0.25, 0.80, t), br(0.65, 0.25 <= t[0] <= 0.80)))
    res.append(("P27-G3", "plain better than the Gemma 2 9B record 0.657 (p 0.6; A100 vs A10G, means only)", f"{P.mean():.3f}", "probability only", br(0.6, P.mean() < 0.657)))
  else:
    res += [("P27-G2", "plain 0.25-0.80 (p 0.65)", "-", nt, "-"), ("P27-G3", "plain better than the Gemma 2 9B record 0.657 (p 0.6)", "-", nt, "-")]
  dm = J.get("diff/tune/notes:method_original", {}).get("minus_plain")
  res.append(("P27-G4", "written rule lowers regret: written minus plain interval below 0 (p 0.6)", R.fci(dm) if dm else "-", "probability only" if dm else nt,
              br(0.6, dm[2] < 0) if dm else "-"))
  W, M = arms.get(("notes:wrong_rule", "tune")), arms.get(("notes:method_original", "tune"))
  res.append(("P27-G5", "wrong rule <= written rule, point estimates (p 0.35)", f"wrong {W.mean():.3f}; written {M.mean():.3f}" if W and M else "-",
              "probability only" if W and M else nt, br(0.35, W.mean() <= M.mean()) if W and M else "-"))
  ok3 = bool(e) and len(e.recs) == 3          # single-seed arms are point-only; a 3-seed item needs all three seeds (G1 change)
  if ok3:
    t = R.ci_mean(e.soft, e.case)
    res.append(("P27-G6", "examples-100, 3-seed mean 0.01-0.08 (p 0.7)", R.fci(t), rng(0.01, 0.08, t), br(0.7, 0.01 <= t[0] <= 0.08)))
    res.append(("P27-G7", "every examples-100 seed below plain (p 0.9)", ", ".join(f"{v:.3f}" for v in e.seed_soft), "probability only" if P else nt,
                br(0.9, all(v < P.mean() for v in e.seed_soft)) if P else "-"))
    fails = len({r["seed"] for r in e.recs for x in r["cases"] if x["cid"] == "planted-nocost" and not x["planted_ok"]})
    res.append(("P27-G8", "examples-100 fail planted no-cost in >= 2 of 3 seeds (p 0.7)", f"{fails} of 3 fail", "probability only", br(0.7, fails >= 2)))
  else:
    k = len(e.recs) if e else 0
    res += [(i, s_, "-", f"not testable ({k} of 3 seeds)", "-") for i, s_ in (("P27-G6", "examples-100, 3-seed mean 0.01-0.08 (p 0.7)"),
            ("P27-G7", "every examples-100 seed below plain (p 0.9)"), ("P27-G8", "examples-100 fail planted no-cost in >= 2 of 3 seeds (p 0.7)"))]
  res.append(("P27-G9", "scrambled N=100 at least 0.15 worse than examples-100 (p 0.8)", f"{S.mean() - e.mean():+.3f}" if S and ok3 else "-",
              "probability only" if S and ok3 else nt, br(0.8, S.mean() - e.mean() >= 0.15) if S and ok3 else "-"))
  res.append(("P27-G10", "plain below the stated-cost rule 0.214 (p 0.15)", f"plain {P.mean():.3f}; rule {R.f3(ST and ST.mean())}" if P else "-",
              "probability only" if P else nt, br(0.15, P.mean() < 0.214) if P else "-"))
  briers = [float(r[4].split()[0]) for r in res if r[4] != "-"]
  J["predictions"] = [dict(zip(("id", "statement", "observed", "verdict", "brier"), r)) for r in res]
  J["predictions_brier_mean"] = sum(briers) / len(briers) if briers else None
  out = [f"## Predictions (GEMMA27B_PREDICTIONS.md, ids prefixed P27-), scored mechanically", "",
         "Each item by its own definition. Ranges use the Qwen precedence (UNCLEAR whenever the 95% interval contains a range edge, else HELD if the point is inside, "
         "else FAILED); every item also gets a Brier term on its stated event. An item resting on an arm the budget stop cut is \"not testable\". "
         "P27-G1 is scored on the unprefixed train probe. P27-G3 compares an A100 mean with an A10G record (means only).", "",
         "| id | statement | observed | range verdict | Brier |", "| --- | --- | --- | --- | --- |"]
  out += [f"| {a} | {b} | {c} | {d} | {e_} |" for a, b, c, d, e_ in res]
  out += ["", f"Mean Brier over scored items: {R.f3(J['predictions_brier_mean'])} (descriptive: several items move together, so this is not a calibration claim).", ""]
  return out


def qwen32b_predictions(arms, L, gem, J):
  """QWEN32B_PREDICTIONS.md Q32-1..Q32-11, each by its own definition; an arm cut by the budget stop is not testable."""
  P, ST = arms.get(("plain", "tune")), arms.get(("baseline:stated_cost_rule", "tune"))
  e, S = L.get("ex100"), L.get("scrambled N=100")
  res = []

  def rng(lo, hi, t):
    if t is None:
      return "not testable"
    if any(t[1] <= x <= t[2] for x in (lo, hi) if x is not None):
      return "UNCLEAR"
    return "HELD" if (lo is None or t[0] >= lo) and (hi is None or t[0] <= hi) else "FAILED"
  br = lambda p, o: f"{(p - (1.0 if o else 0.0)) ** 2:.3f} (p {p}, outcome {'yes' if o else 'no'})"
  nt = "not testable (not run)"
  m0 = J.get("readout/probe_train_noprefix.json")
  res.append(("Q32-1", "needs a prefix: unprefixed train-probe mass < 0.95 (p 0.85)", f"{m0:.4f}" if m0 is not None else "-", "probability only" if m0 is not None else nt,
              br(0.85, m0 < 0.95) if m0 is not None else "-"))
  if P:
    t = R.ci_mean(P.soft, P.case)
    res.append(("Q32-2", "plain 0.40-1.30 (p 0.65)", R.fci(t), rng(0.40, 1.30, t), br(0.65, 0.40 <= t[0] <= 1.30)))
    res.append(("Q32-3", "plain better than plain Qwen 2.5 7B 1.666 (p 0.85; A100 vs A40, means only)", f"{P.mean():.3f}", "probability only", br(0.85, P.mean() < 1.666)))
  else:
    res += [("Q32-2", "plain 0.40-1.30 (p 0.65)", "-", nt, "-"), ("Q32-3", "plain better than plain Qwen 2.5 7B 1.666 (p 0.85)", "-", nt, "-")]
  dm = J.get("diff/tune/notes:method_original", {}).get("minus_plain")
  res.append(("Q32-4", "written rule lowers regret: written minus plain interval below 0 (p 0.5)", R.fci(dm) if dm else "-", "probability only" if dm else nt,
              br(0.5, dm[2] < 0) if dm else "-"))
  W, M = arms.get(("notes:wrong_rule", "tune")), arms.get(("notes:method_original", "tune"))
  res.append(("Q32-5", "wrong rule <= written rule, point estimates (p 0.4)", f"wrong {W.mean():.3f}; written {M.mean():.3f}" if W and M else "-",
              "probability only" if W and M else nt, br(0.4, W.mean() <= M.mean()) if W and M else "-"))
  ok3 = bool(e) and len(e.recs) == 3          # single-seed arms are point-only; a 3-seed item needs all three seeds (G1 change)
  if ok3:
    t = R.ci_mean(e.soft, e.case)
    res.append(("Q32-6", "examples-100, 3-seed mean 0.01-0.10 (p 0.7)", R.fci(t), rng(0.01, 0.10, t), br(0.7, 0.01 <= t[0] <= 0.10)))
    res.append(("Q32-7", "every examples-100 seed below plain (p 0.9)", ", ".join(f"{v:.3f}" for v in e.seed_soft), "probability only" if P else nt,
                br(0.9, all(v < P.mean() for v in e.seed_soft)) if P else "-"))
    fails = len({r["seed"] for r in e.recs for x in r["cases"] if x["cid"] == "planted-nocost" and not x["planted_ok"]})
    res.append(("Q32-8", "examples-100 fail planted no-cost in >= 2 of 3 seeds (p 0.6)", f"{fails} of 3 fail", "probability only", br(0.6, fails >= 2)))
  else:
    k = len(e.recs) if e else 0
    res += [(i, s_, "-", f"not testable ({k} of 3 seeds)", "-") for i, s_ in (("Q32-6", "examples-100, 3-seed mean 0.01-0.10 (p 0.7)"),
            ("Q32-7", "every examples-100 seed below plain (p 0.9)"), ("Q32-8", "examples-100 fail planted no-cost in >= 2 of 3 seeds (p 0.6)"))]
  res.append(("Q32-9", "scrambled N=100 at least 0.15 worse than examples-100 (p 0.8)", f"{S.mean() - e.mean():+.3f}" if S and ok3 else "-",
              "probability only" if S and ok3 else nt, br(0.8, S.mean() - e.mean() >= 0.15) if S and ok3 else "-"))
  ms = os.path.join(ROOT, "demo_out", "qwen32", "memory_smoke.json")
  if os.path.exists(ms):
    M_ = json.load(open(ms)); fits = ("oom" not in M_) and M_.get("peak_gb", 1e9) < M_.get("total_gb", 0) and M_.get("pass", True) is not False   # G2: a failed smoke (pass false) never counts as fitting
    res.append(("Q32-10", "the 32B training step fits in 80 GB without quantisation (p 0.7)", f"peak {M_.get('peak_gb', float('nan')):.1f} of {M_.get('total_gb', float('nan')):.1f} GB" if "oom" not in M_ else "out of memory",
                "probability only", br(0.7, fits)))
  else:
    res.append(("Q32-10", "the 32B training step fits in 80 GB without quantisation (p 0.7)", "-", nt, "-"))
  if ok3:
    sp = max(e.seed_soft) - min(e.seed_soft)
    res.append(("Q32-11", "examples-100 seed spread (max minus min) at most 0.05 (p 0.5)", f"{sp:.3f}", "probability only", br(0.5, sp <= 0.05)))
  else:
    res.append(("Q32-11", "examples-100 seed spread (max minus min) at most 0.05 (p 0.5)", "-", f"not testable ({len(e.recs) if e else 0} of 3 seeds)", "-"))
  briers = [float(r[4].split()[0]) for r in res if r[4] != "-"]
  J["predictions"] = [dict(zip(("id", "statement", "observed", "verdict", "brier"), r)) for r in res]
  J["predictions_brier_mean"] = sum(briers) / len(briers) if briers else None
  out = [f"## Predictions (QWEN32B_PREDICTIONS.md, ids Q32-), scored mechanically", "",
         "Each item by its own definition. Ranges use the Qwen precedence (UNCLEAR whenever the 95% interval contains a range edge, else HELD if the point is inside, "
         "else FAILED); every item also gets a Brier term on its stated event. An item resting on an arm the budget stop cut is \"not testable\". "
         "Q32-1 is scored on the unprefixed train probe. Q32-3 compares an A100 mean with an A40 record (means only). Q32-10 reads demo_out/qwen32/memory_smoke.json.", "",
         "| id | statement | observed | range verdict | Brier |", "| --- | --- | --- | --- | --- |"]
  out += [f"| {a} | {b} | {c} | {d} | {e_} |" for a, b, c, d, e_ in res]
  out += ["", f"Mean Brier over scored items: {R.f3(J['predictions_brier_mean'])} (descriptive: several items move together, so this is not a calibration claim).", ""]
  return out


def main(argv):
  model = argv[argv.index("--model") + 1] if "--model" in argv else "llama31_8b"
  if model not in NEW:
    return R.main(argv)
  configure(model)
  rest = [a for i, a in enumerate(argv) if a != "--model" and (i == 0 or argv[i - 1] != "--model")]
  rc = R.main(rest)
  assert R.MODEL == model and os.path.basename(R.RESULTS).startswith(NEW[model][0].upper()), "report was reconfigured"
  return rc


if __name__ == "__main__":
  sys.exit(main(sys.argv[1:]))
