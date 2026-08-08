"""RankByAI proof of concept -- FastAPI entry point.

Run locally:
    python app.py
    # or: uvicorn app:app --host 127.0.0.1 --port 8014 --reload

Then open http://127.0.0.1:8014
"""
from __future__ import annotations

import json
from pathlib import Path

import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from src import ai_audit, analyzer, crawler, report, store

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DATA_FILE = BASE_DIR / "data" / "sample_hometownpizza.json"

app = FastAPI(title="RankByAI", description="AI visibility audit proof of concept")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


class AnalyzeRequest(BaseModel):
    url: str


def _normalize_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url.rstrip("/")


def _load_sample_fallback(url: str) -> dict | None:
    if not SAMPLE_DATA_FILE.exists():
        return None
    with SAMPLE_DATA_FILE.open("r", encoding="utf-8") as f:
        sample = json.load(f)
    if url.rstrip("/") != sample.get("matches_url", "").rstrip("/"):
        return None
    return sample


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "index.html")


@app.post("/api/analyze")
def analyze(payload: AnalyzeRequest) -> dict:
    url = _normalize_url(payload.url)
    used_fallback = False
    fallback_reason = None

    try:
        pages = crawler.crawl_site(url)
        analysis = analyzer.analyze_pages(pages)
    except requests.RequestException:
        sample = _load_sample_fallback(url)
        if not sample:
            raise HTTPException(
                status_code=502,
                detail=(
                    "Could not reach that website and no cached sample is available for it. "
                    "Try https://hometownpizza.ca/ to see the proof of concept in action."
                ),
            )
        analysis = sample["analysis"]
        used_fallback = True
        fallback_reason = sample.get("fallback_reason")

    audit = ai_audit.run_audit(url, analysis)
    category = analysis["detected_category"]
    questions = ai_audit.CATEGORY_QUESTIONS.get(category, ai_audit.CATEGORY_QUESTIONS["general_local_business"])
    recommendations = report.build_recommendations(analysis, url, questions)

    record = {
        "url": url,
        "analysis": analysis,
        "audit": audit,
        "recommendations": recommendations,
        "used_fallback_sample": used_fallback,
        "fallback_reason": fallback_reason,
    }
    return store.save_audit(record)


@app.get("/api/audits")
def list_audits() -> list[dict]:
    return store.list_audits()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8014, reload=False)
