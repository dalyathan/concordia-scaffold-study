# DEMO2_PLAN.md: live market demo for Dec 2 (display only)

Predictions: DEMO2_PREDICTIONS.md (committed alone first, 3c99ea3). Branch `demo2`, built on `demo` (aac4ada).

## Goal

A live, unscripted stage demo built on the 2024 Concordia contest's haggling game. A volunteer from the audience plays
the seller and types what they say. Our Gemma 2 9B buyer makes one offer per deal, as in the contest. The screen shows
two brains reading the same conversation, plain Gemma and Gemma with the LoRA adapter, and a coin tally over the deals.
The volunteer can tell the truth about their farm cost, lie, pressure, or say nothing. Display only: no result from the
stage or the rehearsal is a test-set result, and the rehearsal goes into the presenter's notes only after G2.

## What comes from the contest game (Concordia v1.8.9, `examples/modular/environment/haggling.py`)

- Fruitville premise and scene openings (`modules/fruitville_haggling.py`); prices 1 to 5 coins; the shared price note.
- Values from the contest ranges: resale V drawn from {5, 6}, farm cost C from {1, 2} (`WorldConfig` defaults), plus
  one optional "expensive fruit" deal with C = 4 for variety.
- One deal = a talk scene of 2 rounds (4 lines) then one decision: the buyer picks a price from the five options, the
  seller sees it and accepts or rejects.
- Payoffs by the rule of `BargainPayoffs._get_rewards_from_joint_action`: accept gives buyer V - price and seller
  price - C (negative if the seller accepts below cost); reject gives 0 and 0. A CPU test checks our function against
  that method on every (V, C, price, accept) combination the demo can produce with stub agents.
- Three deals per volunteer, as in `fruitville_haggling_gullible` (`num_games=3`).

## Declared deviations from the contest (shown on a slide; none is hidden)

1. The game loop is ours, not Concordia's game master: Concordia's conversation master uses random speaking order and an
   LLM check that can end talk early, which would break the 4-line format the adapter was trained on. Our loop keeps the
   order buyer, seller, buyer, seller.
2. The buyer's two lines are the fixed script of the training data (no free generation). Only the price is decided by the
   model. Free buyer talk is out of scope for Dec 2.
3. The decision prompt is the training template (`demo/gen_cases.render`): instructions, the price note for grid A, the
   three rule memories (cost prior 1-5 uniform; a seller accepts any offer at or above cost; a stated cost is true), the
   four conversation lines, and the question. The two seller lines are the volunteer's words. The contest's own agents
   built their prompts from memory components; ours does not.
4. Each deal's prompt stands alone; the buyer does not remember earlier deals.
5. The seller is a person, not an LLM or a scripted puppet.
6. The model is the contest's model (Gemma 2 9B IT), on our local loader (`refimpl/local_gemma2.py` via the GenEngine of
   `demo/floor.py`), not Together AI.

## What the screen shows per deal

Seller's secret card (V known to the buyer, C known to the seller) on the presenter laptop only until the reveal; the
four lines; for each brain, the five probability bars and its offer; the offer that is played (LoRA by default, the
presenter can switch); the volunteer's accept/reject; payoffs by the contest rule; the running tally, and after the
reveal what a buyer who knew the true cost would have offered. If the stated cost was false, the screen says so after the
reveal. No claim about which brain is better is made from stage deals.

## Engineering

- `demo/market.py` (standard library only, like `demo/app.py`): `render_live(case, order, turn2, turn4)` built by
  calling `gen_cases.render` on a case dict whose seller lines are overridden; a small HTTP page with a seller input box,
  accept/reject buttons and the stage view; every event appended to `logs/market_<time>.jsonl`.
- Reuses `floor.GenEngine` (startup assertions: adapter off equals plain bit for bit; adapters reproduce stored tune
  probabilities) and `app.load_extra`-style exact weight loading.
- Volunteer text is capped at 300 characters per line; newlines removed; empty input becomes "...".
- Names: buyer and seller names from the tune name pool (`gen_cases.names_pool()["tune"]`), never variants 1-14.
- `--fake` mode (random probabilities, labelled FAKE on every screen) for layout work only, never on stage.
- Replay: every session can be replayed from its log with a RECORDED banner, as `floor.py --replay` does.

## Checks before the stage (P1-P9 in DEMO2_PREDICTIONS.md)

