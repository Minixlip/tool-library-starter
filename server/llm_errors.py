import sys

from fastapi import HTTPException


class MalformedReplyError(Exception):
    """The model answered but returned an unusable reply."""


class ToolLookupError(Exception):
    """The model requested a live lookup that could not run successfully."""


def ask_http_error(err: Exception) -> HTTPException:
    print(f"Tool Library assistant failed: {err!r}", file=sys.stderr)
    if isinstance(err, TimeoutError):
        return HTTPException(status_code=504, detail="The assistant took too long. Please try again.")
    if str(err).startswith("LLM API error 429:"):
        return HTTPException(status_code=503, detail="The assistant is busy. Please try again shortly.")
    if isinstance(err, ToolLookupError):
        return HTTPException(
            status_code=502, detail="I couldn't check that tool. Try its catalogue name or ask the library."
        )
    if isinstance(err, MalformedReplyError):
        return HTTPException(status_code=502, detail="The assistant returned no answer. Please try again.")
    return HTTPException(
        status_code=502, detail="The assistant is temporarily unavailable. Please try again."
    )
