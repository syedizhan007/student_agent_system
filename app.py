import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from study_service import ReplySnapshot, StudyError, StudyRequest, respond, stream_response


app = FastAPI(title="Student Helper Agent", docs_url=None, redoc_url=None)


@app.post("/api/chat")
def chat(request: StudyRequest):
    try:
        reply = respond(request)
    except StudyError as error:
        raise HTTPException(error.status, str(error)) from None
    return {"reply": reply} if isinstance(reply, str) else {"plan": reply.model_dump()}


@app.post("/api/chat/stream")
def chat_stream(request: StudyRequest):
    def events():
        try:
            for output in stream_response(request):
                if isinstance(output, str):
                    event = {"delta": output}
                elif isinstance(output, ReplySnapshot):
                    event = {"reply": output.text}
                else:
                    event = {"plan": output.model_dump()}
                yield json.dumps(event) + "\n"
        except StudyError as error:
            yield json.dumps({"error": str(error)}) + "\n"
        else:
            yield '{"done":true}\n'

    return StreamingResponse(events(), media_type="application/x-ndjson", headers={"Cache-Control": "no-store"})


public_dir = Path(__file__).with_name("public")
# Vercel serves public/ from its CDN and omits it from the Python bundle.
if public_dir.is_dir():
    app.mount("/", StaticFiles(directory=public_dir, html=True), name="web")
