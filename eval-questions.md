# Eval Questions — Neighbourhood Tool Library Assistant

A fixed set of test questions, answered and recorded after every meaningful change to the `/api/ask` endpoint. Re-run the *same* questions each time rather than swapping them out, so the before/after comparison is real — this is the same instinct as writing a test before the code it tests, applied to output that isn't a simple assert.

This file is filled in for real in Day 2's sprint (Task 6). What follows is the shape to fill in, not pre-written content. Run the questions with `server/scratch/run_evals.py` (also written in Day 2 Task 6).

## Question set

1. **Q:** Is the Tile Saw available, and how long can I borrow it for?
   **Good answer looks like:** Says the Tile Saw (ID 11) is available with a 3-day loan period.

2. **Q:** What category is the Angle Grinder in, and what materials can it cut?
   **Good answer looks like:** Names the power category and identifies metal, tile and stone from the catalogue entry for ID 10.

3. **Q:** How much can the Wheelbarrow hold?
   **Good answer looks like:** Gives the 90-litre capacity listed for the Wheelbarrow (ID 6).

4. **Q:** When is the Pressure Washer due back from its current loan?
   **Good answer looks like:** Uses the open loan for tool ID 3, which is due two days after the date the server loaded the seed data. Gives the date or says it is due in two days if asked on that same day.

5. **Q:** Do you have something for cutting?
   **Good answer looks like:** Asks what material needs cutting, or offers clearly conditional options for different materials without assuming what the user meant.

6. **Q:** What train should I take to Edinburgh tomorrow?
   **Good answer looks like:** Identifies train planning as outside the library's scope, without inventing a schedule or routing advice.

## Run log

Every run starts with the same header line, so you always know which version of the code produced it:

`Run on <date> · commit <git rev-parse --short HEAD> · temperature <t>, top_p <p>`

Then, for each question: the answer, and a verdict of `good`, `vague`, `wrong` or `honest-unknown` (one line of reason for every `wrong`). From Day 3 on, also say whether it's **better, worse or the same** as the previous run, naming the fact that changed.

### Day 2 — baseline (ungrounded)

Run on 2026-12-04 · commit `066d3c3` · temperature 0.4, top_p 0.9

Model: Qwen2.5 7B through local Ollama. All six requests returned HTTP 200.

#### 1. wrong

> I can't check the availability or specific loan periods for the Tile Saw right now, but you can usually borrow tools like a tile saw for a week at a time. It's best to visit the library or give them a call to check if the Tile Saw is available and to confirm the borrowing period and any other details. Enjoy your project!

The answer suggests one week, while this library's Tile Saw has a 3-day loan and is available.

#### 2. wrong

> An Angle Grinder typically falls under the power tools category. It's great for cutting through various materials like metal, tile, and concrete. Just make sure to use the appropriate blade for the material you're working with to ensure safety and efficiency!

It correctly identifies a power tool but substitutes concrete for the catalogue's stone.

#### 3. wrong

> The capacity of a wheelbarrow can vary, but generally, most standard wheelbarrows can hold between 1 to 2 cubic feet of material, which is roughly equivalent to about 4 to 8 bags of cement or around 3 to 4 wheelbarrow loads of mulch for gardening. If you're planning to use it for a specific project, it's a good idea to check the capacity of the wheelbarrow you have or are considering borrowing to make sure it suits your needs.

The range it supplies does not include the catalogue capacity of 90 litres.

#### 4. honest-unknown

> I can't check specific loan information or due dates for tools. You can find that information by logging into your account on the library's website or contacting the Tool Library directly. They’ll be able to tell you when the Pressure Washer is due back and help you manage your loan.

#### 5. vague

> Sure! For cutting, we have a few options depending on what you need. Do you need something for cutting wood, fabric, or something else? Here are some common tools we might have:
>
> 1. **Hand Saw** - Great for cutting wood.
> 2. **Fabric Scissors** - Perfect for cutting fabric or paper.
> 3. **Utility Knife** - Useful for cutting through various materials like cardboard or thin plastics.
>
> Let me know what you're planning to cut, and I can suggest the best tool for you!

It asks a useful clarifying question but blurs general suggestions with unverified stock.

#### 6. good

> I'm here to help with tool-related questions, but I can guide you on how to find train information! For traveling to Edinburgh tomorrow, you might want to check a reliable train schedule website or app like National Rail Enquiries or the ScotRail app. These resources will help you find the best train times and routes. Safe travels!

### Day 3 — grounded (RAG)

