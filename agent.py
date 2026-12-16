from langchain.agents import create_agent
from langchain.agents.middleware import ModelFallbackMiddleware
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver

from guardrails import AGENT_BOUNDARY
from tools import course_schedule, define_term, study_hours


def build_agent(
    model: ChatGoogleGenerativeAI,
    fallback: ModelFallbackMiddleware | None = None,
    *,
    use_checkpointer: bool = True,
):
    return create_agent(
        model=model,
        tools=[course_schedule, define_term, study_hours],
        middleware=[fallback] if fallback else [],
        checkpointer=InMemorySaver() if use_checkpointer else None,
        system_prompt=(
            AGENT_BOUNDARY + "Keep replies brief and beginner-friendly. Use plain text. "
            "Use the tools for class timings, glossary definitions, and study-time calculations. "
            "If a course or term is missing, say so. Use conversation history when answering "
            "questions about what the student told you."
        ),
    )
