"""connect/firefly.py — Firefly III transactions -> yearly expense extract.

Firefly III REST API v1 (Bearer token). Reads withdrawals for a tax year,
groups by category, emits normalized JSON:
  taxengine/runs/<year>/extracts/firefly_expenses.json

Tax-categorization levers in Firefly III: categories, tags, notes, budgets.
Convention (documented in repo): Schedule C line mapping is carried in
tags, e.g. "sc:advertising", "sc:supplies"; unmapped = flagged, not dropped.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

DEFAULT_TIMEOUT = 30


def _base() -> str:
    url = os.environ.get("FIREFLY_URL", "")
    if not url:
        raise RuntimeError("FIREFLY_URL not set")
    return url.rstrip("/")


def _headers() -> dict:
    token = os.environ.get("FIREFLY_TOKEN", "")
    if not token:
        raise RuntimeError("FIREFLY_TOKEN not set")
    return {"Authorization": f"Bearer {token}", "Accept": "application/vnd.api+json"}


def fetch_year_transactions(year: int, page_size: int = 500) -> list[dict]:
    """All withdrawal transactions with transaction_date in `year`.

    Firefly III paginates; we walk pages until empty. Each element is a
    transaction (split-aware: one API row per split).
    """
    out: list[dict] = []
    page = 1
    while True:
        resp = requests.get(
            f"{_base()}/api/v1/transactions",
            headers=_headers(),
            params={
                "type": "withdrawal",
                "page": page,
                "limit": page_size,
            },
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        rows = resp.json().get("data", [])
        if not rows:
            break
        for row in rows:
            for split in row.get("attributes", {}).get("transactions", []):
                date = split.get("date", "")
                if date.startswith(str(year)):
                    out.append(
                        {
                            "id": row.get("id"),
                            "date": date,
                            "amount": split.get("amount"),
                            "description": split.get("description"),
                            "category": split.get("category_name"),
                            "tags": split.get("tags") or [],
                            "notes": split.get("notes"),
                            "source": split.get("source_name"),
                            "destination": split.get("destination_name"),
                        }
                    )
        page += 1
    return out


def summarize_by_tag_prefix(transactions: list[dict], prefix: str = "sc:") -> dict:
    """Sum amounts per schedule-C tag; report unmapped spend separately."""
    mapped: dict[str, float] = {}
    unmapped_total = 0.0
    unmapped_count = 0
    for tx in transactions:
        amount = float(tx["amount"]) if tx["amount"] is not None else 0.0
        tags = [t for t in tx.get("tags", []) if t and t.startswith(prefix)]
        if tags:
            for tag in tags:
                key = tag[len(prefix):]
                mapped[key] = round(mapped.get(key, 0.0) + abs(amount), 2)
        else:
            unmapped_total += abs(amount)
            unmapped_count += 1
    return {
        "mapped_by_line": mapped,
        "unmapped_total": round(unmapped_total, 2),
        "unmapped_count": unmapped_count,
    }


def write_extract(year: int, out_dir: str = "taxengine/runs") -> Path:
    txs = fetch_year_transactions(year)
    payload = {
        "source": "firefly",
        "year": year,
        "transaction_count": len(txs),
        "summary": summarize_by_tag_prefix(txs),
        "transactions": txs,
    }
    out = Path(out_dir) / str(year) / "extracts"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "firefly_expenses.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    return path
