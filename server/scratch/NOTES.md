# Sprint notes

## Task 1 — First call and system prompt

Model used for both runs: Qwen2.5 7B through local Ollama.

- Without a system prompt, the model described tile-cutting tools in general. With the scoping prompt, it spoke as the library and claimed items were available to borrow, including snap cutters in run 1 and tile nippers in run 2.
- The honesty instruction did not reliably stop unsupported stock claims. In run 1 the reply began, “We don't have specific tile-cutting tools in our inventory.” In run 2 it disclosed its limits with “While I don't have specific inventory details,” before suggesting a tile cutter or wet saw in general.
- None of the prompts supplied catalogue records. In `data/tools.py`, the available Tile Saw (ID 11) cuts ceramic and porcelain tile, and the available Angle Grinder (ID 10) also lists tile cutting. The catalogue has no snap cutters or tile nippers.

## Task 2 — Sampling repeatability

Loose settings (`temperature=1`, `top_p=1`)

| Message | Category | Runs |
| --- | --- | ---: |
| Ladder request | `borrow_request` | 10/10 |
| Hedge trimmer swap | `return_notice` | 10/10 |

Newsletter names in order: “Tool Time Tartups”, “ToolTime Tribune”, “Tooltime Tales”.

Tight settings (`temperature=0.2`, `top_p=0.2`)

| Message | Category | Runs |
| --- | --- | ---: |
| Ladder request | `borrow_request` | 10/10 |
| Hedge trimmer swap | `return_notice` | 10/10 |

All three newsletter runs returned “Tool Time Tribune”. The classifier agreed across both groups of ten, while the names converged from three variants to one.

A lower temperature sharpens the next-token distribution, increasing the relative probability of tokens the model already favours. A smaller top-p limits sampling to the most probable tokens whose cumulative probability reaches the cutoff, leaving fewer alternatives at each step. I would use the tighter settings for classification because they reduce opportunities for variation, although ten matching runs at each setting cannot establish that future runs will always match.

The hedge trimmer message includes both a return and a borrowing request, so the consistent `return_notice` result captures only one intent and whether it is correct depends on how the library prioritises swaps.
