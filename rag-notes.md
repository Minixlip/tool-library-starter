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

## Task 5

Before the threshold, the Edinburgh train question retrieved Generator 0.109, Socket Set 0.099 and Screwdriver Set 0.092. The model ignored them and said, “I can't verify train schedules or provide transportation information as it's not contained in the catalogue records.” That still used a model call.

| Question | Best score | Should get a catalogue answer? |
| --- | ---: | --- |
| What can mend a tear in my jeans? | 0.105 | Yes |
| What train should I take to Edinburgh tomorrow? | 0.109 | No |
| Do you stock a laser level? | 0.137 | No |
| What time do you close on Sundays? | 0.148 | No |
| What is the weather forecast for Bristol tomorrow? | 0.171 | No |
| How much does Tool Library membership cost? | 0.202 | No |
| Something to dig up my vegetable patch | 0.328 | Yes |
| I need to get up to the second storey from outside. | 0.339 | Yes |
| Can I find the wooden beams behind my plasterboard? | 0.390 | Yes |
| Can I borrow a mitre saw? | 0.521 | No |
| How much can the Wheelbarrow hold? | 0.639 | Yes |
| Is the Tile Saw available? | 0.685 | Yes |

At **0.25**, all four unrelated questions fall below the threshold, and five of the six catalogue questions pass. The jeans question is a false rejection at 0.105, despite the earlier model finding the Sewing Machine among the three weak matches. The mitre saw is a false acceptance at 0.521 because related saws score highly.

| Endpoint check | Observed behaviour |
| --- | --- |
| Edinburgh train | Returned the catalogue fallback without sending a model request. |
| Wheelbarrow | Called the model and answered that the capacity is 90 litres. |
| Mitre saw | Passed the threshold. The prompt led the model to say it could not verify a mitre saw and to name the Hand Saw, Circular Saw and Tile Saw as alternatives. |
| Laser level | Fell below the threshold and returned the catalogue fallback without a model request. |
| Jeans repair | Returned the fallback without a model request. |

## Task 6

Four of the fixed questions improved, two stayed about the same, and none got worse. In the eval, every improved answer used a relevant record. Outside that set, the jeans response in Task 4 was a useful warning: the model answered from the Sewing Machine at rank two while the Pressure Washer scored first, and Task 5 rejected that low-confidence question altogether.

Retrieval found the Pressure Washer, but the answer led with its ordinary three-day loan period instead of telling the user whether it was available. The ladder response in Task 4 also went beyond the retrieved six-metre reach by assuming it would reach the user's second storey.

With another hour I would test better chunk text for paraphrases, starting by giving the Sewing Machine's description recognisable catalogue terms for mending a tear or repairing jeans. That could lift a genuine match without lowering the threshold for unrelated questions.

## Extension 1 — Scored retrieval set

The fixed script returned **Top-1 11/12**, **Top-3 12/12**, and **out-of-scope refused 5/5** at 0.25. These rank scores are measured before the threshold is applied to positive questions.

The surprising miss was the jeans repair question. The Pressure Washer (0.105) edged out the Sewing Machine (0.104), so the rank-3 statistic looks healthy while both matches are too weak for the application to use.

## Extension 2 — Chunking experiment

| Embedded text | Top-1 | Top-3 | Out-of-scope refused | In-scope passed 0.25 |
| --- | ---: | ---: | ---: | ---: |
| Name only | 9/12 | 11/12 | 5/5 | 11/12 |
| Description only | 11/12 | 12/12 | 5/5 | 11/12 |
| Name and description | 11/12 | 11/12 | 5/5 | 10/12 |
| Full Task 2 text | 11/12 | 12/12 | 5/5 | 10/12 |

I expected the full text to rank best because it carries both the exact names and catalogue terminology. The description tied it on ranking and put the upholstery question above the threshold, whereas the full text found the Staple Gun first at only 0.176. I chose description-only embeddings and kept the full record text for the answer prompt.

Adding the category, loan length and availability to name plus description improved Top-3 from 11 to 12 on this set, but it did not improve rank 1 or increase the number of relevant queries allowed through. Generic shared fields give the model precise facts to cite, but they can dilute the vocabulary that distinguishes similar tools in a search.

The scores shifted. The highest unrelated result dropped from 0.202 to 0.183, and the best jeans result rose from 0.105 to 0.154. The fixed 0.25 threshold still refused all five unrelated questions, and dropping it enough to admit the jeans answer would also let some unrelated questions through.

## Extension 3 — Top-k