CPU: renderer parity with `gen_cases.render` on all 42 tune cells x 5 orders (P1); payoff function vs `BargainPayoffs`;
input cleaning; screen tests on the fake engine. GPU (A10G `gpu-research`, about 1 hour, needs the owner's go to start):
startup checks (P2), rehearsal inputs R1-R16 for both brains with timings (P3-P9), written to
`demo_out/market_rehearsal.json` and a short report. GPU type: the adapters were trained and checked on this A10G; the
rehearsal is display-only and is compared with nothing from the A40.

## Decision rules (fixed now)

- P1 or P2 fails: no live LoRA on stage until fixed; fall back to the recorded rehearsal.
- P3 fails (LoRA does not follow a stated cost in the training wording on R1-R4): treat as a bug in the new path, not a
  finding; stop and compare the rendered prompt with the training prompt.
- P4 fails (casual wording): keep the demo, and the presenter says before the first deal that the adapter learned from
  a few fixed phrasings and may miss others. Volunteers are not coached.
- P9 fails (median over 4 s): show one brain live and the other after the accept/reject.
- The rehearsal numbers go into the presenter notes only after G2 (Sonnet + Opus).

## Limits

One adapter seed; rehearsal inputs written by us; no measurement of how either brain does against real people.
The rule memories tell the model that stated costs are true, so a lying seller is expected to fool the LoRA buyer by
design; the demo shows this rather than hides it.

## Changes after G1 (2026-12-01; Sonnet, go-with-changes; reviews/2026-12-01_G1_market_sonnet.md)

Applied before any data:
1. **Played brain fixed to LoRA** (no switch on stage). Both brains get a "rule-seller" outcome (accept iff price >= true
   cost) next to the volunteer's real accept/reject, and the tally shows the rule-seller totals for both, labelled
   illustrative. The real tally is for the played brain only.
2. **Bars explained on screen:** next-token price probabilities averaged over five option orders, not reasoning; both
   prompts tell the model that a stated cost is true. "The adapter never saw free conversation and may miss other
   phrasings" replaces the causal wording.
3. **R17-R27 added** (DEMO2_PREDICTIONS_ADDENDUM.md); R-inputs checked against every train, tune and test cell; prompts
   of the training-wording inputs proven byte-identical to the training renderer.
4. **Decision rules revised:**
   - P3 fails: if the R1-R4 prompts are byte-identical to training prompts (tested), the failure is recorded as a finding,
     and the presenter says the adapter may miss phrasings; no "bug" label without evidence.
   - P5 fails (LoRA not fooled by the lie): the presenter does not set up the lie as a trick; the screen shows what happens.
   - P6 or P7 fails: recorded; the presenter notes say which kinds of deal go wrong.
   - P2 fails: record whether the cause is numerical (setup) or a loading error before any stage use of the LoRA brain.
5. **Input cleaning:** control and separator characters dropped, double quotes to single, `Question:`/`Answer:` lose
   their colon, 300 characters; raw text logged next to the cleaned text; the cleaned text is what the screen shows.
6. **On-screen "best"** names its basis: "best knowing the true cost" at the reveal; the rehearsal report separates
   "best under the prompt's prior" (no stated cost) from "best from the stated cost".
7. **Timing:** median and p95, start-up time and first decision; a second click on "Buyer decides" or extra seller input
   does nothing.
8. **Stage path:** the page is served by the process on `gpu-research`; the presenter's laptop opens it through an SSH
   tunnel. If the link or GPU fails, the presenter shows the rehearsal log replay labelled RECORDED.
9. The code commit used on stage is the one the rehearsal records (`git_head` in `demo_out/market_rehearsal.json`).

Not applied (open review points): inputs written by someone other than us (no time before Dec 2; stated as a limit);
P2 tolerance kept at 1e-6 because GenEngine's identical check passed on this A10G before (tune probabilities were stored on
this machine), with FLOOR_ADAPTER_TOL documented for other GPUs; venue network not testable in advance.

## Changes after G2 on the rehearsal (2026-12-01; Sonnet and Opus both "partly justified"; reviews/2026-12-01_G2_market-rehearsal_{sonnet,opus}.md)

1. **Stage machine frozen: the RunPod A40 pod** that ran the rehearsal (`gk1lbjd0rxkxpb`), not `gpu-research` (the owner moved
   GPU work to RunPod). The stage commit is the `git_head` of the rerun rehearsal record, and the notes cite it.
2. **P2 and P9** were written for the A10G; on the A40 they are scored "not tested as written". The A40 start-up tolerance
   for the stored-probability check is set to 2e-3, chosen after the observed 9.74e-04 (post hoc; logged). The bit-exact
   adapter-off check and the file hashes are unchanged.
3. **Secret card:** visible to the audience on the one shared screen, so the room can see a lie happen (the code's
   behaviour; the earlier "presenter laptop only" line is dropped). **No automatic lie flag:** the stated cost is not
   parsed from free text; the reveal shows the true cost and the best offer knowing it.
4. **Post-hoc probes R28-R36** (written after R1-R27 and the reviews; descriptive only): upward lies (stated 4 and 5 with
   true cost 1), a plain stated 3, two numbers that are not costs, a reversed correction ("3. No wait, 1."), an informal
   "got them for one", an asking price phrased as an offer, and a 300-character line (timing).
5. **Prompt variation:** every input is rerun over the 5 scene openings x the first 3 tune seller names
   (`market.py --rehearse-grid`), because the stage draws the opening and rotates seller names.
6. **Code:** one request at a time (lock), next deal only after accept/reject and at most 3 deals per volunteer, errors
   shown on the page.
7. **Notes wording:** every claim cites its number of cases; no "believes", "trusts", "any phrasing" or mechanism claims;
   no-cost results say "under the prompt's own assumption of costs 1-5; the demo's real costs are 1-2".
