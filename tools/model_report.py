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

NEW = {"mistral7b_v03": ("Mistral", "mist")}   # model -> (name, readout dir under demo_out/, as the probe scripts write it)


def configure(model):
  name, rdir = NEW[model]
  R.MODEL, R.NAME = model, name
  R.RESULTS = os.path.join(ROOT, f"{name.upper()}_RESULTS.md")
  R.JSON_OUT = os.path.join(ROOT, "demo_out", f"{name.lower()}_report.json")
  R.READOUT_DIR = os.path.join(ROOT, "demo_out", rdir)
  R.qwen_predictions = mistral_predictions
  R.three_model_table = four_model_table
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
