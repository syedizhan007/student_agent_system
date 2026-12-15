# Student Helper Agent

A Python terminal assistant built with LangChain and Google Gemini. Students can look up class schedules, learn AI terms, estimate study time, and create structured study plans. The agent remembers earlier messages during the current session.

## Run locally

You need Python 3.11 or later, uv, and a Gemini API key.

1. Clone the repository and open its folder.

   ```shell
   git clone https://github.com/syedizhan007/student_agent_system.git
   cd student_agent_system
   ```

2. Create a `.env` file and set `GEMINI_API_KEY` to your key. Set `GEMINI_MODEL` to override the default `gemini-3.5-flash`.
3. Run `uv run main.py`. If uv reports a cache permission error, run `uv --no-cache run main.py`.

## Try it

- `Hi, my name is Ali. When is the LangChain class?`
- `What is an agent?`
- `How long will 5 topics take at 1.5 hours each?`
- `What is my name?`
- `/plan Models, tools, and memory, one hour per topic`
- `exit`

The timetable and glossary in `tools.py` contain sample data. Chat memory lasts for the current run. `/plan` returns ordered topics, hours per topic, calculated total hours, and a study tip.

For temporary Gemini errors, the app retries the primary model and can switch to `gemini-3.5-flash-lite`. Set `GEMINI_FALLBACK_MODEL` in `.env` to choose a different fallback model.

## Contributions

For tool changes, start in `tools.py`. Conversation behavior lives in `agent.py`, and the study plan schema lives in `planner.py`. Test changes in the terminal with `uv run main.py` using the examples above.

- **[syedizhan007](https://github.com/syedizhan007)** provided the project direction and tested the live Gemini workflow.
- **OpenAI Codex** assisted with the implementation, troubleshooting, verification, and documentation.
