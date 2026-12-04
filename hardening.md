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

The IDs follow the sprint worksheet's order. Review evidence uses source inspection, parser and dispatcher regressions, real ordinary requests, and controlled failure simulations. Live injection, prompt-extraction attempts, and attack success counts were outside this review. [OWASP GenAI Top 10 reference](https://genai.owasp.org/llm-top-10/)

| ID | Risk | Where | Evidence | Verdict before fixes | Severity |
| --- | --- | --- | --- | --- | --- |
| LLM01 | Prompt Injection | `server/main.py`, `grounded_prompt` and `tool_exchange` | The XML-boundary test passed with literal markup in catalogue text. Typed argument tests rejected invalid values, and the dispatcher rejected an unknown function. Model resistance was unmeasured. | Partial | Medium |
| LLM02 | Sensitive Information Disclosure | `retrieval.py`, `lookup_tool.py`, `main.py` request logs, `llm_errors.py` | Comparing all seeded names and emails with the actual embedding inputs and an assembled prompt found zero matches. The borrower-contact question returned no contact, and the outage response withheld transport details. A synthetic email remained in the raw question log. The separate seeded members and loans routes have no auth. | Partial | High |
| LLM03 | Excessive Agency | `main.py` `TOOL_HANDLERS`, `lookup_tool.py` | The advertised functions were exactly `lookup_tool` and `list_overdue_loans`. Checks confirmed their public field lists, unknown name rejection, and only the first call executing when two were proposed. Final streaming has no tool definitions. | Addressed | |
| LLM04 | Supply Chain | `client/package-lock.json`, `server/requirements.txt`, local model cache | `npm audit` flagged critical `cross-spawn@7.0.6` through ESLint. The production-only audit was clear. The committed lock and 42 exact Python pins are present. `pip-audit --no-deps` found no known issues in those pins. The Ollama model and downloaded embedding artifact were used locally without an independent integrity or provenance review. | Partial | High |
| LLM05 | Data and Model Poisoning | `server/data`, `retrieval.build_store`, `patch_tool_availability` | Enumerated catalogue routes. The sole write accepts only a boolean availability change, so a request cannot replace searchable tool descriptions. Repository and model-cache writers remain trusted, and the development write endpoint has no authentication. | Partial | Medium |
| LLM06 | Unbounded Consumption | `/api/ask`, `llm.py`, React `useChat` | A 24,000-character question was rejected before retrieval, and a second browser send was blocked. Each provider request caps output at 500 tokens, with at most two calls per turn. Inspection found no server-side rate limit. Tests used local Ollama, with no paid-provider spending cap verified. | Partial | Medium |
| LLM07 | Misinformation | `eval-questions.md`, `SYSTEM_PROMPT`, React message list | Earlier evals guessed loan lengths and capacity. The baseline multi-tool reply contradicted itself. The polished rerun confirmed the checked saw and left the other statuses unknown. The UI shows when live data was checked. Free-text replies still need judgement. | Partial | Medium |
| LLM08 | Hidden Context Exposure | `SYSTEM_PROMPT`, `llm._config`, JSON error mapping | Inspected the actual assembled prompt and provider wrapper. Credentials are read from the environment for the provider header. Synthetic provider transport details and an internal failed tool ID stayed out of HTTP error bodies. Prompt disclosure resilience was unmeasured. | Partial | Low |
| LLM09 | Vector and Embedding Weaknesses | `retrieval.build_store`, `refresh_tool`, `RELEVANCE_THRESHOLD` | At 0.25, Leeds weather (0.125) and the Spanish drill question (0.065) were both declined. In an isolated unchanged lifespan a description edit left the vector stale while the prompt read the updated source row. Refreshing that one tool changed its vector. | Partial | Medium |
| LLM10 | Improper Output Handling | `ChatMessages`, `tool_exchange`, `test_chat_tools.py` | Source search found no raw HTML or Markdown renderer. React inserts reply text as text, and the browser hid the stream marker. Tests rejected unknown functions, extra arguments, wrong ID types and invalid call IDs. | Addressed | |

