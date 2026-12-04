"""Classify incoming messages for Tool Library volunteers."""

import json
import logging
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from llm import send_message
from llm_errors import MalformedReplyError

logger = logging.getLogger(__name__)

SCHEMA_PROMPT = """Return one JSON object with exactly this shape. For each field, choose
one of the allowed strings shown between the pipe symbols:
{
  "category": "borrow_request | return_notice | damage_report | membership_question | other",
  "urgency": "low | medium | high",
  "next_action": "approve_loan | schedule_pickup | escalate_to_staff | send_info_packet | no_action_needed"
}
Return only JSON: no markdown code fences, no commentary, and no extra fields.
Classify the library member's message. Use high urgency and escalate_to_staff for
immediate safety hazards. Treat a request as urgent when it clearly needs prompt
attention, and escalate risky situations for staff review before approving a loan."""

RETRY_PROMPT = (
    "Return only a JSON object with exactly the keys category, urgency, and next_action. "
    "Use one allowed string for each field and omit markdown and commentary. "
    "Categories: borrow_request, return_notice, damage_report, membership_question, other. "
    "Urgencies: low, medium, high. Actions: approve_loan, schedule_pickup, "
    "escalate_to_staff, send_info_packet, no_action_needed."
)


class Classification(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    category: Literal[
        "borrow_request", "return_notice", "damage_report", "membership_question", "other"
    ]
    urgency: Literal["low", "medium", "high"]
    next_action: Literal[
        "approve_loan", "schedule_pickup", "escalate_to_staff",
        "send_info_packet", "no_action_needed"
    ]


def parse_and_check(text: object) -> dict[str, str]:
    if not isinstance(text, str):
        raise TypeError("The classification reply must be JSON text.")
    return Classification.model_validate(json.loads(text)).model_dump()


async def classify_request(message: str) -> dict[str, str]:
    messages = [{"role": "user", "content": message}]
    settings = {"system": SCHEMA_PROMPT, "temperature": 0.2, "top_p": 0.2}
    reply = await send_message(messages=messages, **settings)
    content = reply.get("content")

    try:
        return parse_and_check(content)
    except (json.JSONDecodeError, TypeError, ValidationError):
        logger.warning("Invalid classification reply, retrying once")

    retry_messages = [
        *messages,
        {"role": "assistant", "content": content if isinstance(content, str) else ""},
        {"role": "user", "content": RETRY_PROMPT},
    ]
    reply = await send_message(messages=retry_messages, **settings)
    try:
        return parse_and_check(reply.get("content"))
    except (json.JSONDecodeError, TypeError, ValidationError) as err:
        raise MalformedReplyError("The model returned an invalid classification twice.") from err
