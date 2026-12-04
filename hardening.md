# Day 5 — Hardening the Tool Library assistant

## Feature map

The React chat sends a question to FastAPI's `POST /api/ask`. The server validates it before retrieval, checks relevance, and hands the model catalogue facts. The model may request one read-only lookup for live loan or availability information. The response uses plain text and can stream when a lookup was used.

This checkout had no earlier `hardening.md`. The review below starts from the Day 4 commits and the preserved Day 2–4 eval runs.

## 1. Polish pass

The baseline was tested on Day 4 commit `042f355` using the same local Qwen2.5 7B and all-MiniLM-L6-v2 configuration. Setup smoke tests returned a 90-litre Wheelbarrow, the Pressure Washer's live due date, and a weather fallback.

| # | Edge case | How tested | Before (observed) | After |
| ---: | --- | --- | --- | --- |
| 1 | Empty or whitespace-only question | curl, both forms | 400 `Please enter a question.` for both. | Still 400. Embedding and model spies confirmed neither runs. |
| 2 | Very long question | curl, 24,000 characters | 400 `Keep your question to 500 characters or fewer.` | Still 400 before embedding or generation. |
| 3 | Missing or non-string question | curl, empty object and numeric field | Both returned 400 `Bad request`. | Still 400 before embedding or generation. |
| 4 | Out of scope | Leeds weather via curl | 200 with the catalogue fallback, with no tool. | Still refused without using the model. The score was 0.125 against a 0.25 threshold. |
| 5 | Spanish | Asked whether a drill was available in Spanish | 200 with the English fallback. Local retrieval did not find a strong match. | The fallback now suggests trying the catalogue name in English. Multilingual retrieval is still limited. |
| 6 | Unknown tool | Called `lookup_tool(999)` | Returned the typed error `The tool was not found.` | The simulated model call for ID 999 produced a friendly 502 before any stream. The reply contained no internal ID. |
| 7 | Several tools | Asked about the drill, saw and ladder together | The live lookup checked the saw. The answer called the drill available, then said it did not know its exact availability. | The rerun correctly named the Circular Saw as available and said it had not checked the drill or ladder. |
| 8 | Provider unavailable | Pointed an isolated local app at a closed port | 502 with a friendly JSON message. Connection details stayed in the server log. Ollama does not use an API key. | The API still returns a friendly 502. The stopped-server browser path now shows the same human-readable wording and offers Try again. |
| 9 | Server stops mid-answer | Browser and Vite proxy with a disposable server that exited after one piece | Partial text stayed visible. The 20-second stall timer showed an error and enabled Send again. | Already sensible. Retained the partial answer, timeout notice and retry. |
| 10 | Overlapping Send | Tried Enter again while the disposable response was streaming | Send was disabled and no second turn appeared. | Already sensible. Send remained disabled, and Enter added no second turn. |

The prompt now uses the catalogue fallback's wording for unknown facts, asks for short, grounded replies, keeps internal IDs out of the chat and distinguishes the single live lookup from unchecked tools. The first six-question polish rerun retained the catalogue facts, the live due date, the cutting suggestions and the out-of-scope refusal. The final run below checks the full polished prompt. The browser's proxy error retained the failed turn, displayed a readable message, and offered Try again.

## 2. OWASP findings

## 3. Fix log

## 4. Production-trust statement

## 5. Demo plan