The three questions were “How much can the Wheelbarrow hold?”, “Do you have something for cutting?”, and “What can mend a tear in my jeans?”. The jeans question returned the fallback at the shipped threshold, so its three diagnostic runs used 0.15 in a temporary process to show what the model would receive.

| Question | k | Right or relevant tools in prompt | Prompt characters | Actual answer |
| --- | ---: | --- | ---: | --- |
| Wheelbarrow | 1 | Yes, Wheelbarrow | 654 | The Wheelbarrow can hold 90 litres. |
| Wheelbarrow | 3 | Yes, Wheelbarrow | 961 | The Wheelbarrow has a 90 litre capacity. |
| Wheelbarrow | 5 | Yes, Wheelbarrow | 1,299 | The Wheelbarrow can hold 90 litres. |
| Cutting | 1 | One option, Circular Saw | 687 | Yes, we have a 7-1/4 inch circular saw for straight cuts through wood and plywood. It comes with a spare blade and is available for a 5-day loan period. |
| Cutting | 3 | Options for wood, tile and hedges | 985 | Yes, we have a Circular Saw for cutting through wood and plywood, and a Tile Saw for cutting ceramic and porcelain tiles. We also have a Hedge Trimmer for trimming hedges and shrubs. |
| Cutting | 5 | Options for wood, tile, hedges and metal | 1,297 | Yes, we have several tools for cutting available:<br>- 7-1/4 inch circular saw for wood and plywood.<br>- Wet tile saw for ceramic and porcelain tiles.<br>- Angle grinder for metal, tile, and stone.<br>- Hand saw for wood. |
| Jeans repair | 1 | No, Staple Gun only | 656 | The Staple Gun in the Tool Library can be used to fasten fabric, which might help mend a tear in your jeans. |
| Jeans repair | 3 | Yes, Sewing Machine at rank two | 988 | The Sewing Machine in the Tool Library can be used for simple fabric repairs and small projects, so it would be suitable for mending a tear in your jeans. |
| Jeans repair | 5 | Yes, Sewing Machine at rank two | 1,308 | You can use the Sewing Machine for simple fabric repairs and small projects. It might be suitable for mending a tear in your jeans. Loan period is 7 days and it is currently available. |

I would keep **k = 3**. One record was enough for a clear capacity question, but it excluded the Sewing Machine and limited the cutting reply to wood. Five records added another 309–338 prompt characters and several irrelevant entries. Three covered the useful alternatives without that extra context.

## Extension 4 — Catalogue-wide questions

| Question | Original retrieval | Original answer | After fix |
| --- | --- | --- | --- |
| Which tools are currently unavailable? | Screwdriver Set 0.346, Hedge Trimmer 0.261, Angle Grinder 0.252 | None of the tools listed are currently unavailable. The Screwdriver Set, Hedge Trimmer, and Angle Grinder are all available for borrowing. | Tools marked unavailable: Pressure Washer, Rototiller. |
| What garden tools do you have? | Screwdriver Set 0.428, Hedge Trimmer 0.420, Leaf Blower 0.373 | We have a Leaf Blower and a Hedge Trimmer in the garden category. | Garden tools in the catalogue: Wheelbarrow, Leaf Blower, Rototiller. |
| Is the pressure washer available right now? | Pressure Washer 0.529, Paint Sprayer 0.181, Sewing Machine 0.171 | The pressure washer is currently unavailable. | The pressure washer is unavailable right now. |

Each vector describes one tool, but these list questions need a filter over the entire catalogue. Three individually similar records cannot establish that the resulting list is complete, and the wrong set gave the model a reason to guess the Hedge Trimmer's category.

Recognised availability and category lists now use the source fields in Python, without embedding or generation. The single-tool question still retrieved the same three records in the same order and answered correctly. This shortcut recognises specific question forms, so other wording can still fall through to similarity search.

## Extension 5 — Index freshness

The strict validation check rejected `{"available":"true"}` with 400 and an unknown ID with 404. The first experiment updated the in-memory Pressure Washer record to `true`. The GET showed the new value, but the assistant answered “The pressure washer is currently unavailable” before and after the PATCH because the prompt still used text cached at startup.

With the final implementation, the same two calls in one server lifespan went from “The pressure washer is currently unavailable” to “Yes, the pressure washer is available right now.” PATCH replaced only the changed tool's index entry, and prompt construction read the live record. A simulated refresh failure returned 502 and preserved the last successful availability and index entry.

The cosine similarity between the old and new Pressure Washer vectors was **1.000000000000**, and the vectors were exactly equal. Availability lives in the prompt facts and is excluded from the description embedding, so changing availability alone needs fresh prompt data. Rewriting a description changes the embedded text, and a newly donated tool needs its first index entry.
