from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from dotenv import load_dotenv
from google.genai.errors import APIError
from httpx2 import RequestError
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field, StringConstraints

from agent import build_agent
from main import is_transient, setup_model
from planner import StudyPlan, build_planner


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


@lru_cache(maxsize=1)
def graphs():
    load_dotenv(Path(__file__).with_name(".env"))
    model, fallback = setup_model()
    return build_agent(model, fallback, use_checkpointer=False), build_planner(model, fallback)


def respond(request: StudyRequest) -> str | StudyPlan:
    try:
        agent, planner = graphs()
    except ValueError:
        raise StudyError("Set GEMINI_API_KEY to enable the assistant.", 503) from None

    messages = [message.model_dump() for message in request.history]
    messages.append({"role": "user", "content": request.prompt})
    config = {"recursion_limit": 12}
    try:
        if request.mode == "plan":
            plan = planner.invoke({"messages": messages}, config).get("structured_response")
            if plan is None:
                raise StudyError("Try naming the topics you want in your study plan.", 422)
            return plan

        result = agent.invoke({"messages": messages}, config)
        reply = result["messages"][-1].text
        if not reply.strip():
            raise StudyError("Gemini returned an empty reply. Please try again.", 502)
        return reply
    except (APIError, ChatGoogleGenerativeAIError, RequestError) as error:
        if is_transient(error):
            raise StudyError("Gemini is temporarily unavailable. Please try again.", 503) from None
        raise StudyError("Gemini could not complete this request. Please try again.", 502) from None
    except GraphRecursionError:
        raise StudyError("Try a shorter or more specific question.", 422) from None
