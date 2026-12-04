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

### Day 4 — tool-augmented

### Day 5 — hardened
