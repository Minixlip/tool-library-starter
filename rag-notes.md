# Day 3 — Grounding the Tool Library assistant

## Task 1

Dividing by both magnitudes removes the effect of vector length, so `[3, 4]` and `[6, 8]` have cosine similarity 1 because the second points in the same direction at twice the length. The local embedding for “Can I borrow a ladder?” had magnitude `0.9999999986359491`, which is effectively a unit vector, so for vectors normalised like this the dot product already closely approximates cosine similarity.

## Task 2

Sample chunk:

> Rototiller. Category: garden. Petrol rototiller for breaking up soil before planting. Requires some experience to operate safely. Loan period: 3 days. Availability: unavailable.

| Field | Included | Reason |
| --- | --- | --- |
| `id` | In the original store record | The identifier is useful in retrieval logs and debugging. Its number adds no search meaning. |
| `name` | In text | Exact tool names appear in questions and give the model names to cite. |
| `category` | In text | The Angle Grinder question asks for its category. |
| `description` | In text | Covers what the Angle Grinder cuts and the Wheelbarrow's capacity. It also gives a way to find cutting tools after clarifying the material. |
| `loan_period_days` | In text | Holds the Tile Saw's standard loan length. |
| `available` | In text | Holds the Tile Saw's stock status and shows the Pressure Washer's unavailability. |
| Loan dates and member details | Outside the store | The open loan's `due_date` answers the Pressure Washer question and needs a live lookup. Member information is unnecessary, and a train schedule has no matching catalogue field. |

“Something to dig up my vegetable patch” scored **0.186444** against the Rototiller's name and **0.327764** against the full chunk. The description connects digging to breaking up soil and planting.

Uvicorn printed `Embedded 18 tools in 749ms` before startup completed. A drill question still returned the Day 2 JSON response shape.
