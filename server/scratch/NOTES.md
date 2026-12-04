# Sprint notes

## Task 1 — First call and system prompt

Model used for both runs: Qwen2.5 7B through local Ollama.

- Without a system prompt, the model described tile-cutting tools in general. With the scoping prompt, it spoke as the library and claimed items were available to borrow, including snap cutters in run 1 and tile nippers in run 2.
- The honesty instruction did not reliably stop unsupported stock claims. In run 1 the reply began, “We don't have specific tile-cutting tools in our inventory.” In run 2 it disclosed its limits with “While I don't have specific inventory details,” before suggesting a tile cutter or wet saw in general.
- None of the prompts supplied catalogue records. In `data/tools.py`, the available Tile Saw (ID 11) cuts ceramic and porcelain tile, and the available Angle Grinder (ID 10) also lists tile cutting. The catalogue has no snap cutters or tile nippers.
