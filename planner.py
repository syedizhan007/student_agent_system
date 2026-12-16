from langchain.agents import create_agent
from langchain.agents.middleware import ModelFallbackMiddleware
from langchain.agents.structured_output import ToolStrategy
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field, computed_field

from guardrails import AGENT_BOUNDARY


class StudyPlan(BaseModel):
    topics: list[str] = Field(min_length=1, description="Topics in study order")
    hours_per_topic: float = Field(gt=0, allow_inf_nan=False)
    tip: str = Field(min_length=1, description="One practical study tip")

    @computed_field
    @property
    def total_hours(self) -> float:
        return len(self.topics) * self.hours_per_topic


def build_planner(model: ChatGoogleGenerativeAI, fallback: ModelFallbackMiddleware | None = None):
    return create_agent(
        model=model,
        middleware=[fallback] if fallback else [],
        response_format=ToolStrategy(StudyPlan),
        system_prompt=(
            AGENT_BOUNDARY + "Create short, beginner-friendly study plans. Use the topics and hours per topic "
            "requested by the student. When time is unspecified, use one hour per topic. "
            "When topics are unspecified, choose a short sequence for the requested subject."
        ),
    )
