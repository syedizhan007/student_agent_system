import streamlit as st

from planner import StudyPlan
from study_service import Message, ReplySnapshot, StudyError, StudyRequest, stream_response


PROMPTS = {
    "Class schedule": "When is the LangChain class?",
    "AI glossary": "What does agent mean in AI?",
    "Study time": "How long will five topics take at 1.5 hours each?",
}

st.set_page_config(page_title="Student Helper Agent", page_icon="📚", layout="centered")
st.session_state.setdefault("chats", {"Assistant": [], "Study planner": []})

with st.sidebar:
    st.subheader("Student Helper Agent")
    workspace = st.radio("Workspace", ["Assistant", "Study planner"])
    if st.button("New conversation", width="stretch"):
        st.session_state.chats[workspace].clear()
    st.divider()
    st.caption("Powered by Gemini and LangChain")
    st.link_button("View source on GitHub", "https://github.com/syedizhan007/student_agent_system")

st.html("""
<style>
.study-hero {background:#173b32;color:#f8faf6;border-radius:20px;padding:2.25rem;
             margin:0 0 1.4rem;border:1px solid #2b5147;}
.study-hero h1 {color:#fff;margin:0 0 .5rem;padding:0;font-size:clamp(2rem,6vw,3rem);}
.study-hero p {color:#d9e7df;margin:0;font-size:1.05rem;max-width:37rem;}
@media(max-width:500px){.study-hero{padding:1.35rem;}}
</style>
""")

is_planner = workspace == "Study planner"
heading = "Plan your study time" if is_planner else "Student Helper Agent"
description = (
    "Turn a list of topics and an estimate into an ordered study plan."
    if is_planner else "Check class times, look up AI terms, or estimate how long your study session will take."
)
st.html(f'<section class="study-hero"><h1>{heading}</h1><p>{description}</p></section>')


def render_reply(reply: str | StudyPlan) -> None:
    if isinstance(reply, str):
        st.text(reply)
        return
    with st.container(border=True):
        st.subheader("Your study plan")
        topic_count, time_per_topic, total_time = st.columns(3)
        topic_count.metric("Topics", len(reply.topics))
        time_per_topic.metric("Hours per topic", f"{reply.hours_per_topic:g}")
        total_time.metric("Total hours", f"{reply.total_hours:g}")
        for index, topic in enumerate(reply.topics, 1):
            st.text(f"{index}. {topic}")
        st.caption("Study tip")
        st.text(reply.tip)


turns = st.session_state.chats[workspace]
suggestion = None
if not turns:
    suggestions = {"Try a sample plan": "Plan models, tools, and memory at one hour each."} if is_planner else PROMPTS
    for column, (label, example) in zip(st.columns(len(suggestions)), suggestions.items()):
        if column.button(label, width="stretch"):
            suggestion = example

for question, answer in turns:
    with st.chat_message("user"):
        st.text(question)
    with st.chat_message("assistant"):
        render_reply(answer)

prompt = st.chat_input(
    "What would you like to study?" if is_planner else "Ask about classes, AI terms, or study time",
    key=f"prompt-{workspace}",
    max_chars=4000,
) or suggestion

if prompt and prompt.strip():
    history = []
    for question, answer in turns[-10:]:
        content = answer if isinstance(answer, str) else answer.model_dump_json()
        history.extend([Message(role="user", content=question), Message(role="assistant", content=content[:4000])])

    with st.chat_message("user"):
        st.text(prompt)
    with st.chat_message("assistant"):
        preview = st.empty()
        preview.caption("Preparing your study plan…" if is_planner else "Preparing your reply…")
        try:
            request = StudyRequest(prompt=prompt, mode="plan" if is_planner else "chat", history=history)
            reply = ""
            for output in stream_response(request):
                if isinstance(output, StudyPlan):
                    reply = output
                    break
                reply = output.text if isinstance(output, ReplySnapshot) else reply + output
                preview.text(reply)
        except StudyError as error:
            preview.error(str(error))
        else:
            turns.append((prompt, reply))
            st.rerun()
