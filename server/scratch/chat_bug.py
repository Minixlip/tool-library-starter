"""Reproduce and measure context growth in a Tool Library conversation."""

import asyncio
import json
import math
import sys

from dotenv import load_dotenv

from data.tools import tools
from llm import send_message

CONTEXT_BUDGET_TOKENS = 4000
CATALOGUE_JSON = json.dumps(tools)
SYSTEM_PROMPT = (
    "You help Neighbourhood Tool Library members. Use the catalogue you are given "
    "to answer. Keep answers to one or two sentences."
)
QUESTIONS = [
    "What's the loan period on power tools?",
    "And hand tools?",
    "Do you have anything in the garden category?",
    "How many tools are in the catalogue in total?",
    "Is the angle grinder available right now?",
    "What about the rototiller?",
]


def estimate_tokens(system, messages):
    # A rough English-text estimate, without provider-specific message overhead.
    characters = len(system) + sum(len(message["content"] or "") for message in messages)
    return math.ceil(characters / 4)


def build_messages(history, new_question):
    catalogue_message = {"role": "user", "content": f"[CURRENT CATALOGUE]\n{CATALOGUE_JSON}"}
    return [catalogue_message, *history, {"role": "user", "content": new_question}]


async def chat(history, new_question, turn):
    messages = build_messages(history, new_question)
    estimated_tokens = estimate_tokens(SYSTEM_PROMPT, messages)
    print(f"turn {turn} | messages: {len(messages)} | estimated input tokens: {estimated_tokens}")

    if estimated_tokens > CONTEXT_BUDGET_TOKENS:
        raise RuntimeError(
            f"Context budget exceeded: about {estimated_tokens} tokens (budget {CONTEXT_BUDGET_TOKENS})"
        )

    reply = await send_message(system=SYSTEM_PROMPT, messages=messages, temperature=0.3)
    print(f"  assistant: {reply['content']}\n")
    return [*history, messages[-1], {"role": "assistant", "content": reply["content"]}]


async def main():
    load_dotenv()
    history = []
    for turn, question in enumerate(QUESTIONS, start=1):
        history = await chat(history, question, turn)
    print("Conversation finished.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as err:
        print(f"\nStopped: {err}", file=sys.stderr)
        sys.exit(1)