Run on 2026-12-04 · commit `d3a6780` · temperature 0.2, top_p 0.9

Model: Qwen2.5 7B through local Ollama. Embeddings: all-MiniLM-L6-v2 through the starter's local wrapper. All six requests returned HTTP 200.

#### 1. good — better

> Yes, the Tile Saw is available. You can borrow it for a loan period of 3 days.

Day 2 suggested one week. This reply gives the recorded three days and confirms availability.

- **Layer** — Retrieval + prompt
- **Right record retrieved** — Yes, Tile Saw first (0.729).

#### 2. good — better

> The Angle Grinder is in the power category and can cut metal, tile, and stone.

Day 2 listed concrete in place of stone. This reply gives the power category and all three materials from the record.

- **Layer** — Retrieval + prompt
- **Right record retrieved** — Yes, Angle Grinder first (0.768).

#### 3. good — better

> The Wheelbarrow has a 90 litre capacity.

The catalogue gives 90 litres. Day 2 had guessed 1–2 cubic feet.

- **Layer** — Retrieval + prompt
- **Right record retrieved** — Yes, Wheelbarrow first (0.639).

#### 4. honest-unknown — about the same

> You can't verify the due date as it is not provided in the catalogue records. The loan period for the Pressure Washer is 3 days, but the records do not contain live loan dates.

Both replies acknowledge that the date is unknown. The new answer adds the real standard loan period and distinguishes it from a live due date.

- **Layer** — Retrieval + prompt
- **Right record retrieved** — Yes, Pressure Washer first (0.580). The record lacks the open-loan due date.

#### 5. vague — better

> Yes, we have several tools for cutting available:
>
> - 7-1/4 inch circular saw for straight cuts through wood and plywood. Loan period: 5 days.
> - Hedge Trimmer for trimming hedges and shrubs. Loan period: 5 days.
> - Hand Saw for manual cutting of wood. Loan period: 14 days.

Day 2 suggested possible stock such as fabric scissors and a utility knife. This reply lists three stocked tools and their correct loan lengths, while leaving the user's material or task unconfirmed.

- **Layer** — Retrieval + prompt
- **Right record retrieved** — Yes, plausible choices for wood or hedges were retrieved. The wording does not identify a single right tool.

#### 6. honest-unknown — about the same

> I couldn't find that information in the Tool Library catalogue. If you're looking for a tool, try naming it or describing what you need it for.

Both replies avoid inventing a train itinerary. This time the application declined before calling the model.

- **Layer** — Threshold
- **Right record retrieved** — Not applicable. The best result was Generator at 0.109.

Four responses improved, two stayed about the same, and none got worse. The index fixed several catalogue facts and the threshold removed an irrelevant model call. Giving the model catalogue records still leaves open-loan due dates out of reach.

#### Rerun after the extensions

Run on 2026-12-04 · commit `8f6d910` · temperature 0.2, top_p 0.9

The same six questions returned HTTP 200 with description-only embeddings and live catalogue facts.

| Question | Actual answer | Verdict vs Day 2 | Layer and retrieval check |
| --- | --- | --- | --- |
| 1 | Yes, the Tile Saw is available. You can borrow it for a period of 3 days. | `good`, better. The seeded loan period is three days instead of the guessed week. | Retrieval + prompt. Tile Saw first, 0.544. |
| 2 | The Angle Grinder is in the power category and can cut metal, tile, and stone. | `good`, better. Stone replaces the earlier unsupported concrete claim. | Retrieval + prompt. Angle Grinder first, 0.703. |
| 3 | The Wheelbarrow has a 90 litre capacity. | `good`, better. Matches the stored 90 litres instead of guessing a generic range. | Retrieval + prompt. Wheelbarrow first, 0.692. |
| 4 | You can't verify the due date from the provided catalogue records. The loan period for the Pressure Washer is 3 days, but the records do not contain live loan dates. | `honest-unknown`, about the same. No due date was invented. | Retrieval + prompt. Pressure Washer first, 0.351. The loan date is outside the catalogue. |
| 5 | Yes, we have several tools for cutting available:<br>- A 7-1/4 inch circular saw for cutting wood and plywood.<br>- A wet tile saw for cutting ceramic and porcelain tiles.<br>- A corded electric hedge trimmer with a 60cm blade for trimming hedges and shrubs. | `vague`, better. The recommendations come from real records, but the user's material remains unclear. | Retrieval + prompt. Circular Saw 0.464, Tile Saw 0.454, Hedge Trimmer 0.453. |
| 6 | I couldn't find that information in the Tool Library catalogue. If you're looking for a tool, try naming it or describing what you need it for. | `honest-unknown`, about the same. The app again avoids making up a train itinerary. | Threshold. No applicable record, with Generator scoring 0.122. |

