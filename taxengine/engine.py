"""taxengine/engine.py — orchestrate a tax-year run.

Pipeline: connectors -> extracts -> OTS input writer -> OTS run -> outputs.
No live calls at import time; everything is env-gated. Run:
    python -m taxengine.engine 2025
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from connect import dolibarr, firefly, paperless  # noqa: E402

OTS_TIMEOUT = 180


def collect_extracts(year: int, out_dir: str = "taxengine/runs") -> dict:
    """Pull every configured source; skip sources whose env is absent."""
    results: dict[str, str] = {}
    for name, mod, envkey in (
        ("firefly", firefly, "FIREFLY_URL"),
        ("dolibarr", dolibarr, "DOLIBARR_URLS"),
        ("paperless", paperless, "PAPERLESS_URL"),
    ):
        if os.environ.get(envkey):
            path = mod.write_extract(year, out_dir)
            results[name] = str(path)
    return results


def ots_binary(year: int) -> Path:
    """Locate a built OTS solver for the tax year (built via ots/Dockerfile)."""
    candidates = [
        Path("ots/build") / f"taxsolve_US_1040_{year}",
        Path("ots/build") / f"taxsolve_US_1040_{year - 1}",
    ]
    for cand in candidates:
        if cand.exists():
            return cand
    raise FileNotFoundError(
        "no OTS binary found under ots/build/; build it: docker compose "
        "-f compose/docker-compose.dev.yml build ots"
    )


def template_path(form: str, year: int) -> Path:
    """Locate vendored OTS template for a form/year (fallback: prior year)."""
    base = Path("TaxSoftware")
    for y in (year, year - 1):
        cand = base / f"OpenTaxSolver{y}_22.07_mswin" / "tax_form_files" / form
        templates = sorted(cand.glob("*template*.txt"))
        if templates:
            return templates[0]
    raise FileNotFoundError(f"no OTS template for {form} year {year}")


def write_ots_input(year: int, run_dir: Path) -> Path:
    """Copy the vendored US_1040 template into the run dir and set the year.

    OTS input syntax (verified against vendored template):
      'Title: US Federal 1040 Tax Form - <year>' and line keys like
      'L1a <value> ;'. We do NOT invent mappings from extract data to tax
      lines here — the value-mapping table is the next work item and must
      be reviewed line-by-line against IRS instructions before it computes
      anything real. Sch C expense wiring uses the US_1040_Sched_C program
      and its own template (separate file, separate solver binary).
    """
    src = template_path("US_1040", year)
    run_dir.mkdir(parents=True, exist_ok=True)
    text = src.read_text()
    out = []
    for line in text.splitlines():
        if line.startswith("Title:"):
            line = f"Title:  US Federal 1040 Tax Form - {year}"
        out.append(line)
    path = run_dir / f"US_1040_{year}_input.txt"
    path.write_text("\n".join(out) + "\n")
    return path


def run_ots(year: int, run_dir: Path) -> Path:
    binary = ots_binary(year)
    input_path = run_dir / f"US_1040_{year}_input.txt"
    if not input_path.exists():
        raise FileNotFoundError(f"OTS input missing: {input_path}")
    out = subprocess.run(
        [str(binary), str(input_path)],
        capture_output=True,
        text=True,
        timeout=OTS_TIMEOUT,
    )
    log = run_dir / "ots_run.log"
    log.write_text(f"rc={out.returncode}\nstdout:\n{out.stdout}\nstderr:\n{out.stderr}")
    if out.returncode != 0:
        raise RuntimeError(f"OTS failed, see {log}")
    return log


def run_year(year: int, out_dir: str = "taxengine/runs") -> Path:
    run_dir = Path(out_dir) / str(year)
    extracts = collect_extracts(year, out_dir)
    if not extracts:
        raise RuntimeError(
            "no connectors configured; set FIREFLY_URL/DOLIBARR_URLS/PAPERLESS_URL"
        )
    write_ots_input(year, run_dir)
    run_ots(year, run_dir)
    manifest = {
        "year": year,
        "extracts": extracts,
        "ots_input": str(run_dir / f"US_1040_{year}_input.txt"),
        "ots_log": str(run_dir / "ots_run.log"),
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return run_dir


def main() -> None:
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        print("usage: python -m taxengine.engine <year>", file=sys.stderr)
        raise SystemExit(2)
    run_dir = run_year(int(sys.argv[1]))
    print(f"tax-year run complete: {run_dir}")


if __name__ == "__main__":
    main()
