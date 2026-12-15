# Student Helper Agent

A terminal chatbot for class schedules, AI glossary definitions, and study-time calculations. Gemini answers questions, and LangChain connects it to the Python tools.

## Run locally

1. Set `GEMINI_API_KEY` in `.env`. The app defaults to `gemini-3.5-flash`. Set `GEMINI_MODEL` in `.env` to select another Gemini model.
2. Run `uv run main.py` from the project folder. If uv reports a cache permission error, run `uv --no-cache run main.py`.

## Try it

- `Hi, my name is Ali. When is the LangChain class?`
- `What is an agent?`
- `How long will 5 topics take at 1.5 hours each?`
- `What is my name?`
- `/plan Models, tools, and memory, one hour per topic`
- `exit`

The timetable and glossary in `tools.py` contain sample data. Chat memory lasts for the current run. `/plan` returns ordered topics, hours per topic, calculated total hours, and a study tip.

For temporary Gemini errors, the app retries the primary model and can switch to `gemini-3.5-flash-lite`. Set `GEMINI_FALLBACK_MODEL` in `.env` to choose a different fallback model.
