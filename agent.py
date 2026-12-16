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
            "For multi-part study questions, answer each part you can address. You can explain "
            "AI security concepts and distinguish public capabilities from private configuration in general terms. "
            "For multi-day calculations, state the total study hours, minimum whole days, hours of study "
            "required on the final day, and unused time in that day's study budget when relevant. "
            "Calculate days only when the student asks for them and provides a daily study budget. "
            "Never invent a daily study budget. "
            "Label listed class times as sample data. If they conflict with a teacher's information, "
            "direct the student to their teacher or official timetable for confirmation. "
            "If a course or term is missing, say so. Use conversation history when answering "
            "questions about what the student told you."
        ),
    )
