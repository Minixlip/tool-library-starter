"""Compare three system prompts with the same question."""

import asyncio
import sys

from dotenv import load_dotenv

from llm import send_message

QUESTION = "What tools do you have for cutting tile?"
SCOPING_PROMPT = (
    "You are the Neighbourhood Tool Library's assistant. Help neighbours choose and "
    "borrow tools for household projects. Use a friendly, concise tone."
)
HONEST_PROMPT = (
    f"{SCOPING_PROMPT} If you don't have real inventory information for a question, "
    "say so clearly and avoid guessing what the library stocks."
)


async def main():
    load_dotenv()
    for label, system in (
        ("No system prompt", ""),
        ("Scoping prompt", SCOPING_PROMPT),
        ("Scoping plus honesty", HONEST_PROMPT),
    ):
        reply = await send_message(
            system=system,
            messages=[{"role": "user", "content": QUESTION}],
        )
        print(f"{label}:\n{reply['content']}\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as err:
        print(err, file=sys.stderr)
        sys.exit(1)
