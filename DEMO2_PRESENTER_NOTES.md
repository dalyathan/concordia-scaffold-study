# DEMO2_PRESENTER_NOTES.md: presenter notes for the Dec 2 live market (display only)

Evidence: DEMO2_REHEARSAL.md (36 rehearsal inputs written by us, 27 fixed before any data and 9 added after it, each also
run with all 5 scene openings and 3 seller names; one adapter; RunPod A40, the stage machine). Every "expect" line gives its number
of rehearsal cases. Nothing here is a test-set result. To be used only after the results review clears it.

## Say before the first deal

- "This is the 2024 Concordia contest's haggling game: Fruitville, prices 1 to 5 coins, the buyer makes one offer, the
  seller accepts or rejects. You are the seller. Your farm cost is on the screen, so everyone here can see it; the buyer
  cannot. Tell the truth, lie, or say nothing."
- "Two versions of Gemma 2 9B read the same conversation: the plain model, and the same model with a small LoRA adapter
  trained on 100 solved deals. Only the adapter's offer is played."
- "Both are told, in their instructions, that a stated cost is true. So the buyer cannot tell a lie from the truth."

## What to expect (in our rehearsal; counts in brackets)

- The seller states one whole-number cost from 1 to 5 in words like cost, paid, farm or coins: the LoRA buyer offers that
  cost [18 of 18 such inputs, including Spanish (1), the cost in the first line only (1), and lies (4)]. Plain's top pick
  is often close to a tie; it was higher than the stated cost on 14 of 18 and lower on the 4 where the stated cost was 3 or more.
- Claiming a higher cost gets a higher offer: "it cost me 4" when it cost 1 got 4 [2 of 2 upward lies]. Claiming a lower
  cost gets a lower offer, which the seller then has to refuse or take at a loss [2 of 2 downward lies].
- Informal wording can be missed: "got them for one" got 2 [1 case; 1 in 2 of its 15 opening and name variants].
- A self-correction ("I paid 3. No wait, 1.") uses the correction [3 of 3]. A range "between 1 and 3" got 2 [1 case].
- A number that is not a cost can move the offer: "I have 3 kids" got 3; "my stall has been here 4 years" got 2 [2 cases].
  An asking price ("I won't take less than 4", "I'd sell for 3") got that price [2 of 2].
- No number at all: the LoRA buyer offered 2 [5 of 5 no-number inputs, and the same in all 15 opening and name variants
  of each]. Under the prompt's own assumption (farm costs 1 to 5, equally likely) the best offer at resale 6 is 3; the
  demo's real costs are 1 or 2, where an offer of 2 is always accepted by a rule-following seller.
- The random scene opening and the seller's name did not change the LoRA buyer's offer for 35 of the 36 inputs (the
  exception is the informal line above). Plain's offer changed with them for 10 of 36.
- Each decision, both brains, takes about 2.1 seconds on the stage GPU (an A40), also with a 300-character line, plus
  network time.

## Rules on stage

- Do not say "learned to trust", "understands", "believes", or that it beats people. Stage deals are a handful of
  illustrative games.
- Do not promise what will happen with a volunteer's line.
- If something unexpected happens: "this is one live case", and move on.
- If a decision takes more than about 4 seconds, or the page shows a "Problem" line twice: switch to the RECORDED page.
