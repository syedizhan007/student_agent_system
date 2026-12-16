from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from study_service import StudyError, StudyRequest, respond


app = FastAPI(title="Student Helper Agent", docs_url=None, redoc_url=None)


@app.post("/api/chat")
def chat(request: StudyRequest):
    try:
        reply = respond(request)
    except StudyError as error:
        raise HTTPException(error.status, str(error)) from None
    return {"reply": reply} if isinstance(reply, str) else {"plan": reply.model_dump()}


app.mount("/", StaticFiles(directory=Path(__file__).with_name("public"), html=True), name="web")
