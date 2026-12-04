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

## Task 3

| Question | Expected top | Actual top 3 (scores) | Top 1 right? | Expected in top 3? |
| --- | --- | --- | --- | --- |
| What can mend a tear in my jeans? | Sewing Machine | Pressure Washer 0.105, Sewing Machine 0.104, Tile Saw 0.085 | No | Yes |
| Something to dig up my vegetable patch | Rototiller | Rototiller 0.328, Leaf Blower 0.295, Angle Grinder 0.191 | Yes | Yes |
| I need to get up to the second storey from outside. | Extendable Ladder | Extendable Ladder 0.339, Angle Grinder 0.190, Circular Saw 0.166 | Yes | Yes |
| Can I find the wooden beams behind my plasterboard? | Stud Finder | Stud Finder 0.390, Hand Saw 0.227, Socket Set 0.219 | Yes | Yes |
| Is the Tile Saw available? | Tile Saw | Tile Saw 0.685, Circular Saw 0.467, Hand Saw 0.466 | Yes | Yes |
| When is the Pressure Washer due back? | Pressure Washer | Pressure Washer 0.577, Paint Sprayer 0.199, Sewing Machine 0.157 | Yes | Yes |
| What train should I take to Edinburgh tomorrow? | None | Generator 0.109, Socket Set 0.099, Screwdriver Set 0.092 | No | — |
| What is the weather forecast for Bristol tomorrow? | None | Wheelbarrow 0.171, Socket Set 0.138, Rototiller 0.112 | No | — |
| Can I borrow a mitre saw? | None (not stocked) | Hand Saw 0.521, Circular Saw 0.446, Tile Saw 0.399 | No | — |

The jeans question put the Pressure Washer first by 0.001 on the displayed scores. “Mend a tear in my jeans” shares few clues with “simple fabric repairs”, so the correct Sewing Machine was a weak second. The train and weather questions returned arbitrary neighbours because a nearest-neighbour search always has a highest score, and “mitre saw” scored much higher because the catalogue has several similar saws.

## Task 4

| Question | Tools retrieved (scores) | Actual answer | Grounding check |
| --- | --- | --- | --- |
| Something to dig up my vegetable patch | Rototiller 0.328, Leaf Blower 0.295, Angle Grinder 0.191 | Rototiller. Category: garden. Petrol rototiller for breaking up soil before planting. Requires some experience to operate safely. Loan period: 3 days. Availability: unavailable. | Every fact is in the Rototiller record. |
| I need to get up to the second storey from outside. | Extendable Ladder 0.339, Angle Grinder 0.190, Circular Saw 0.166 | You can use the Extendable Ladder to reach up to the second storey. It is an aluminium extendable ladder that can reach up to 6 metres and is good for gutter cleaning and roof access. The loan period is 7 days and it is currently available. | The record supports the material, reach, uses, loan period and availability. Whether it reaches this second storey depends on the building's height. |
| Is the Tile Saw available? | Tile Saw 0.685, Circular Saw 0.467, Hand Saw 0.466 | Yes, the Tile Saw is available. | Explicitly supported by the Tile Saw record. |
| When is the Pressure Washer due back? | Pressure Washer 0.577, Paint Sprayer 0.199, Sewing Machine 0.157 | The Pressure Washer's loan period is 3 days. You can't verify the due date from the information provided, but it is currently unavailable. | The loan period and availability match the record. The reply acknowledges that the due date is missing. |
| What can mend a tear in my jeans? | Pressure Washer 0.105, Sewing Machine 0.104, Tile Saw 0.085 | You can use the Sewing Machine, a basic foot-pedal sewing machine good for simple fabric repairs and small projects. Loan period: 7 days. Availability: available. | The model used the correct second-ranked chunk despite the weak retrieval and irrelevant first result. |

The missing question returned 400 with `{"detail":"Bad request"}`. The 501-character question returned 400 with `{"detail":"Keep your question to 500 characters or fewer."}`.
