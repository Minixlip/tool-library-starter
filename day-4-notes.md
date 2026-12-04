# Day 4 — Tool Library chat

The Day 3 API returned the Tile Saw with a three-day loan period. Live chat experiments use the local Ollama configuration and the starter's local catalogue index.

## Task 1 — Chat shell

- Before guarding input, an empty submission and a submission with three spaces each added a user and assistant row. FastAPI returned 400 for both, and the assistant rows had no explanation.
- Two quick submissions added separate waiting rows. The second answer, a direct catalogue list, appeared while the first question about cutting tile was still waiting. The rows remained in submission order.
- With the server stopped, the Vite proxy failed the request and only the assistant's label appeared. The guarded shell shows a readable failure in that row, trims and blocks blank input, and blocks another request until the first finishes.
