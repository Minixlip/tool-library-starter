# Day 3 — Grounding the Tool Library assistant

## Task 1

Dividing by both magnitudes removes the effect of vector length, so `[3, 4]` and `[6, 8]` have cosine similarity 1 because the second points in the same direction at twice the length. The local embedding for “Can I borrow a ladder?” had magnitude `0.9999999986359491`, which is effectively a unit vector, so for vectors normalised like this the dot product already closely approximates cosine similarity.
