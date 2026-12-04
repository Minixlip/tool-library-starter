"""Run the eight sprint examples through the structured classifier."""

import asyncio

from dotenv import load_dotenv

from classify_request import classify_request

REQUESTS = [
    "Do I need to renew my membership before I can borrow anything else?",
    "The pressure washer I borrowed is leaking petrol and smells like it might be a fire hazard. What should I do?",
    "I'll be returning the circular saw tomorrow morning when the library opens.",
    "Are you open on bank holidays?",
    "I noticed the tile saw blade is cracked. I don't think I caused it, but wanted to flag it before returning.",
    "Can I reserve the rototiller for next month? No rush, just planning ahead.",
    "How much does an annual membership cost, and is there a discount for students?",
    "I need a ladder urgently. A tree branch fell on my roof and I need to inspect the damage today.",
]


async def main():
    load_dotenv()
    for request in REQUESTS:
        try:
            print(await classify_request(request), "<-", request)
        except Exception as err:
            print(f"FAILED ({type(err).__name__}): {err} <- {request}")


if __name__ == "__main__":
    asyncio.run(main())
