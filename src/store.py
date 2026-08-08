"""Minimal JSON-file persistence for audit history.

A real product would use a database; a proof of concept doesn't need one.
This gives the "monitoring dashboard" a history to show and lets re-running
an audit for the same URL build a visibility trend over time.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
AUDITS_FILE = DATA_DIR / "audits.json"
_lock = threading.Lock()


def _read_all() -> list[dict]:
    if not AUDITS_FILE.exists():
        return []
    try:
        with AUDITS_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def save_audit(record: dict) -> dict:
    record = dict(record)
    record["id"] = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    record["timestamp"] = datetime.now(timezone.utc).isoformat()

    with _lock:
        records = _read_all()
        records.append(record)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with AUDITS_FILE.open("w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)

    return record


def list_audits() -> list[dict]:
    with _lock:
        return list(reversed(_read_all()))