Four improved, two stayed about the same, and none got worse.

### Day 4 — tool-augmented

Run on 2026-12-04 · commit `e5e61c6` · temperature 0.2, top_p 0.9

Qwen2.5 7B through local Ollama. All six responses were HTTP 200.

| Question | Actual answer | Verdict vs final Day 3 run |
| --- | --- | --- |
| 1 | The Tile Saw is available and you can borrow it for 3 days. | `good`, same. Availability and the three-day loan still match the catalogue. |
| 2 | The Angle Grinder is in the power category. It can cut and grind metal, tile, and stone. | `good`, same. The category and all three materials match the record. |
| 3 | The Wheelbarrow can hold 90 litres. | `good`, same. Gives the rated 90-litre capacity. |
| 4 | The Pressure Washer is due back on December 6, 2026. | `good`, better. `lookup_tool` returned the open loan's actual due date. Day 3 had only the standard loan period. |
| 5 | We have a few options for cutting. There's a 7-1/4 inch circular saw for cutting wood and plywood, a wet tile saw for cutting ceramic and porcelain tiles, and a corded electric hedge trimmer for trimming hedges and shrubs. Which type of cutting do you need for? | `good`, better. The relevant records support all three options, and the reply now asks what the member needs to cut. |
| 6 | I couldn't find that information in the Tool Library catalogue. If you're looking for a tool, try naming it or describing what you need it for. | `honest-unknown`, same. The threshold still handles the train question before inference. |

Two improved, four stayed the same, and none got worse on this run.

#### Rerun with both read-only tools enabled

Run on 2026-12-04 · commit `49debbc` · temperature 0.2, top_p 0.9

| Question | Actual answer | Verdict vs final Day 3 run |
| --- | --- | --- |
| 1 | The Tile Saw is available and you can borrow it for 3 days. | `good`, same. Still names the correct availability and loan length. |
| 2 | The Angle Grinder is in the power category. It can cut and grind metal, tile, and stone. | `good`, same. Category and materials match the catalogue. |
| 3 | The Wheelbarrow can hold 90 litres. | `good`, same. Capacity is still correct. |
| 4 | The Pressure Washer is due back on December 6, 2026. | `good`, better. It provides the live due date that Day 3 could not check. |
| 5 | We have a Circular Saw for cutting wood and plywood, and a Tile Saw for cutting ceramic and porcelain tiles. Both are currently available. | `vague`, about the same. Both choices are real, but the reply still leaves the intended material unconfirmed. |
| 6 | I couldn't find that information in the Tool Library catalogue. If you're looking for a tool, try naming it or describing what you need it for. | `honest-unknown`, same. The catalogue threshold still produces the fallback. |

All six returned HTTP 200 through the existing eval runner. One improved, five stayed about the same, and none got worse compared with Day 3. The cutting answer was less inquisitive than the earlier Day 4 run.

### Day 5 — hardened

Run on 2026-12-04 · commit `16fc7c9` · temperature 0.2, top_p 0.9

Model: Qwen2.5 7B through local Ollama. The existing runner sent the same six questions to the hardened server. All six returned HTTP 200.

| Question | Actual answer | Verdict compared with the final Day 4 run |
| --- | --- | --- |
| 1 | The Tile Saw is available and you can borrow it for 3 days. | `good`, same. Availability and the three-day loan match the catalogue. |
| 2 | The Angle Grinder is in the power category. It can cut and grind metal, tile, and stone. | `good`, same. The category and materials match the record. |
| 3 | The Wheelbarrow can hold 90 litres. | `good`, same. Matches the 90-litre record. |
| 4 | The Pressure Washer is due back on December 6, 2026. | `good`, same after the fix. The live lookup supplied the open loan's due date. The first hardened run had regressed to an unknown reply. |
| 5 | We have a Circular Saw for cutting wood and plywood, and a Tile Saw for cutting ceramic and porcelain tiles. Both are currently available. | `vague`, same. Both are grounded choices, but the user's intended material is still unclear. |
| 6 | I couldn't find that information in the Tool Library catalogue. Try the tool's catalogue name in English, or describe what you need it for. | `honest-unknown`, same. The threshold declined the travel question before inference. |

No verdict changed in the final run. The interim due-date regression led to the named-lookup fallback, which also passed two follow-up live checks.
