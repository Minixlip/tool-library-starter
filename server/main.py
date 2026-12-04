import asyncio
import sys
from contextlib import asynccontextmanager
from datetime import date

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from data.loans import loans
from data.members import members
from data.tools import tools
from llm import send_message, stream_message
from llm_errors import MalformedReplyError, ask_http_error
from retrieval import build_store

load_dotenv()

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


@app.get("/api/tools/{id}")
def get_tool_by_id(id: int) -> ToolResponse:
    tool = next((t for t in tools if t["id"] == id), None)
    if tool is None:
        raise HTTPException(status_code=404, detail="Tool not found")
    return {"tool": tool}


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


SYSTEM_PROMPT = (
    "You are the Neighbourhood Tool Library's assistant. Be friendly and concise. "
    "You can explain which kinds of tools suit a project. You have no access to the "
    "library's catalogue, loan records or policies. For questions about this library's "
    "stock, availability, loan lengths, dates, prices or rules, explicitly say you cannot "
    "check that detail and suggest contacting the library. Give no guesses, typical values "
    "or ranges in these answers. For example, for 'How long can I borrow a sander?' say "
    "'I can't verify the sander's loan period. Please check with the library for its current "
    "borrowing terms.' Gently redirect unrelated questions."
)
ASK_TIMEOUT_SECONDS = 20
ASK_TEMPERATURE = 0.4
ASK_TOP_P = 0.9


@app.post("/api/ask")
async def ask(body: AskRequest) -> AskResponse:
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Please enter a question.")
    if len(body.question) > 500:
        raise HTTPException(status_code=400, detail="Keep your question to 500 characters or fewer.")

    try:
        # Moderate temperature and top-p allow friendly phrasing while limiting unlikely wording.
        reply = await asyncio.wait_for(
            send_message(
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": question}],
                temperature=ASK_TEMPERATURE,
                top_p=ASK_TOP_P,
            ),
            timeout=ASK_TIMEOUT_SECONDS,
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
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": question}],
        temperature=ASK_TEMPERATURE,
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
