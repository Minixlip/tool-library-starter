"""Read public catalogue and loan facts for one tool."""

from datetime import date

from data.loans import loans
from data.tools import tools

LOOKUP_TOOL = {
    "type": "function",
    "function": {
        "name": "lookup_tool",
        "description": "Check a tool's current availability or get the real due-back date for its open loan.",
        "parameters": {
            "type": "object",
            "properties": {"id": {"type": "integer", "description": "The ID in the catalogue record."}},
            "required": ["id"],
            "additionalProperties": False,
        },
    },
}

LIST_OVERDUE_LOANS = {
    "type": "function",
    "function": {
        "name": "list_overdue_loans",
        "description": "List all open overdue loans by public tool ID, tool name and due date.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
}


def lookup_tool(id: object) -> dict:
    if type(id) is not int:
        return {"error": "The tool ID must be an integer."}

    tool = next((entry for entry in tools if entry["id"] == id), None)
    if tool is None:
        return {"error": "The tool was not found."}

    due_back = min(
        (loan["due_date"] for loan in loans if loan["tool_id"] == id and loan["returned_date"] is None),
        default=None,
    )
    return {
        "id": tool["id"],
        "name": tool["name"],
        "available": tool["available"],
        "loan_period_days": tool["loan_period_days"],
        "due_back": due_back,
    }


def open_overdue_loans() -> list[dict]:
    today = date.today().isoformat()
    return [loan for loan in loans if loan["returned_date"] is None and loan["due_date"] < today]


def list_overdue_loans() -> list[dict]:
    names = {tool["id"]: tool["name"] for tool in tools}
    return [
        {"tool_id": loan["tool_id"], "tool_name": names[loan["tool_id"]], "due_date": loan["due_date"]}
        for loan in open_overdue_loans()
        if loan["tool_id"] in names
    ]
