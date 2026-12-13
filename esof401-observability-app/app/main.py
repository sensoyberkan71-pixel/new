import time
from typing import List

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel

from app.logging_config import get_logger

logger = get_logger()
app = FastAPI(title="ESOF401 Notes Service")

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"],
)
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["endpoint"],
)


class NoteCreate(BaseModel):
    title: str
    content: str


class Note(NoteCreate):
    id: int


NOTES_DB: List[Note] = []
NEXT_ID = 1


@app.middleware("http")
async def observe_requests(request: Request, call_next):
    start_time = time.perf_counter()
    endpoint = request.url.path
    try:
        response = await call_next(request)
        status_code = str(response.status_code)
    except Exception as exc:
        status_code = "500"
        logger.error(f"Unhandled error on {endpoint}: {exc}")
        raise
    finally:
        elapsed = time.perf_counter() - start_time
        if endpoint != "/metrics":
            REQUEST_COUNT.labels(request.method, endpoint, status_code).inc()
            REQUEST_DURATION.labels(endpoint).observe(elapsed)
    return response


@app.get("/health")
def health_check():
    logger.info("Health check requested")
    return {"status": "ok"}


@app.get("/notes", response_model=List[Note])
def list_notes():
    logger.info(f"Listing notes, count={len(NOTES_DB)}")
    return NOTES_DB


@app.post("/notes", response_model=Note, status_code=201)
def create_note(note: NoteCreate):
    global NEXT_ID
    if not note.title.strip():
        logger.warning("Attempted to create a note with empty title")
        raise HTTPException(status_code=400, detail="Title cannot be empty")
    if "error" in note.content.lower():
        logger.error("Simulated error triggered by 'error' keyword in note content")
        raise HTTPException(status_code=500, detail="Simulated internal error")

    created = Note(id=NEXT_ID, title=note.title, content=note.content)
    NEXT_ID += 1
    NOTES_DB.append(created)
    logger.info(f"Created note id={created.id}")
    return created


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