The most urgent verified finding in this Windows checkout was the critical development dependency. Raw question and provider logging was the second fix, given the chance that ordinary members include contact information in a chat. Peer challenge remains open. [Windows command handling advisory](https://github.com/advisories/GHSA-ghv9-86vm-4v8m) · [Windows argument handling advisory](https://github.com/advisories/GHSA-m6qr-m48x-3xhh)

## 3. Fix log

### Fix 1 — Windows development dependency

- Before: `npm explain cross-spawn` identified `7.0.6` through ESLint, and the full `npm audit` reported one critical dependency. The reviewed advisories identify `7.1.0` as patched in the 7.x line.
- Change: a targeted lockfile update moved the compatible transitive version to `7.1.2`. The manifest and the other locked packages stayed the same.
- After: `npm ls cross-spawn --depth 1` showed ESLint using `7.1.2`, and the full `npm audit --json` reported zero vulnerabilities. This closes the reported dependency finding. The downloaded model artifacts still have no independent integrity review.

### Fix 2 — Diagnostic data minimisation

- Before: the chat logged raw questions, tool arguments and provider exception bodies. The pre-fix synthetic-email check confirmed the question reached the retrieval log.
- Change: retrieval logs now contain public numeric tool IDs and similarity scores. Tool logs contain an allowed operation and its outcome. Provider error logs keep the exception type and any HTTP status from the wrapper.
- After: two regression tests verified that the synthetic contact string remained absent from captured logs and responses when supplied in a question, an invalid tool argument and a provider error. Retrieval scores, the rejected lookup event and the provider's 429 status remained available for diagnosis.
- Remaining exposure: the provider still receives the user's question. Public deployment with real member data needs authentication, data access controls and a defined retention policy.

### Fix 3 — Due-date regression from the polish pass

- Before: the first hardened run found the Pressure Washer at 0.351 but returned the catalogue's unknown reply for the fixed due-back question. The model had skipped the live lookup.
- Change: the uncertainty wording follows the live decision. If the model still skips a due-date call and the question names exactly one retrieved tool, the application can request the same validated, read-only lookup itself. The one-call limit and relevance gate still apply.
- Verification: a regression test supplies an uncertain model reply and checks that the live date reaches the stream. Separate cases check that ordinary loan-period questions, unnamed requests and requests about two named tools do not trigger this fallback.

## 4. Production-trust statement

I would trust this assistant for supervised questions about the public tool catalogue, with staff available to confirm stock and loan details. The final eval retained the Tile Saw's three-day loan, the Wheelbarrow's 90-litre capacity, and the Pressure Washer's live due date. It declined the Edinburgh train question. An ambiguous cutting question still returned general options without finding out what the member planned to cut. [Day 5 eval](eval-questions.md#day-5--hardened)

Production use with real records requires authenticated access to member and loan data, limits on request volume and provider spend, a defined retention policy, and review of the model artifacts. Policies, fees and membership decisions should stay with staff. The defensive checks cover record parsing, tool dispatch and private diagnostic data. Live injection and prompt-disclosure resistance remain unmeasured.

Relying on generated code can weaken my ability to trace a request through the app. My Day 1 habit is to write down the expected behaviour before asking for a change, then verify one source record and run the smallest relevant test before trusting the result.

## 5. Demo plan

| Time | What to show | Evidence to point at |
| --- | --- | --- |
| 0:00–0:45 | Start the API and Vite app. | The server logs that it embedded 18 tools before startup completed. |
| 0:45–1:45 | Ask “How much can the Wheelbarrow hold?” | Show the 90-litre answer and retrieval ID 6. Point to the matching seed record. |
| 1:45–2:45 | Ask when the Pressure Washer is due back. | Show the streamed date, “Checked live data”, the tool completion log and the live loan record. |
| 2:45–3:30 | Ask for the Leeds weather, then show a handled failure. | The relevance fallback is plain text. Use the recorded outage or invalid-input example for the error and recovery behaviour. |
| 3:30–4:30 | Show the two security fixes and the due-date regression test. | Point to the before and after npm audit, the metadata-only logging tests, and the fixed eval. |
| 4:30–5:00 | Walk through the PR's production-trust statement. | Discuss ambiguous questions, real member data, and what a peer would have to verify before a public trial. |

Run the API from `server/` with the virtual environment active and `python -m uvicorn main:app --reload`. Run `npm run dev` from `client/`. Keep the PR and the eval log open. The live partner demo and peer review remain open.
