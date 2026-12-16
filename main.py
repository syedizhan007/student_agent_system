import os
from pathlib import Path

from dotenv import load_dotenv
from google.genai.errors import APIError
from httpx2 import RequestError
from langchain.agents.middleware import ModelFallbackMiddleware
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from langgraph.errors import GraphRecursionError

from agent import build_agent
from planner import build_planner


def is_transient(error: Exception) -> bool:
    if isinstance(error, ChatGoogleGenerativeAIError) and error.__cause__ is not None:
        error = error.__cause__
    return isinstance(error, RequestError) or (
        isinstance(error, APIError) and error.code in {408, 500, 502, 503, 504, 529}
    )


def setup_model():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Set GEMINI_API_KEY in the project's .env file.")

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
    fallback_name = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")
    model_options = {"api_key": api_key, "vertexai": False, "timeout": 30}
    model = ChatGoogleGenerativeAI(model=model_name, max_retries=2, **model_options)
    fallback = None
    if fallback_name and fallback_name != model_name:
        backup_model = ChatGoogleGenerativeAI(
            model=fallback_name, max_retries=1, **model_options
        )
        fallback = ModelFallbackMiddleware(backup_model, fallback_on=is_transient)
    return model, fallback


def main() -> None:
    load_dotenv(Path(__file__).with_name(".env"))
    try:
        model, fallback = setup_model()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    agent = build_agent(model, fallback)
    planner = build_planner(model, fallback)
    config = {"configurable": {"thread_id": "student-1"}, "recursion_limit": 12}

    print("Student Helper Agent. Use /plan <request> for a study plan or exit to quit.")
    while True:
        try:
            prompt = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return

        if not prompt:
            continue
        command, _, argument = prompt.partition(" ")
        if prompt.casefold() == "exit":
            print("Goodbye!")
            return

        try:
            if command.casefold() == "/plan":
                if not argument.strip():
                    print("Usage: /plan <what you want to study>")
                    continue
                result = planner.invoke(
                    {"messages": [{"role": "user", "content": argument.strip()}]},
                    config={"recursion_limit": 12},
                )
                plan = result.get("structured_response")
                if plan is None:
                    print("The planner could not generate a study plan. Try naming the topics.")
                    continue
                print("\nStudy plan")
                for number, topic in enumerate(plan.topics, start=1):
                    print(f"{number}. {topic}")
                print(f"Hours per topic: {plan.hours_per_topic:g}")
                print(f"Total hours: {plan.total_hours:g}")
                print(f"Tip: {plan.tip}")
            else:
                result = agent.invoke(
                    {"messages": [{"role": "user", "content": prompt}]}, config
                )
                print(f"\nAgent: {result['messages'][-1].text}")
        except (APIError, ChatGoogleGenerativeAIError, RequestError) as error:
            status = getattr(error.__cause__, "code", None) or getattr(
                error, "code", type(error).__name__
            )
            if is_transient(error):
                print(f"Gemini is temporarily unavailable ({status}). Try again shortly.")
            else:
                print(f"Gemini request failed ({status}). Check your API key, model, or quota.")
        except GraphRecursionError:
            print("The agent could not finish this request. Try a more specific question.")


if __name__ == "__main__":
    main()
