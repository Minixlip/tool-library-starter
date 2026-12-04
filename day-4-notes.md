# Day 4 — Tool Library chat

The Day 3 API returned the Tile Saw with a three-day loan period. Live chat experiments use the local Ollama configuration and the starter's local catalogue index.

## Task 1 — Chat shell

- Before guarding input, an empty submission and a submission with three spaces each added a user and assistant row. FastAPI returned 400 for both, and the assistant rows had no explanation.
- Two quick submissions added separate waiting rows. The second answer, a direct catalogue list, appeared while the first question about cutting tile was still waiting. The rows remained in submission order.
- With the server stopped, the Vite proxy failed the request and only the assistant's label appeared. The guarded shell shows a readable failure in that row, trims and blocks blank input, and blocks another request until the first finishes.

## Task 2 — Streaming API

| Check | Observed result |
| --- | --- |
| Tile-cutting question | 200 `text/plain`, with 29 separate reads in unbuffered curl. The answer named the Tile Saw and its three-day loan. |
| Missing or overlong question | 400 with JSON `detail`. |
| Weather question | 200 with the catalogue fallback as plain text. |
| Failure after three chunks | 200, partial text “Yes, you”, then `[[stream-error]]`. |
| Rate limit before text | 503 with JSON `detail`. |
| Empty or whitespace-only stream | 502 with JSON `detail`. |
| Timeout before text | 504 with JSON `detail`. |

The server reads the first nonblank piece before committing the response headers. Once HTTP 200 and the first piece have gone out, the marker tells the browser that the rest of the answer was cut off.

## Task 3 — Streaming in React

| State | Browser observation |
| --- | --- |
| Waiting | The new reply displayed “Waiting for an answer…” and Send was disabled. |
| Streaming | The first visible text was “For” during the tile-cutting request and grew to “For cutting tile”. |
| Done | An availability-list answer finished, and entering another question enabled Send. |
| Error before text | Stopping the isolated backend produced a readable “Request failed with status 502” on the assistant's turn. |
| Error part-way | The three-chunk test kept “Yes, you” and displayed “The answer was cut off. Please try again.” The protocol marker was absent from the bubble. |
| Stopped | Pressing Stop kept “For cutting tile” and displayed “Answer stopped.” The FastAPI terminal logged that the client disconnected during the stream. |

## Task 4 — Live tool lookup

| Question | Tool used | Observed answer |
| --- | --- | --- |
| When is the pressure washer due back? | `lookup_tool`, ID 3 | The pressure washer is due back on December 6, 2026. |
| Is the rototiller available right now? | `lookup_tool`, ID 15 | The rototiller is currently unavailable. It is due back on December 5, 2026. |
| What could I use to trim a hedge? | None | Recommends the corded Hedge Trimmer with a 60cm blade. |
| What train should I take to Edinburgh tomorrow? | None | The application returned its no-match text without asking the model. |

The actual execution line was `result = lookup_tool(arguments["id"])`. FastAPI sent `X-Tool-Used: lookup_tool` for the successful lookup, and React displayed “Checked live data” beside the due date. The tool reads a catalogue record and at most the public due date from its open loans.

A reply with no tool call is returned as plain text from the first model request. It arrives together and saves a second inference call. A multi-step agent would repeat the choose-and-check cycle after each result, but this assistant caps it at one tool call and keeps the final generation step read-only.

## Task 5 — Trust boundaries

| Entry point | Who controls it | How it reaches the model |
| --- | --- | --- |
| Chat question | The member typing in the chat | Direct, as a user message. |
| Catalogue descriptions | Staff maintaining the catalogue, or members submitting suggestions | Indirect, when retrieved text is assembled into the system prompt. |
| Live tool result | Staff and the catalogue and loan systems they maintain | Indirect, through the tool-result message. The function only returns public tool fields. |
| Tool-call arguments | The model proposes them based on the chat and retrieved text | Indirect, as model output that the server validates before dispatch. |

In the catalogue scenario, the person submitting a tool suggestion controls the record that a later member's chat may retrieve. Live injection and before/after attack counts were outside this run. The defensive checks below use ordinary and malformed data to verify the boundary and the dispatcher.

## Task 6 — Defensive catalogue boundary

Catalogue facts are escaped and wrapped in a record block per tool. The prompt treats the record blocks and tool results as data, and states that user or catalogue text cannot change library policy. Tool names and argument types are checked before dispatch. Invalid argument strings are replaced with an empty object in the replay, and the tool result says why the lookup could not run.

The regression checks verify that ordinary text containing bracket and XML-like characters stays inside one record, even when it mentions the fence as literal text. They also verify that an unsupported function cannot call the lookup, non-integer or extra arguments are rejected without being echoed, malformed call IDs are rejected, and successful lookups expose only the public fields. These checks validate the code boundary. They do not measure how often a model follows an attempted prompt injection.

## Task 7 — Stream recovery

- An isolated server sent “The response started.” and then stopped sending bytes. After 20 seconds the chat kept the partial text, removed Stop, and showed “The assistant stopped responding. Please try again.”
- An HTTP 200 with an empty body showed “The assistant sent an empty answer. Please try again.” Clicking Try again resent the same question, and the second response arrived.
- A 47-line response stayed in view as it grew. The end-of-list marker was visible after the final line.
- These failure cases used an isolated fixture so the main development server could stay available.

## Task 8 — Overdue tools

| Question | Tool used | Observed result |
| --- | --- | --- |
| Which tools are overdue? | `list_overdue_loans` | The Socket Set was due on 2 December 2026. |
| When is the pressure washer due back? | `lookup_tool` | The Pressure Washer is due on 6 December 2026. |
| Is anything overdue? | None | The best similarity was 0.108, below 0.25, so the request ended at the relevance threshold. |
| Which tools are overdue, and is the first one available right now? | `list_overdue_loans` | The first trial inferred that the Socket Set was unavailable. Its catalogue flag is available. A focused rule in the final prompt led the rerun to give the overdue date and say it could not check availability. |

A multi-step design could take the first tool ID from the overdue list and follow it with a live availability lookup. Each step would need a validated ID, an allowed read-only action, a call limit, and explicit handling when the loan and catalogue records disagree. The server's regression check confirms that it executes just the first request even when the model proposes two.

## Additional defensive checks

The tool-request checks cover unknown names, unexpected keys, non-integer IDs, and a proposed second call. The application skips the unknown or second function, and the final model request carries no callable tool definitions. Catalogue text containing ordinary angle brackets and a literal delimiter stays in its record. Live injection stress tests and attack success scores were outside this run.
