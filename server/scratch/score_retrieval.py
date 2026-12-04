"""Score catalogue retrieval against fixed questions and expected tool IDs."""

from main import RELEVANCE_THRESHOLD
from retrieval import build_store, retrieve

TOOL_QUESTIONS = [
    {"question": "What can mend a tear in my jeans?", "expected_id": 12},
    {"question": "Something to dig up my vegetable patch", "expected_id": 15},
    {"question": "I need to get up to the second storey from outside.", "expected_id": 5},
    {"question": "Can I find the wooden beams behind my plasterboard?", "expected_id": 16},
    {"question": "Is the Tile Saw available?", "expected_id": 11},
    {"question": "When is the Pressure Washer due back?", "expected_id": 3},
    {"question": "How much can the Wheelbarrow hold?", "expected_id": 6},
    {"question": "What can I use to clear fallen leaves from a path?", "expected_id": 14},
    {"question": "I need backup electricity when the power goes out.", "expected_id": 18},
    {"question": "How can I attach upholstery to the underside of a chair?", "expected_id": 13},
    {"question": "What is the loan period for the Socket Set?", "expected_id": 9},
    {"question": "How do I make straight cuts in plywood?", "expected_id": 2},
]
OUT_OF_SCOPE_QUESTIONS = [
    "What train should I take to Edinburgh tomorrow?",
    "What is the weather forecast for Bristol tomorrow?",
    "What time do you close on Sundays?",
    "How much does Tool Library membership cost?",
    "Who won the 1966 football World Cup?",
]


def format_matches(matches: list[dict]) -> str:
    return ", ".join(
        f'{entry["tool"]["name"]} (ID {entry["tool"]["id"]}, {entry["score"]:.3f})'
        for entry in matches
    )


def score_retrieval() -> None:
    top_one = top_three = refused = 0
    for item in TOOL_QUESTIONS:
        matches = retrieve(item["question"])
        tool_ids = [entry["tool"]["id"] for entry in matches]
        expected = item["expected_id"]
        top_one += tool_ids[:1] == [expected]
        top_three += expected in tool_ids
        if tool_ids[:1] != [expected]:
            rank = f"rank {tool_ids.index(expected) + 1}" if expected in tool_ids else "outside top 3"
            print(f'{item["question"]} Expected ID {expected} ({rank}): {format_matches(matches)}')

    for question in OUT_OF_SCOPE_QUESTIONS:
        matches = retrieve(question)
        if not matches or matches[0]["score"] < RELEVANCE_THRESHOLD:
            refused += 1
        else:
            print(f"False acceptance: {question} {format_matches(matches)}")

    print(f"Top-1: {top_one}/{len(TOOL_QUESTIONS)}")
    print(f"Top-3: {top_three}/{len(TOOL_QUESTIONS)}")
    print(f"Out-of-scope refused: {refused}/{len(OUT_OF_SCOPE_QUESTIONS)}")


if __name__ == "__main__":
    build_store()
    score_retrieval()
