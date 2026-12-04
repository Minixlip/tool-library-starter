"""Repeat classifications and newsletter names at fixed sampling settings."""

import asyncio
import sys

from dotenv import load_dotenv

from llm import send_message

SYSTEM_PROMPT = (
    "Classify this Tool Library member message into exactly one category: "
    "borrow_request, return_notice, or damage_report. Reply with only the category name."
)
TEST_MESSAGES = [
    "Hi, could I borrow the extendable ladder this weekend? I want to clean the gutters.",
    "Bringing the hedge trimmer back early. Could I swap it for the leaf blower?",
]


async def classify(message, *, temperature=0.2, top_p=0.2):
    reply = await send_message(
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": message}],
        temperature=temperature,
        top_p=top_p,
    )
    return reply["content"].strip()


async def suggest_name():
    reply = await send_message(
        system="You help run the Neighbourhood Tool Library.",
        messages=[
            {
                "role": "user",
                "content": "Suggest one name for the Tool Library's newsletter. Reply with only the name.",
            }
        ],
        temperature=0.2,
        top_p=0.2,
    )
    return reply["content"].strip()


async def main():
    load_dotenv()
    for message in TEST_MESSAGES:
        print(f"\n{message}")
        for run in range(1, 11):
            print(f"  run {run}: {await classify(message)}")

    print("\nNewsletter name:")
    for run in range(1, 4):
        print(f"  run {run}: {await suggest_name()}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as err:
        print(err, file=sys.stderr)
        sys.exit(1)
