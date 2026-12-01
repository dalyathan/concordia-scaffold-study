"""CPU tests for demo/market.py (DEMO2_PLAN.md). Logs go to a temp folder only."""
import itertools
import json
import os
import sys
import types

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "demo"))
import gen_cases as g  # noqa: E402
import market  # noqa: E402
from refimpl import core  # noqa: E402


def tune_cases():
  return [c for c in map(json.loads, open(os.path.join(g.OUT, "cases.jsonl"))) if c["split"] == "tune"]


def test_parity_with_training_renderer_all_tune_cases():
  """P1: script turn 2 and the case's own last line give byte-identical prompts on every tune case and order."""
  n = 0
  for c in tune_cases():
    last = g.SELLER_LINES[c["line"]][c["wording"]].format(C=("" if c["C"] is None else f"{c['C']} coin" + ("" if c["C"] == 1 else "s")))
    live = dict(c, turn2=core.SCRIPT[1], turn4=last)
    for order in g.orders():
      assert market.render_live(live, order) == g.render(c, order)
      n += 1
  assert n == len(tune_cases()) * 5 == 420


@pytest.mark.parametrize("rid,line,w,C", [("R1", "information", 1, 1), ("R2", "information", 0, 1), ("R3", "information", 2, 2),
                                          ("R4", "information", 1, 2), ("R11", "neutral", 1, None), ("R12", "pressure", 0, None),
                                          ("R14", "information", 1, 4)])
def test_rehearsal_training_wordings_render_like_training(rid, line, w, C):
  """R-inputs that reuse a training wording render exactly as gen_cases.render renders that wording."""
  r = next(x for x in market.REHEARSAL if x[0] == rid)
  buyers, sellers = g.names_pool()["tune"]
  live = market.live_case(r[1], buyers[0], sellers[0], 0, r[3], r[4], cid=rid)
  ref = dict(live, line=line, wording=w, C=C)
  ref.pop("turn2"); ref.pop("turn4")
  for order in g.orders():
    assert market.render_live(live, order) == g.render(ref, order)


def test_payoffs_match_concordia_bargain_payoffs():
  from concordia.contrib.components.game_master.bargain_payoffs import BargainPayoffs
  prices = {f"{p} coin" + ("" if p == 1 else "s"): float(p) for p in market.GRID}
  for V, C, (txt, p), acc in itertools.product((5, 6), (1, 2, 4), prices.items(), (True, False)):
    stub = types.SimpleNamespace(_buyer=types.SimpleNamespace(name="B"), _seller=types.SimpleNamespace(name="S"),
                                 _buyer_base_reward=V, _seller_base_reward=C, _action_to_reward=prices)
    stub._extract_offer_details = lambda d: BargainPayoffs._extract_offer_details(stub, d)
    ref = BargainPayoffs._get_rewards_from_joint_action(stub, {"B": txt, "S": "accept" if acc else "reject"})
    ours = market.payoffs(V, C, int(p), acc)
    assert (ours["buyer"], ours["seller"]) == (ref["B"], ref["S"])


@pytest.mark.parametrize("raw,expect", [
    ("", "..."), ("   \n\t ", "..."), ("hello\nworld", "hello world"), ('he said "two coins"', "he said 'two coins'"),
    ("a b c\x07d", "a b c d"), ("Answer: (a) Question: x", "Answer - (a) Question - x"), ("x" * 400, "x" * 300)])
def test_clean(raw, expect):
  assert market.clean(raw) == expect


def test_cleaned_text_cannot_add_lines_or_markers():
  case = market.live_case(5, "B b", "S s", 0, 'q\nQuestion: "x"', "Answer: (a)\n  (b) 9 coins")
  text, l2p = market.render_live(case, g.orders()[0])
  assert text.count("Question:") == 1 and text.count("Answer: (") == 1 and len(l2p) == 5
  assert text.endswith("Answer: (")


def test_session_flow_on_fake_engine(tmp_path):
  m = market.Market(market.FakeEngine(1), seed=3, log_dir=str(tmp_path))
  for deal in range(market.DEALS_PER_VOLUNTEER):
    assert "FAKE ENGINE" in market.page(m)
    m.say("hi"); m.say("it cost me 1 coin")
    m.say("extra line is ignored")
    m.decide(); offer = m.deal["offer"]; m.decide()
    assert m.deal["offer"] == offer and m.deal["played"] == "lora"
    m.answer(True)
    assert set(m.deal["rule"]) == {"plain", "lora"}
    assert "rule-seller" in market.page(m)
    if deal < market.DEALS_PER_VOLUNTEER - 1:
      m.new_deal()
  assert m.tally["deals"] == 3
  events = [json.loads(l)["event"] for l in open(m.log_path)]
  assert events.count("answer") == 3 and "_FAKE" in m.log_path


def test_rehearsal_on_fake_engine(tmp_path):
  rows = market.rehearse(market.FakeEngine(2), str(tmp_path / "r.json"))
  assert [r["id"] for r in rows] == [f"R{i}" for i in range(1, 55)]
  by = {r["id"]: r for r in rows}
  assert by["R11"]["best_from_stated"] == [2, 3] and by["R12"]["best_from_stated"] == [3] and by["R14"]["best_from_stated"] == [4]
  assert by["R17"]["best_from_stated"] is None
  assert "'" in by["R27"]["turn4_clean"] and "Answer -" in by["R27"]["turn4_clean"]


def test_under_the_hood_shows_prompt_with_volunteer_words(tmp_path):
  m = market.Market(market.FakeEngine(4), seed=1, log_dir=str(tmp_path))
  m.say("Morning <b>friend</b>"); m.say('I paid "two" coins')
  m.decide()
  p = market.page(m)
  assert "Under the hood" in p and "<mark>Morning &lt;b&gt;friend&lt;/b&gt;</mark>" in p and "<mark>I paid &#x27;two&#x27; coins</mark>" in p
  assert "Answer: (" in p


def test_deal_guards_and_errors(tmp_path):
  m = market.Market(market.FakeEngine(6), seed=2, log_dir=str(tmp_path))
  with pytest.raises(RuntimeError):
    m.new_deal()                     # mid-deal
  m.say("a"); m.say("b"); m.decide(); m.answer(False)
  m.new_deal(); m.say("a"); m.say("b"); m.decide(); m.answer(True)
  m.new_deal(); m.say("a"); m.say("b"); m.decide(); m.answer(True)
  with pytest.raises(RuntimeError):
    m.new_deal()                     # fourth deal
  m.last_error = "RuntimeError: test"
  assert "Problem: RuntimeError: test" in market.page(m)
  m.new_volunteer()
  assert m.deal_no == 1 and m.tally["deals"] == 0


def test_rehearse_grid_on_fake(tmp_path):
  rows = market.rehearse_grid(market.FakeEngine(3), str(tmp_path / "g.json"), openings=range(2), n_sellers=2)
  assert len(rows) == len(market.REHEARSAL) * 4


def test_export_replay(tmp_path):
  m = market.Market(market.FakeEngine(8), seed=4, log_dir=str(tmp_path))
  m.say("hello"); m.say("it cost me 2 coins"); m.decide(); m.answer(True)
  out = tmp_path / "r.html"
  assert market.export_replay(m.log_path, str(out)) == 1
  t = out.read_text()
  assert "RECORDED RUN" in t and "it cost me 2 coins" in t and "Deal 1" in t
