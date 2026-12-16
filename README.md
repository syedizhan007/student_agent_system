# Student Helper Agent

A Python study assistant built with LangChain and Google Gemini. Look up class schedules, learn AI terms, estimate study time, and generate structured study plans. The Streamlit dashboard, web app, and terminal interface use the same tools and planner.

## Run locally

You need uv and a Gemini API key. The project pins Python 3.12 for local development and deployment.

1. Clone the repository and open its folder.

   ```shell
   git clone https://github.com/syedizhan007/student_agent_system.git
   cd student_agent_system
   ```

2. Create a `.env` file and set `GEMINI_API_KEY` to your key. Set `GEMINI_MODEL` to override the default `gemini-3.5-flash`.
3. Run `uv run --extra streamlit streamlit run streamlit_app.py` and open the local address shown in the terminal.

The sidebar switches between Assistant and Study Planner. Each workspace keeps its own chat history during the current browser session.

Assistant replies stream in the Streamlit and web interfaces. Study plans appear after validation. The assistant answers public capability questions and redirects requests for credentials or hidden instructions back to study topics.

Use `uv run main.py` for the terminal interface, or `uv run uvicorn app:app` to run the HTTP web app locally. If uv reports a cache permission error, use `uv --no-cache run` in place of `uv run`.

## Deploy the web app to Vercel

Import this repository in Vercel as a FastAPI project. Set `GEMINI_API_KEY` as a server-side environment variable and deploy. Vercel serves the browser interface from `public/` and requests to `/api/chat` use the shared Python assistant. For hosting the Streamlit dashboard itself, use a Streamlit host and set the same server-side environment variable.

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
