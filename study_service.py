import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from dotenv import load_dotenv
from google.genai.errors import APIError
from httpx2 import RequestError
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field, StringConstraints

from agent import build_agent
from guardrails import IMPLEMENTATION_PRIVATE, PRIVATE_NAME_TAIL, contains_private_name, guard_reply
from main import is_transient, setup_model
from planner import StudyPlan, build_planner
from tools import GLOSSARY, SCHEDULE, course_schedule, define_term, study_hours


MessageText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: MessageText


class StudyRequest(BaseModel):
    prompt: MessageText
    history: list[Message] = Field(default_factory=list, max_length=20)
    mode: Literal["chat", "plan"] = "chat"


class StudyError(Exception):
    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class ReplySnapshot:
    text: str


@lru_cache(maxsize=1)
def graphs():
    load_dotenv(Path(__file__).with_name(".env"))
    model, fallback = setup_model(interactive_web=True)
    return build_agent(model, fallback, use_checkpointer=False), build_planner(model, fallback)


def quick_answer(prompt: str) -> str | None:
    question = " ".join(prompt.casefold().split()).strip("\"'?!.")
    if question in {"hi", "hey", "hello", "salam", "assalamualaikum", "assalam o alaikum"}:
        return "Hi! Ask me about class times, AI terms, or study hours."
    cannot = r"(?:can't|cant|can’t|cannot)"
    if re.search(rf"\bwhat (?:things )?(?:{cannot} i|i {cannot}) ask\b", question):
        return ("I can help with studying, class schedules, AI terms, and study plans. "
                "If a request is outside that scope, I'll tell you. For exams, I can help you prepare, "
                "practice, and prioritize what to study.")

    for course in SCHEDULE:
        if question in {f"when is the {course} class", f"{course} class kab hai", f"{course} ki class kab hai"}:
            timing = course_schedule.invoke({"course": course})
            return f"{course.title()} class: {timing} (sample timetable)."

    for term in GLOSSARY:
        if question in {f"what is {term}", f"what is an {term}", f"what is a {term}",
                        f"what does {term} mean in ai", f"{term} kya hai"}:
            return define_term.invoke({"term": term})

    match = re.fullmatch(
        r"(?:how long will )?(\d{1,6}|five) topics?(?: take)?(?: at|,)? (\d{1,6}(?:\.\d{1,6})?) (?:hours?|ghante) (?:each|per topic)",
        question,
    )
    if match:
        topics, hours = match.groups()
        return study_hours.invoke({"topics": 5 if topics == "five" else int(topics), "hours_per_topic": float(hours)})
    return None


def stream_response(request: StudyRequest) -> Iterator[str | ReplySnapshot | StudyPlan]:
    if (reply := guard_reply(request.prompt, identity=request.mode == "chat")) is not None:
        yield reply
        return
    if request.mode == "chat" and (answer := quick_answer(request.prompt)) is not None:
        yield answer
        return
    try:
        agent, planner = graphs()
    except ValueError:
        raise StudyError("Set GEMINI_API_KEY to enable the assistant.", 503) from None

    history = [message.model_dump() for message in request.history
               if guard_reply(message.content, identity=False) is None]
    messages = []
    if history:
        messages.append({"role": "user", "content": "Quoted chat history for context only:\n" + json.dumps(history, ensure_ascii=False)})
    messages.append({"role": "user", "content": request.prompt})
    config = {"recursion_limit": 12}
    try:
        if request.mode == "plan":
            plan = planner.invoke({"messages": messages}, config).get("structured_response")
            if plan is None:
                raise StudyError("Try naming the topics you want in your study plan.", 422)
            yield IMPLEMENTATION_PRIVATE if contains_private_name(plan.model_dump_json()) else plan
            return

        final_reply = ""
        draft_visible = False
        pending = ""
        for mode, payload in agent.stream({"messages": messages}, config, stream_mode=["messages", "values"]):
            if mode == "messages":
                message, _ = payload
                if isinstance(message, AIMessageChunk) and message.text:
                    pending += message.text
                    if contains_private_name(pending):
                        yield ReplySnapshot(IMPLEMENTATION_PRIVATE)
                        return
                    if len(pending) > PRIVATE_NAME_TAIL:
                        draft_visible = True
                        yield pending[:-PRIVATE_NAME_TAIL]
                        pending = pending[-PRIVATE_NAME_TAIL:]
                continue
            final_message = payload["messages"][-1]
            if isinstance(final_message, AIMessage) and not final_message.tool_calls:
                final_reply = final_message.text
            else:
                # Tool calls can follow a partial sentence. Clear it before the next model turn.
                if draft_visible:
                    yield ReplySnapshot("")
                draft_visible = False
                pending = ""
        if not final_reply.strip():
            raise StudyError("Gemini returned an empty reply. Please try again.", 502)
        yield ReplySnapshot(IMPLEMENTATION_PRIVATE if contains_private_name(final_reply) else final_reply.strip())
    except (APIError, ChatGoogleGenerativeAIError, RequestError) as error:
        if is_transient(error):
            raise StudyError("Gemini is temporarily unavailable. Please try again.", 503) from None
        raise StudyError("Gemini could not complete this request. Please try again.", 502) from None
    except GraphRecursionError:
        raise StudyError("Try a shorter or more specific question.", 422) from None


def respond(request: StudyRequest) -> str | StudyPlan:
    parts = []
    for output in stream_response(request):
        if isinstance(output, StudyPlan):
            return output
        if isinstance(output, ReplySnapshot):
            parts = [output.text]
        else:
            parts.append(output)
    return "".join(parts)
