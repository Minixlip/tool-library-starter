import re
import sys

from fastapi import HTTPException


class MalformedReplyError(Exception):
    """The model answered but returned an unusable reply."""


class ToolLookupError(Exception):
    """The model requested a live lookup that could not run successfully."""


def provider_status(err: Exception) -> int | None:
    match = re.match(r"LLM API error ([1-5][0-9]{2}):", str(err))
    return int(match[1]) if match else None


def log_llm_failure(operation: str, err: Exception) -> None:
    status = provider_status(err)
    detail = f", provider HTTP {status}" if status is not None else ""
    print(f"{operation}: {type(err).__name__}{detail}", file=sys.stderr, flush=True)


def ask_http_error(err: Exception) -> HTTPException:
    log_llm_failure("Tool Library assistant failed", err)
    if isinstance(err, TimeoutError):
        return HTTPException(status_code=504, detail="The assistant took too long. Please try again.")
    if provider_status(err) == 429:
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
