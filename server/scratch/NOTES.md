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

## Task 3 — Structured classification

| Request | Category | Urgency | Next action |
| --- | --- | --- | --- |
| 1. Membership renewal | `membership_question` | `low` | `send_info_packet` |
| 2. Pressure washer leaking petrol | `damage_report` | `high` | `escalate_to_staff` |
| 3. Circular saw return | `return_notice` | `low` | `no_action_needed` |
| 4. Bank holiday hours | `membership_question` | `low` | `send_info_packet` |
| 5. Cracked tile saw blade | `damage_report` | `high` | `escalate_to_staff` |
| 6. Rototiller reservation | `borrow_request` | `low` | `approve_loan` |
| 7. Membership fees | `membership_question` | `low` | `send_info_packet` |
| 8. Urgent ladder request | `borrow_request` | `high` | `escalate_to_staff` |

The schema-first prompt returned eight valid results on the first call. With the prose system prompt, all eight needed a retry. The retry recovered requests 2, 3, and 7. Requests 1, 4, 5, 6, and 8 raised `MalformedReplyError`. Request 2's recovered result passed validation with `schedule_pickup`, which would be a poor choice for a possible fire hazard. The schema-first prompt is active again.

- Request 2 warrants high urgency and staff escalation because leaking petrol is an immediate hazard.
- Request 8 also warrants high urgency and staff escalation because staff should review a same-day request involving roof damage before approving the loan.

## Task 4 — Context growth

Before the fix

| Turn | Messages | Estimated input tokens | Increase |
| ---: | ---: | ---: | ---: |
| 1 | 2 | 930 | — |
| 2 | 5 | 1,836 | 906 |
| 3 | 8 | 2,749 | 913 |
| 4 | 11 | 3,673 | 924 |
| 5 | 14 | 4,583 | 910 |

Each turn added three messages and about 900 estimated input tokens even though the new questions were short. `return [*messages, ...]` in `chat()` stored the catalogue with the conversation, and `return [*history, catalogue_message, ...]` in `build_messages()` appended it again. By turn 5, the repeated copies pushed the estimated input to 4,583 tokens, over the 4,000-token budget.

After the fix

| Turn | Messages | Estimated input tokens | Increase |
| ---: | ---: | ---: | ---: |
| 1 | 2 | 930 | — |
| 2 | 4 | 948 | 18 |
| 3 | 6 | 969 | 21 |
| 4 | 8 | 1,010 | 41 |
| 5 | 10 | 1,032 | 22 |
| 6 | 12 | 1,050 | 18 |

All six turns finished. The request carries one catalogue, and the saved history grows by one question and one answer per turn. The model correctly said the Angle Grinder (ID 10) was available and the Rototiller (ID 15) was unavailable. It still misclassified the Hand Saw and Staple Gun as garden tools, so the context fix leaves catalogue interpretation fallible.

Moving the catalogue into the system prompt would also keep it outside the saved history while sending it once per request. Raising the budget would hide the duplicate copies for a few more turns and leave the growth rate intact.

## Task 5 — HTTP contract

| Request or failure | Status | Response body |
| --- | ---: | --- |
| Drill loan question | 200 | `{"answer":"The borrowing period for tools like a drill can vary. Typically, you might be able to borrow it for up to two weeks, but it's best to check with the library for their specific policy. You can usually find this information on their website or by contacting them directly."}` |
| Missing question | 400 | `{"detail":"Bad request"}` |
| Non-string question | 400 | `{"detail":"Bad request"}` |
| Empty question | 400 | `{"detail":"Please enter a question."}` |
| Question containing only spaces | 400 | `{"detail":"Please enter a question."}` |
| Question with 501 characters | 400 | `{"detail":"Keep your question to 500 characters or fewer."}` |
| Simulated 1 ms timeout | 504 | `{"detail":"The assistant took too long. Please try again."}` |
| Simulated provider 429 | 503 | `{"detail":"The assistant is busy. Please try again shortly."}` |
| Simulated blank model reply | 502 | `{"detail":"The assistant returned no answer. Please try again."}` |
| Unreachable local provider | 502 | `{"detail":"The assistant is temporarily unavailable. Please try again."}` |

These are curl results. The failure simulations ran on a temporary server and left no simulation code in the app. The connection-refused case uses an unused local port because local Ollama accepts any key.

The three successful calls differed in wording, which is fine for conversational answers, but all three suggested two weeks despite the instruction to avoid guesses and the seed catalogue's seven-day drill period, so the baseline should score factual claims and uncertainty instead of matching exact text.

## Task 7 — Streaming

The borrowing question returned HTTP 200 with `text/plain; charset=utf-8`. Unbuffered `curl -N` delivered 142 separate reads, starting about 0.59 seconds into the request and ending at 2.14 seconds. These are observed socket reads, which can group model pieces together. Blank and 501-character questions returned 400 with the same details as the JSON route.

