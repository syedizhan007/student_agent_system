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
from guardrails import IMPLEMENTATION_PRIVATE, contains_private_name, guard_reply
from planner import build_planner


def is_transient(error: Exception) -> bool:
    if isinstance(error, ChatGoogleGenerativeAIError) and error.__cause__ is not None:
        error = error.__cause__
    return isinstance(error, RequestError) or (
        isinstance(error, APIError) and error.code in {408, 500, 502, 503, 504, 529}
    )


def setup_model(*, interactive_web: bool = False):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Set GEMINI_API_KEY in the project's .env file.")

    flash = "gemini-3.5-flash"
    lite = "gemini-3.5-flash-lite"
    model_name = os.getenv("GEMINI_MODEL", lite if interactive_web else flash)
    fallback_name = os.getenv("GEMINI_FALLBACK_MODEL", flash if interactive_web else lite)

    def make_model(name: str, attempts: int):
        thinking = {"thinking_level": "minimal"} if interactive_web and name == lite else {}
        return ChatGoogleGenerativeAI(
            model=name, api_key=api_key, vertexai=False,
            timeout=12 if interactive_web else 30, max_retries=attempts, **thinking,
        )

    model = make_model(model_name, 1 if interactive_web else 2)
    fallback = None
    if fallback_name and fallback_name != model_name:
        backup_model = make_model(fallback_name, 1)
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

        if (reply := guard_reply(prompt, identity=command.casefold() != "/plan")) is not None:
            print(f"\nAgent: {reply}")
            continue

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
                if contains_private_name(plan.model_dump_json()):
                    print(IMPLEMENTATION_PRIVATE)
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
                reply = result["messages"][-1].text
                print(f"\nAgent: {IMPLEMENTATION_PRIVATE if contains_private_name(reply) else reply}")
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
