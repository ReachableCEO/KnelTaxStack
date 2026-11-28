"""connect/dolibarr.py — Dolibarr invoices -> yearly income extract (multi-instance).

Dolibarr REST API (module "Web services API REST"), auth header DOLAPIKEY.
Endpoints used: GET /api/index.php/invoices (status-filtered paid invoices),
GET /api/index.php/thirdparties/{id} for customer names.

Dolibarr is VAT-centric (total_tva / total_ht); for US use, income = total_ttc
(gross) per line items collapsed, customer = thirdparty name. Multi-instance:
DOLIBARR_URLS and DOLIBARR_TOKENS are comma-parallel lists.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

DEFAULT_TIMEOUT = 30


def _instances() -> list[tuple[str, str]]:
    urls = os.environ.get("DOLIBARR_URLS", "")
    tokens = os.environ.get("DOLIBARR_TOKENS", "")
    if not urls or not tokens:
        raise RuntimeError("DOLIBARR_URLS / DOLIBARR_TOKENS not set")
    us = [u.strip() for u in urls.split(",") if u.strip()]
    ts = [t.strip() for t in tokens.split(",") if t.strip()]
    if len(us) != len(ts):
        raise RuntimeError("DOLIBARR_URLS / DOLIBARR_TOKENS count mismatch")
    return list(zip(us, ts))


def fetch_year_invoices(year: int, base: str, token: str) -> list[dict]:
    """Paid invoices dated in `year` from one Dolibarr instance."""
    out: list[dict] = []
    url = base.rstrip("/") + "/api/index.php/invoices"
    resp = requests.get(
        url,
        headers={"DOLAPIKEY": token, "Accept": "application/json"},
        params={"sortfield": "t.datef", "sortorder": "DESC", "limit": 2000,
                "sql_filters": f"(t.fk_statut:=:2) AND (t.datef LIKE '{year}-%')"},
        timeout=DEFAULT_TIMEOUT,
    )
    resp.raise_for_status()
    rows = resp.json() if isinstance(resp.json(), list) else []
    for row in rows:
        out.append(
            {
                "id": row.get("id"),
                "ref": row.get("ref"),
                "date": row.get("date"),
                "customer_id": row.get("socid"),
                "total_gross": row.get("total_ttc"),
                "total_net": row.get("total_ht"),
                "lines": [
                    {
                        "description": ln.get("desc"),
                        "amount_gross": ln.get("total_ttc"),
                        "amount_net": ln.get("total_ht"),
                    }
                    for ln in (row.get("lines") or [])
                ],
            }
        )
    return out


def fetch_year_income(year: int) -> dict:
    """Aggregate across all configured instances."""
    invoices: list[dict] = []
    per_instance: dict[str, float] = {}
    for base, token in _instances():
        rows = fetch_year_invoices(year, base, token)
        total = 0.0
        for row in rows:
            if row["date"] and str(row["date"]).startswith(str(year)):
                total += float(row["total_gross"] or 0)
        invoices.extend(rows)
        per_instance[base] = round(total, 2)
    return {
        "source": "dolibarr",
        "year": year,
        "invoice_count": len(invoices),
        "gross_by_instance": per_instance,
        "gross_total": round(sum(per_instance.values()), 2),
        "invoices": invoices,
    }


def write_extract(year: int, out_dir: str = "taxengine/runs") -> Path:
    payload = fetch_year_income(year)
    out = Path(out_dir) / str(year) / "extracts"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "dolibarr_income.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    return path
