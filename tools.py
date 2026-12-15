from typing import Annotated

from langchain.tools import tool
from pydantic import Field


SCHEDULE = {
    "python": "Monday and Wednesday, 7–9 PM",
    "langchain": "Saturday, 3–6 PM",
}

GLOSSARY = {
    "agent": "An AI model that can use tools in a loop to complete a task.",
    "tool": "A function an AI model can call to look up information or do work.",
    "model": "An AI system that generates responses from its inputs.",
    "memory": "Conversation state an agent uses to recall earlier messages.",
}


@tool
def course_schedule(course: str) -> str:
    """Look up the class timing for a course such as Python or LangChain."""
    return SCHEDULE.get(course.strip().casefold(), "Course not found in the timetable.")


@tool
def define_term(term: str) -> str:
    """Look up a beginner-friendly definition of an AI term in the glossary."""
    return GLOSSARY.get(term.strip().casefold(), "Term not found in the glossary.")


@tool
def study_hours(
    topics: Annotated[int, Field(ge=0)],
    hours_per_topic: Annotated[float, Field(ge=0, allow_inf_nan=False)],
) -> str:
    """Calculate total study time from a topic count and hours per topic."""
    return f"{topics * hours_per_topic:.12g} hours in total"
