"""connect/paperless.py — Paperless-ngx documents -> evidence bundle extract.

Paperless-ngx REST API (DRF, Token auth). Two pulls per tax year:
  1. documents by tag matching "tax:<year>" (or custom query)
  2. documents by document_type matching receipt-ish types
Emits an evidence manifest (metadata only); originals pulled separately for
the audit binder. OCR/async pipeline note: documents may still be processing;
manifest records created/modification timestamps.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

DEFAULT_TIMEOUT = 30


def _base() -> str:
    url = os.environ.get("PAPERLESS_URL", "")
    if not url:
        raise RuntimeError("PAPERLESS_URL not set")
    return url.rstrip("/")


def _headers() -> dict:
    token = os.environ.get("PAPERLESS_TOKEN", "")
    if not token:
        raise RuntimeError("PAPERLESS_TOKEN not set")
    return {"Authorization": f"Token {token}"}


def fetch_documents(query: str, page_size: int = 100) -> list[dict]:
    out: list[dict] = []
    page = 1
    while True:
        resp = requests.get(
            f"{_base()}/api/documents/",
            headers=_headers(),
            params={"query": query, "page": page, "page_size": page_size},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results", [])
        if not results:
            break
        for row in results:
            out.append(
                {
                    "id": row.get("id"),
                    "title": row.get("title"),
                    "created": row.get("created"),
                    "added": row.get("added"),
                    "tags": row.get("tags"),
                    "document_type": row.get("document_type"),
                    "correspondent": row.get("correspondent"),
                    "original_filename": row.get("original_filename"),
                }
            )
        if data.get("next") is None:
            break
        page += 1
    return out


def fetch_year_evidence(year: int) -> dict:
    docs = fetch_documents(f"tax:{year}")
    return {
        "source": "paperless",
        "year": year,
        "document_count": len(docs),
        "documents": docs,
    }


def download_original(doc_id: int, dest_dir: Path) -> Path:
    resp = requests.get(
        f"{_base()}/api/documents/{doc_id}/download/",
        headers=_headers(),
        timeout=120,
    )
    resp.raise_for_status()
    dest_dir.mkdir(parents=True, exist_ok=True)
    disposition = resp.headers.get("Content-Disposition", "")
    name = disposition.split("filename=")[-1].strip('"') if "filename=" in disposition else f"doc_{doc_id}"
    path = dest_dir / name
    path.write_bytes(resp.content)
    return path


def write_extract(year: int, out_dir: str = "taxengine/runs") -> Path:
    payload = fetch_year_evidence(year)
    out = Path(out_dir) / str(year) / "extracts"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "paperless_evidence.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    return path
