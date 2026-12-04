"""Summarise one member's seeded loans for a Tool Library volunteer."""

import json
import logging
import re

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from data.loans import loans
from data.members import members
from data.tools import tools
from llm import send_message
from llm_errors import MalformedReplyError

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Return only a JSON object with exactly these four fields:
{
  "total_loans": 0,
  "currently_out": 0,
  "tools_borrowed": [],
  "summary": "One sentence a volunteer could read aloud."
}
The numbers above are examples. Set total_loans to the integer count of supplied
loan records and currently_out to the integer count with a null returned_date.
Use each distinct tool_name once in tools_borrowed, as an array of strings.
Write one short sentence about this member's borrowing. Use only supplied data
and do not add markdown code fences, commentary or extra fields."""

RETRY_PROMPT = (
    "Return just the JSON object with both counts as nonnegative integers, "
    "an array of distinct tool names, and a one-sentence summary."
)
TOOL_NAMES = {tool["id"]: tool["name"] for tool in tools}


class LoanSummary(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    total_loans: int = Field(ge=0)
    currently_out: int = Field(ge=0)
    tools_borrowed: list[str]
    summary: str

    @field_validator("tools_borrowed")
    @classmethod
    def check_tool_names(cls, names: list[str]) -> list[str]:
        if any(not name.strip() for name in names) or len(names) != len(set(names)):
            raise ValueError("Tool names must be nonempty and unique.")
        return names

    @field_validator("summary")
    @classmethod
    def check_summary(cls, summary: str) -> str:
        sentence = summary.strip()
        if not sentence.rstrip(".!?") or re.search(r"[.!?]\s+\S", sentence):
            raise ValueError("The summary must contain one sentence.")
        return sentence


async def summarise_loans(member_id: int) -> dict:
    member = next((record for record in members if record["id"] == member_id), None)
    if member is None:
        raise ValueError(f"No library member with ID {member_id}.")

    member_loans = [
        {
            "tool_name": TOOL_NAMES[loan["tool_id"]],
            "borrowed_date": loan["borrowed_date"],
            "due_date": loan["due_date"],
            "returned_date": loan["returned_date"],
        }
        for loan in loans
        if loan["member_id"] == member_id
    ]
    messages = [
        {"role": "user", "content": json.dumps({"member_id": member["id"], "loans": member_loans})}
    ]

    for attempt in range(2):
        reply = await send_message(
            system=SYSTEM_PROMPT, messages=messages, temperature=0.2, top_p=0.2
        )
        content = reply.get("content")
        try:
            return LoanSummary.model_validate_json(content).model_dump()
        except ValidationError as err:
            if attempt:
                raise MalformedReplyError("The model returned an invalid loan summary twice.") from err
            logger.warning("Invalid loan summary, retrying once")
            messages = [
                *messages,
                {"role": "assistant", "content": content if isinstance(content, str) else ""},
                {"role": "user", "content": RETRY_PROMPT},
            ]
