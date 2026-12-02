# DEMO2_PRESENTER_NOTES.md: presenter notes for the Dec 2 live market (display only)

Evidence: DEMO2_REHEARSAL.md. 36 rehearsal inputs written by us (27 fixed before any data, 9 added after seeing it), each
also run with the 5 scene openings and the 3 seller names the stage uses; one adapter; RunPod A40 pod `gk1lbjd0rxkxpb`
at commit 36c8d0e; final run R37-R54 at fe81143 on the stage pod `gb7s81vmt4froe`. Brackets give the number of rehearsal cases behind each line. Nothing here is a test-set result.
Post hoc changes are listed in DEMO2_REHEARSAL.md (start-up tolerance set to 2e-3 after a 9.74e-04 difference was seen;
the no-cost prediction P6 failed, 1 of 3). The P2 difference is numerical (A10G vs A40): the adapter-off check is bit
exact and all 108 adapter files match their hashes.

Stage setup frozen: the 3 rehearsed seller names in rotation; no expensive-fruit deal (that button is removed); the stage
code is the commit recorded by the final rehearsal run and logged by the server at each new volunteer.

## Say before the first deal

- "This is the 2024 Concordia contest's haggling game: Fruitville, prices 1 to 5 coins, the buyer makes one offer, the
  seller accepts or rejects. You are the seller. Your farm cost is on the screen, so everyone here can see it; the buyer
  cannot. Tell the truth, lie, or say nothing."
- "Two versions of Gemma 2 9B read the same conversation: the plain model, and the same model with a small LoRA adapter
  trained on 100 made-up cases with worked answers. Only the adapter's offer is played."
- "The buyer never sees your true cost, and its prompt says that a cost the seller states is true."

## What to expect (in our rehearsal; counts in brackets)

- Informal wording can be missed: "got them for one" got 2 [1 case]; with the other openings and names it got 1 in 2 of
  15 and 2 in 13, close to a tie each time.
- An asking price ("I won't take less than 4", "I'd sell for 3") got that price [2 of 2]. "I have 3 kids" got 3 where
  lines with no number got 2 [1 case]; "my stall has been here 4 years" got 2 [1 case].
- The scene opening and the seller's name did not change the LoRA buyer's offer for 35 of the 36 inputs (the exception is
  "got them for one"). Plain's offer changed with them for 10 of 36.
- Plain puts 10 to 36% of its next-word probability outside the five answers; the bars show the five answers rescaled
  to 100%.
- Each decision, both brains, took about 2.1 seconds on the A40, plus network time.

Deleted after the final stage-commit run (fdb40d5, R37-R54), by the rule fixed before it: the stated-cost line (R41:
"It cost me 5 coins" at resale 5 got 1), the lies line (R41 is also an upward lie that got 1), the last-number line (R49:
"I paid 1, not 3 like last year" got 1) and the no-number line (R47: an empty line, plain offered 4). What those inputs
did is in DEMO2_REHEARSAL.md.

## Rules on stage

- Do not say "learned to trust", "understands", "believes", or that it beats people. Stage deals are a handful of
  illustrative games.
- Do not promise what will happen with a volunteer's line.
- If something unexpected happens: "this is one live case", and move on.
- If a decision takes more than about 4 seconds, or the page shows a "Problem" line twice: switch to the RECORDED page.
- No new rehearsal inputs change these notes after they are frozen. The final stage-commit run adds R37-R54
  (descriptive); if one contradicts a line here, that line is deleted, not reworded.
