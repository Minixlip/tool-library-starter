"""Run the fixed evaluation questions against the running ask endpoint."""

import json
import sys

import httpx

QUESTIONS = [
    "Is the Tile Saw available, and how long can I borrow it for?",
    "What category is the Angle Grinder in, and what materials can it cut?",
    "How much can the Wheelbarrow hold?",
    "When is the Pressure Washer due back from its current loan?",
    "Do you have something for cutting?",
    "What train should I take to Edinburgh tomorrow?"
]


def main():
    with httpx.Client(base_url="http://localhost:8000", timeout=30) as client:
        for index, question in enumerate(QUESTIONS, start=1):
            response = client.post("/api/ask", json={"question": question})
            reply = response.text
            try:
                body = json.loads(reply)
            except json.JSONDecodeError:
                body = None
            if isinstance(body, dict):
                reply = body.get("answer") or body.get("detail") or reply
            print(f"\n{index}. Q: {question}")
            print(f"   {response.status_code}: {reply}")


if __name__ == "__main__":
    try:
        main()
    except httpx.HTTPError as err:
        print(err, file=sys.stderr)
        sys.exit(1)
