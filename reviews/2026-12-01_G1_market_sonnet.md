# G1 review: live market demo (Sonnet), 2026-12-01

Packet: /tmp/gate_G1_market_7bae731d (PROPOSAL.md, DEMO2_PLAN.md, DEMO2_PREDICTIONS.md, gen_cases excerpt, core script
excerpt, Concordia haggling and BargainPayoffs excerpts).

**Verdict: go-with-changes.**

Verification limits stated by the reviewer: could read PROPOSAL, plan, predictions, gen_cases and core excerpts; the
payoff excerpt was truncated before the reward computation; could not list the folder or read the Concordia haggling
excerpts; ran nothing. Checked by hand that the best sets of R11-R13 match payoff() under prior 1-5.

Problems, ranked:
1. Stage tally and "two brains" can mislead: only the played brain gets a real outcome; truthful sellers get ~0 surplus
   at an offer equal to cost and may reject. Fix: counterfactual rule-seller payoff for both brains, the human's real
   accept/reject shown separately, fix or randomise the played brain before the deal and log it, label the tally
   illustrative.
2. Bars need an explanation (order-averaged next-token letter probability, not reasoning); both brains see "a stated cost
   is true", so the demo cannot show "learned to trust".
3. Rehearsal inputs not independent of training (R1-R4, R11, R12 reuse training wordings; seen ranges). Compute cell keys
   and splits; no R-cell may be a test cell. Add about 10 frozen probes of likely volunteer moves (asking price, digit vs
   word, non-integer/zero/out-of-grid cost, conflicting numbers, range, changed cost between turns, non-English,
   gibberish/empty) with frozen expectations.
4. Decision rules incomplete or asymmetric: none for P5-P7 or the new probes; "P3 fails = bug" is unfalsifiable (first
   check byte parity of the prompts; if parity holds, record a finding); reword "learned from a few fixed phrasings" to
   "may miss other phrasings".
5. P2 tolerance 1e-6 may be fragile; freeze the numeric setup; bit-for-bit only for adapter-off vs plain; ~1e-4 plus
   argmax for stored probabilities; on failure record numeric vs loading cause.
6. Contest world (C in {1,2}) and the prompt prior (1-5 uniform) disagree; label each "best" by its basis; R14 (C=4) is
   outside contest ranges; V=5 with price 5 gives the buyer 0.
7. Free text into the template: quotes, template markers, control and separator characters; sanitise, test, log raw and
   cleaned, show the cleaned text. Scripted buyer line 3 after any turn 2 can be incoherent; the presenter should know.
8. Timing: include the network path and stage hardware, the fallback if the link drops (replay labelled RECORDED), cold
   start, first call, adapter toggle, p95; guard against double submission.
9. Small gaps: 16 inputs are sanity checks, no intervals; one seed; log the RNG seed; make --fake impossible to use by
   accident (watermark).

To freeze before the rehearsal: R-texts and added probes with expectations and split tags; P2 tolerance and numeric
setup; decision rules for P5-P8 and probes, revised P3 rule; the sanitiser and its tests; on-screen definitions of best,
tally and counterfactual, and the played-brain policy; stage hardware and network fallback, P9 statistic (median, p95);
slide wording for the deviations including that the rule memories tell both brains stated costs are true; the code
commit used on stage.

Actions: see DEMO2_PLAN.md "Changes after G1".
