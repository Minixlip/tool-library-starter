import json
import xml.etree.ElementTree as ET
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from llm import LLMAPIError
from llm_errors import MalformedReplyError
from lookup_tool import lookup_tool
from main import app, grounded_prompt, named_due_lookup, tool_exchange


def example_call(name, arguments, call_id="call_test"):
    return {"id": call_id, "function": {"name": name, "arguments": arguments}}


def test_catalogue_text_stays_inside_one_record():
    tool = {
        "id": 3,
        "name": "Hose & Reel",
        "category": "garden",
        "description": "The manual uses <parts> and </records> as literal examples.",
        "loan_period_days": 3,
        "available": True,
    }
    with patch("main.find_tool", return_value=tool):
        prompt = grounded_prompt([{"tool": tool}])

    records = ET.fromstring(prompt[prompt.index("<records>"):])
    assert len(records) == 1
    assert records[0].attrib == {"id": "3"}
    assert tool["description"] in records[0].text
    assert "Hose & Reel" in records[0].text


def test_only_declared_tool_executes_and_public_fields_are_returned():
    messages, name = tool_exchange(example_call("lookup_tool", '{"id": 3}'))
    assert name == "lookup_tool"
    assert messages[1]["tool_call_id"] == "call_test"
    assert set(json.loads(messages[1]["content"])) == {
        "id", "name", "available", "loan_period_days", "due_back"
    }


@pytest.mark.parametrize("arguments", ['{"id": "3"}', '{"id": true}', '{"id": 3, "extra": 1}', '{}', '[]'])
def test_lookup_rejects_invalid_arguments_without_echoing_them(arguments):
    messages, name = tool_exchange(example_call("lookup_tool", arguments))
    assert name is None
    assert messages[0]["tool_calls"][0]["function"]["arguments"] == "{}"
    assert "error" in json.loads(messages[1]["content"])


def test_unknown_tool_does_not_run_the_lookup():
    with patch("main.lookup_tool") as lookup:
        messages, name = tool_exchange(example_call("unknown_test_tool", '{"id": 3}'))
        lookup.assert_not_called()
    assert name is None
    assert messages[0]["tool_calls"][0]["function"]["name"] == "unsupported_tool"
    assert "error" in json.loads(messages[1]["content"])


def test_invalid_call_id_is_rejected():
    with pytest.raises(MalformedReplyError):
        tool_exchange(example_call("lookup_tool", '{"id": 3}', call_id=""))


def test_unknown_catalogue_id_returns_an_error():
    assert "error" in lookup_tool(999)


def test_overdue_tool_exposes_only_public_loan_fields():
    messages, name = tool_exchange(example_call("list_overdue_loans", "{}"))
    assert name == "list_overdue_loans"
    loans = json.loads(messages[1]["content"])
    assert any(loan["tool_name"] == "Socket Set" for loan in loans)
    assert all(set(loan) == {"tool_id", "tool_name", "due_date"} for loan in loans)


def test_overdue_tool_rejects_extra_arguments():
    with patch("main.list_overdue_loans") as overdue:
        messages, name = tool_exchange(example_call("list_overdue_loans", '{"limit": 1}'))
        overdue.assert_not_called()
    assert name is None
    assert "error" in json.loads(messages[1]["content"])


def test_ask_executes_only_the_first_tool_and_streams_without_tools():
    calls = [
        example_call("lookup_tool", '{"id": 3}'),
        example_call("list_overdue_loans", "{}", call_id="call_second"),
    ]
    observed = {}

    async def final_answer(**kwargs):
        observed.update(kwargs)
        yield "This answer used one lookup."

    with (
        TestClient(app) as client,
        patch("main.send_message", new=AsyncMock(return_value={"tool_calls": calls})),
        patch("main.stream_message", final_answer),
        patch("main.list_overdue_loans") as overdue,
    ):
        response = client.post("/api/ask", json={"question": "When is the pressure washer due back?"})
        overdue.assert_not_called()

    assert response.status_code == 200
    assert response.headers["X-Tool-Used"] == "lookup_tool"
    assert "tools" not in observed
    assert [message["role"] for message in observed["messages"]] == ["user", "assistant", "tool"]
    assert len(observed["messages"][1]["tool_calls"]) == 1


def test_chat_logs_metadata_without_questions_or_provider_bodies(capsys):
    synthetic_contact = "capstone-check@example.invalid"
    failure = LLMAPIError(f"LLM API error 429: {synthetic_contact}")
    matches = [{"tool": {"id": 3}, "score": 0.9}]

    with (
        TestClient(app) as client,
        patch("main.retrieve", return_value=matches),
        patch("main.send_message", new=AsyncMock(side_effect=failure)),
    ):
        response = client.post("/api/ask", json={"question": f"Could I check the drill? {synthetic_contact}"})

    captured = capsys.readouterr()
    assert response.status_code == 503
    assert synthetic_contact not in response.text + captured.out + captured.err
    assert "Retrieval: #3 0.900" in captured.out
    assert "provider HTTP 429" in captured.err


def test_rejected_tool_arguments_are_not_logged(capsys):
    synthetic_contact = "capstone-check@example.invalid"
    _, tool_used = tool_exchange(
        example_call("lookup_tool", json.dumps({"id": 3, "note": synthetic_contact}))
    )
    assert tool_used is None
    captured = capsys.readouterr()
    assert "Tool call: lookup_tool (rejected)" in captured.out
    assert synthetic_contact not in captured.out + captured.err


def test_named_due_date_falls_back_to_one_live_lookup_if_model_does_not_request_it():
    matches = [{"tool": {"id": 3, "name": "Pressure Washer"}, "score": 0.9}]
    expected_date = lookup_tool(3)["due_back"]

    async def stream_due_date(**kwargs):
        result = json.loads(kwargs["messages"][-1]["content"])
        assert result["id"] == 3
        yield result["due_back"]

    with (
        TestClient(app) as client,
        patch("main.retrieve", return_value=matches),
        patch("main.send_message", new=AsyncMock(return_value={"content": "I don't know."})),
        patch("main.stream_message", stream_due_date),
    ):
        response = client.post("/api/ask", json={"question": "When is the Pressure Washer due back?"})

    assert response.headers["X-Tool-Used"] == "lookup_tool"
    assert response.text == expected_date


@pytest.mark.parametrize("question", [
    "How long can I borrow the Pressure Washer?",
    "When is it due back?",
    "When are the Pressure Washer and Rototiller due back?",
])
def test_named_due_lookup_requires_one_explicit_tool_and_due_date_intent(question):
    matches = [
        {"tool": {"id": 3, "name": "Pressure Washer"}},
        {"tool": {"id": 15, "name": "Rototiller"}},
    ]
    assert named_due_lookup(question, matches) is None
