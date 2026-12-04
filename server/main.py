import asyncio
import re
import sys
from contextlib import asynccontextmanager
from datetime import date
from threading import Lock

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, StrictBool

from data.loans import loans
from data.members import members
from data.tools import tools
from llm import send_message, stream_message
from llm_errors import MalformedReplyError, ask_http_error
from retrieval import build_store, refresh_tool, retrieve, tool_to_prompt_text

load_dotenv()

tool_update_lock = Lock()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(build_store)
    yield


app = FastAPI(lifespan=lifespan)


class Tool(BaseModel):
    id: int
    name: str
    category: str
    description: str
    loan_period_days: int
    available: bool


class ToolsResponse(BaseModel):
    tools: list[Tool]


class ToolResponse(BaseModel):
    tool: Tool


class ToolAvailabilityRequest(BaseModel):
    available: StrictBool


class Member(BaseModel):
    id: int
    name: str
    email: str
    joined_date: str


class MembersResponse(BaseModel):
    members: list[Member]


class MemberResponse(BaseModel):
    member: Member


class Loan(BaseModel):
    id: int
    tool_id: int
    member_id: int
    borrowed_date: str
    due_date: str
    returned_date: str | None


class LoansResponse(BaseModel):
    loans: list[Loan]


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


# FastAPI responds 422 to an invalid request (e.g. a non-integer id) by
# default; this API uses 400 Bad Request instead.
@app.exception_handler(RequestValidationError)
def handle_validation_error(request, exc):
    return JSONResponse(status_code=400, content={"detail": "Bad request"})


@app.get("/api/tools")
def get_tools() -> ToolsResponse:
    return {"tools": tools}


def find_tool(id: int) -> dict:
    tool = next((t for t in tools if t["id"] == id), None)
    if tool is None:
        raise HTTPException(status_code=404, detail="Tool not found")
    return tool


@app.get("/api/tools/{id}")
def get_tool_by_id(id: int) -> ToolResponse:
    return {"tool": find_tool(id)}


@app.patch("/api/tools/{id}")
def patch_tool_availability(id: int, body: ToolAvailabilityRequest) -> ToolResponse:
    with tool_update_lock:
        current = find_tool(id)
        updated = {**current, "available": body.available}
        try:
            refresh_tool(updated)
        except Exception as err:
            print(f"Catalogue index update failed: {err!r}", file=sys.stderr)
            raise HTTPException(
                status_code=502, detail="The catalogue index couldn't be updated. Please try again."
            ) from err
        tools[tools.index(current)] = updated
        return ToolResponse(tool=Tool.model_validate(updated))


@app.get("/api/members")
def get_members() -> MembersResponse:
    return {"members": members}


@app.get("/api/members/{id}")
def get_member_by_id(id: int) -> MemberResponse:
    member = next((m for m in members if m["id"] == id), None)
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    return {"member": member}


@app.get("/api/loans")
def get_loans() -> LoansResponse:
    return {"loans": loans}


@app.get("/api/loans/overdue")
def get_overdue_loans() -> LoansResponse:
    today = date.today().isoformat()
    overdue = [loan for loan in loans if loan["returned_date"] is None and loan["due_date"] < today]
    return {"loans": overdue}


STREAM_SYSTEM_PROMPT = (
    "You are the Neighbourhood Tool Library's assistant. Be friendly and concise. "
    "You can explain which kinds of tools suit a project. You have no access to the "
    "library's catalogue, loan records or policies. For questions about this library's "
    "stock, availability, loan lengths, dates, prices or rules, explicitly say you cannot "
    "check that detail and suggest contacting the library. Give no guesses, typical values "
    "or ranges in these answers. For example, for 'How long can I borrow a sander?' say "
    "'I can't verify the sander's loan period. Please check with the library for its current "
    "borrowing terms.' Gently redirect unrelated questions."
)
SYSTEM_PROMPT = (
    "You are the Neighbourhood Tool Library's assistant. Help neighbours choose and "
    "borrow tools in a friendly, concise tone. Answer only with facts from the retrieved "
    "catalogue records below. If they don't contain the detail asked for, say you can't "
    "verify it. A tool's loan period is not a due date. The records contain no live loan "
    "dates. Use exact catalogue names, capacities, categories and loan periods. If an "
    "explicitly named tool is absent, don't claim any other tool is that tool."
)
ASK_TIMEOUT_SECONDS = 20
ASK_TEMPERATURE = 0.2
ASK_TOP_P = 0.9
# Task 5's out-of-scope scores stop at 0.202, and Extension 2 confirms all five
# negative examples still fall below 0.25 when embedding descriptions only.
RELEVANCE_THRESHOLD = 0.25
NO_MATCH_ANSWER = (
    "I couldn't find that information in the Tool Library catalogue. "
    "If you're looking for a tool, try naming it or describing what you need it for."
)


