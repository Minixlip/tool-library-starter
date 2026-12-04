import json
import xml.etree.ElementTree as ET
from unittest.mock import patch

import pytest

from llm_errors import MalformedReplyError
from lookup_tool import lookup_tool
from main import grounded_prompt, tool_exchange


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