| Simulated failure | HTTP status | What curl received |
| --- | ---: | --- |
| Before the first piece | 502 | `{"detail":"The assistant is temporarily unavailable. Please try again."}` |
| After the third piece | 200 | `One two three.`, followed by a blank line and `The answer was cut off. Please try again.` |

Waiting for the first piece before returning the response lets FastAPI set an error status. Once the 200 headers have been sent, the server can only finish the text with a readable error notice.

## Task 8 — Parameter sweep

Classifier on the ambiguous hedge trimmer swap

| Temperature | Top-p | Most common category | Agreeing runs |
| ---: | ---: | --- | ---: |
| 1.0 | 1.0 | `return_notice` | 5/5 |
| 0.7 | 0.9 | `return_notice` | 5/5 |
| 0.3 | 0.5 | `return_notice` | 5/5 |
| 0.0 | 0.1 | `return_notice` | 5/5 |

Two requests per setting to `/api/ask` with “Do you have something for cutting?”

| Temperature | Top-p | First reply summary | Second reply summary |
| ---: | ---: | --- | --- |
| 0.0 | 0.1 | Suggested scissors, box cutters and utility knives, and asked for the specific task. | Word-for-word identical. |
| 0.3 | 0.9 | Matched the tight pair's reply verbatim. | Suggested scissors, box cutters and pruning shears, and asked what cutting task the user had. |
| 1.0 | 1.0 | Suggested different tools for wood, metal and fabric, including hacksaws and rotary cutters, then asked what material the user was cutting. | Offered scissors, box cutters, pruning shears and handsaws, then asked what sort of cutting the user needed. |

I would keep the classifier at temperature 0.2 and top-p 0.2 because it was repeatable in Task 2 and variation has little value for a fixed label. I would keep `/api/ask` at 0.4 and 0.9 to allow varied phrasing without the larger inventory guesses seen at 1.0 and 1.0. The tightest pair was still readable, but both answers were identical and repeated the same unsupported stock claims. Lower temperature concentrates probability on the leading next tokens, while tighter top-p removes more of the lower-probability tail. A concentrated distribution can make a response repeat consistently even when the underlying claim is wrong.

The sweep applied endpoint settings in a temporary process. The committed endpoint still uses temperature 0.4 and top-p 0.9.

## Task 9 — Loan history summary

| Member ID | Model total | Python total | Model currently out | Python currently out | Tool names returned |
| ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 2 | 2 | 1 | 0 | Cordless Drill, Tile Saw |
| 4 | 2 | 2 | 1 | 1 | Rototiller, Generator |

Python counted the member's loan records and counted only rows with `returned_date is None` as still out. Both responses matched the schema, but the model and its summary incorrectly reported one open loan for member 1.

I would trust the Python counts because they come directly from the loan records, and use the model for wording after providing it with verified totals.

## Task 10 — Context budget worksheet

1. **One catalogue copy.** Turn 1 to turn 2 added `1,836 - 930 = 906` estimated tokens before the fix and `948 - 930 = 18` after it. Both runs produced the same first answer, so the difference `906 - 18 = 888` estimates the extra copy. The catalogue is 3,534 characters and 3,554 with its heading, or about `3,554 ÷ 4 = 888.5` estimated tokens.
2. **Buggy context limits.** The average increase was `(4,583 - 930) ÷ 4 = 913.25` tokens per additional turn. The estimate for turn `n` is `930 + (n - 1) × 913.25`. Applying `1 + floor((limit - 930) ÷ 913.25)` gives **8 turns** at 8,000 tokens, **35** at 32,000, and **140** at 128,000.
3. **Fixed context limit.** The average increase was `(1,050 - 930) ÷ 5 = 24` tokens per additional turn. At 8,000 tokens the estimate is `1 + floor((8,000 - 930) ÷ 24) = 295` turns.
4. **Input cost.** For ten turns, add all ten requests, including the first 930 tokens each time. The growth multipliers from 0 through 9 add to 45. Before the fix: `10 × 930 + 45 × 913.25 = 50,396.25` tokens per conversation, or about **£50.40** for 1,000 conversations at £1 per million tokens. After the fix: `10 × 930 + 45 × 24 = 10,380` tokens per conversation, or **£10.38** for 1,000.
5. **Larger catalogue.** At the current average record size, 2,000 tools would make a single JSON catalogue roughly `3,534 ÷ 18 × 2,000 ÷ 4 ≈ 98,167` estimated input tokens. I would index the catalogue, retrieve just the few tools relevant to each question and send those records with a bounded conversation history. If no records score well enough, the answer should say it couldn't find a match.

These projections use the sprint's four-characters-per-token estimate and hold average turn growth constant. They leave out message framing and output tokens.