def log_retrieval(question: str, matches: list[dict]) -> None:
    ranked = ", ".join(f'{entry["tool"]["name"]} {entry["score"]:.3f}' for entry in matches)
    print(f"Retrieval {question!r}: {ranked}", flush=True)


def grounded_prompt(matches: list[dict]) -> str:
    records = "\n".join(
        f"- {tool_to_prompt_text(find_tool(entry['tool']['id']))}" for entry in matches
    )
    return f"{SYSTEM_PROMPT}\n\nRetrieved catalogue records:\n{records}"


def catalogue_answer(question: str) -> str | None:
    query = " ".join(question.casefold().rstrip(" ?.!").split())
    if re.fullmatch(r"(?:what|which) tools are (?:currently )?unavailable(?: right now)?", query):
        names = [tool["name"] for tool in tools if not tool["available"]]
        if not names:
            return "All tools in the catalogue are currently marked available."
        return f'Tools marked unavailable: {", ".join(names)}.'

    category_question = re.fullmatch(
        r"(?:what|which) ([a-z]+) tools (?:do you have|are in the catalogue|are there)",
        query,
    )
    if category_question:
        category = category_question[1]
        names = [tool["name"] for tool in tools if tool["category"] == category]
        if names:
            return f'{category.capitalize()} tools in the catalogue: {", ".join(names)}.'

    return None


@app.post("/api/ask")
async def ask(body: AskRequest) -> AskResponse:
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Please enter a question.")
    if len(body.question) > 500:
        raise HTTPException(status_code=400, detail="Keep your question to 500 characters or fewer.")

    try:
        catalogue_reply = catalogue_answer(question)
        if catalogue_reply is not None:
            print(f"Catalogue lookup {question!r}: answered from catalogue data", flush=True)
            return AskResponse(answer=catalogue_reply)

        async with asyncio.timeout(ASK_TIMEOUT_SECONDS):
            matches = await asyncio.to_thread(retrieve, question)
            log_retrieval(question, matches)
            if not matches or matches[0]["score"] < RELEVANCE_THRESHOLD:
                return AskResponse(answer=NO_MATCH_ANSWER)
            # Low temperature keeps attention on the supplied facts.
            reply = await send_message(
                system=grounded_prompt(matches),
                messages=[{"role": "user", "content": question}],
                temperature=ASK_TEMPERATURE,
                top_p=ASK_TOP_P,
            )
        answer = reply.get("content")
        if not isinstance(answer, str) or not answer.strip():
            raise MalformedReplyError("The model returned no answer text.")
        return AskResponse(answer=answer.strip())
    except Exception as err:
        raise ask_http_error(err) from err


@app.post("/api/ask/stream", response_class=StreamingResponse)
async def ask_stream(body: AskRequest) -> StreamingResponse:
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Please enter a question.")
    if len(body.question) > 500:
        raise HTTPException(status_code=400, detail="Keep your question to 500 characters or fewer.")

    tokens = stream_message(
        system=STREAM_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": question}],
        temperature=0.4,
        top_p=ASK_TOP_P,
    )
    try:
        first = await asyncio.wait_for(anext(tokens), timeout=ASK_TIMEOUT_SECONDS)
    except StopAsyncIteration as err:
        raise ask_http_error(MalformedReplyError("The model returned no stream text.")) from err
    except Exception as err:
        await tokens.aclose()
        raise ask_http_error(err) from err

    async def rest():
        try:
            yield first
            async for token in tokens:
                yield token
        except Exception as err:
            print(f"Tool Library stream failed after opening: {err!r}", file=sys.stderr)
            yield "\n\nThe answer was cut off. Please try again."
        finally:
            await tokens.aclose()

    return StreamingResponse(rest(), media_type="text/plain")
