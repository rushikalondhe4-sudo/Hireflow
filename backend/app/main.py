"""Hireflow – Resume Screener and ATS Scorer (FastAPI application)."""
from __future__ import annotations

import os
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Literal, Optional, Union

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import chat, db
from .demo_data import DEMO
from .extract import ExtractionError, extract_text
from .insights import build_insights
from .parser import redact
from .scoring import DEFAULT_JOB, normalize_job, score_resume
from .semantic import engine
from .skills import library

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
chat.load_env()


def _job() -> dict:
    return normalize_job(db.get_job(DEFAULT_JOB))


def _score_and_store(name: str, raw_text: str) -> int:
    clean, _ = redact(raw_text, name)
    result = score_resume(_job(), name, clean)
    return db.add_candidate(name, clean, result)


def _rescore_all() -> None:
    job = _job()
    for c in db.list_candidates(with_text=True):
        db.update_result(c["id"], score_resume(job, c["name"], c["text"]))


def seed_demo(reset: bool = True) -> None:
    if reset:
        db.set_job(normalize_job(DEFAULT_JOB))
        db.clear_candidates()
    for d in DEMO:
        _score_and_store(d["name"], d["text"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init()
    if os.getenv("HIREFLOW_SEED", "1") == "1" and not db.job_exists():
        seed_demo()
    engine.warm()
    yield


app = FastAPI(title="Hireflow – Resume Screener and ATS Scorer", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ------------------------------------------------------------------------- models
class JobIn(BaseModel):
    title: str = Field("", max_length=120)
    must_have: Union[str, List[str]] = ""
    preferred: Union[str, List[str]] = ""
    min_years: float = Field(0, ge=0, le=40)
    education: Literal["any", "diploma", "bachelor", "master"] = "any"
    jd_text: str = Field("", max_length=20000)


def _state() -> dict:
    cands = db.list_candidates()
    scores = [c["result"]["score"] for c in cands]
    keys = [c["result"]["verdict_key"] for c in cands]
    return {
        "job": _job(),
        "candidates": cands,
        "stats": {
            "screened": len(cands),
            "strong": keys.count("strong"), "review": keys.count("review"), "low": keys.count("low"),
            "avg_score": round(sum(scores) / len(scores)) if scores else 0,
            "top_score": max(scores) if scores else 0,
        },
        "engine": engine.name,
    }


# ---------------------------------------------------------------------------- API
@app.get("/api/health")
def health():
    return {"status": "ok", "semantic_engine": engine.name}


@app.get("/api/state")
def state():
    return _state()


@app.put("/api/job")
def update_job(job: JobIn):
    db.set_job(normalize_job(job.model_dump()))
    _rescore_all()
    return _state()


@app.post("/api/rescore")
def rescore():
    _rescore_all()
    return _state()


@app.post("/api/candidates", status_code=201)
async def add_candidate(name: str = Form(""), text: str = Form(""), file: Optional[UploadFile] = File(None)):
    raw = text
    if file is not None and file.filename:
        try:
            raw = extract_text(file.filename, await file.read())
        except ExtractionError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
        if not name.strip():
            name = re.sub(r"[_\-]+", " ", Path(file.filename).stem).strip().title()
    if len(raw.strip()) < 30:
        raise HTTPException(status_code=422, detail="Provide resume text (at least a few lines) or upload a PDF, DOCX or TXT file.")
    if len(raw) > 200_000:
        raise HTTPException(status_code=422, detail="The resume text is too long.")
    name = name.strip()[:80] or f"Candidate {len(db.list_candidates()) + 1}"
    cid = _score_and_store(name, raw)
    return {"id": cid, **_state()}


@app.delete("/api/candidates/{cid}")
def remove_candidate(cid: int):
    if not db.delete_candidate(cid):
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return _state()


@app.delete("/api/candidates")
def clear_candidates():
    db.clear_candidates()
    return _state()


@app.post("/api/demo")
def load_demo():
    seed_demo(reset=True)
    return _state()


@app.get("/api/skills")
def skills():
    return {"skills": library.catalog()}


@app.get("/api/insights")
def insights():
    return build_insights(_job(), db.list_candidates())


class ChatMsg(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatIn(BaseModel):
    messages: List[ChatMsg] = Field(min_length=1, max_length=60)
    selected_id: Optional[int] = None


@app.get("/api/chat/status")
def chat_status():
    return chat.status()


@app.post("/api/chat")
async def chat_endpoint(body: ChatIn):
    if body.messages[-1].role != "user":
        raise HTTPException(status_code=422, detail="The last message must be from the user.")
    system = chat.build_system_prompt(_job(), db.list_candidates(with_text=True), body.selected_id)
    try:
        reply = await chat.ask_gemini(system, [m.model_dump() for m in body.messages])
    except chat.ChatError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.message)
    return {"reply": reply, "model": chat.model_name()}


# -------------------------------------------------------------------- frontend
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
