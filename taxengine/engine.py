"""taxengine/engine.py — orchestrate a tax-year run.

Pipeline: connectors (env-gated, online only) -> extracts -> OTS inputs ->
vendored OTS solvers -> parsed results -> manifest.

Two modes:
  offline=True  No network, no connectors. Sch C amounts come from a
                firefly-shaped extract file 'extracts/firefly_expenses.json'
                if present; everything else runs on template defaults.
                Assumptions (e.g. filing_status default) are DISCLOSED in
                the manifest — never silent.
  offline=False Connectors required; missing env -> RuntimeError.

Run: python -m taxengine.engine <year> [--offline]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from taxengine import mapping, otsfile, solver  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
OTS_TIMEOUT = 180
DEFAULT_FILING_STATUS = "Single"  # disclosed default, never silent


def collect_extracts(year: int, out_dir: str) -> dict:
    """Pull every configured source; skip sources whose env is absent.

    Writes '<name>_expenses.json' style extracts under <out_dir>/<year>/
    extracts/ and returns {source: filename} for the manifest.
    """
    from connect import dolibarr, firefly, paperless  # noqa: F401  (env-gated)

    ex_dir = Path(out_dir) / str(year) / "extracts"
    ex_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, str] = {}
    for name, mod, envkey in (
        ("firefly", firefly, "FIREFLY_URL"),
        ("dolibarr", dolibarr, "DOLIBARR_URLS"),
        ("paperless", paperless, "PAPERLESS_URL"),
    ):
        if os.environ.get(envkey):
            path = mod.write_extract(year, str(ex_dir))
            results[name] = str(path)
    return results


def ots_binary(year: int, form: str) -> Path:
    """Locate a built OTS solver for the tax year (built via compose ots)."""
    if form == "US_1040_Sched_C":
        stem = f"taxsolve_US_1040_Sched_C_{year}"
    elif form == "US_1040":
        stem = f"taxsolve_US_1040_{year}"
    else:
        raise ValueError(f"unknown form {form}")
    if year != 2024 and year != 2025:
        raise FileNotFoundError(
            f"no OTS binary for {form} year {year} "
            "(2024-package fallback is TY2025-only)"
        )
    candidates = [REPO_ROOT / "ots/build" / stem]
    if year == 2025:
        candidates.append(REPO_ROOT / "ots/build" / stem.replace("2025", "2024"))
    for cand in candidates:
        if cand.exists():
            return cand
    raise FileNotFoundError(
        f"no OTS binary for {form} {year}; build via compose ots service"
    )


def template_path(form: str, year: int) -> Path:
    """Locate vendored OTS template for a form/year.

    Fallback to the 2024 package is allowed for TY2025 ONLY (the founder's
    amended-return target) and must be disclosed via manifest
    'tax_package_year'. Any other year fails closed."""
    base = REPO_ROOT / "TaxSoftware"
    years = (year, 2024) if year == 2025 else (year,)
    for y in years:
        cand = (
            base
            / f"OpenTaxSolver{y}_22.07_mswin"
            / "tax_form_files"
            / form
            / f"{form}_{y}_template.txt"
        )
        if cand.exists():
            return cand
        glob_dir = (
            base / f"OpenTaxSolver{y}_22.07_mswin" / "tax_form_files" / form
        )
        templates = sorted(glob_dir.glob("*template*.txt")) if glob_dir.exists() else []
        if templates:
            return templates[0]
    raise FileNotFoundError(f"no OTS template for {form} year {year}")


def load_sch_c_extract(run_dir: Path) -> list[dict]:
    """Read the firefly-shaped extract feeding Schedule C (offline mode)."""
    ex = run_dir / "extracts" / "firefly_expenses.json"
    if not ex.exists():
        return []
    payload = json.loads(ex.read_text())
    txs = payload.get("transactions", payload if isinstance(payload, list) else [])
    if not isinstance(txs, list):
        raise ValueError(f"{ex}: 'transactions' must be a list")
    return txs


def run_year(
    year: int,
    out_dir: str = "taxengine/runs",
    offline: bool = False,
    engine_obj: "object | None" = None,
) -> Path:
    """Run a tax year. engine_obj: a taxengine.compute.ComputeEngine.

    Engine identity (engine_id/engine_version/diagnostics) is disclosed
    in the manifest — a tax result that cannot name its engine is a
    defect. A mef-emit selection FAILS CLOSED here (no OTS compute is
    performed under a mef-emit selection; there is no fallback, ever).
    """
    from taxengine import compute as _compute  # lazy: avoids import cycle

    eng = engine_obj if engine_obj is not None else _compute.select_engine()
    if isinstance(eng, _compute.MefEmitEngine):
        eng.compute(year, out_dir=out_dir, offline=offline)  # raises: fail closed
    run_dir = Path(out_dir) / str(year)
    run_dir.mkdir(parents=True, exist_ok=True)
    extracts: dict[str, str] = {}

    if offline:
        assumptions = {"filing_status": DEFAULT_FILING_STATUS}
        sch_c_txs = load_sch_c_extract(run_dir)
    else:
        extracts = collect_extracts(year, out_dir)
        if not extracts:
            raise RuntimeError(
                "online mode needs a connector; set FIREFLY_URL, "
                "DOLIBARR_URLS, or PAPERLESS_URL"
            )
        assumptions = {"filing_status": os.environ.get("TAX_FILING_STATUS", DEFAULT_FILING_STATUS)}
        sch_c_txs = load_sch_c_extract(run_dir)
    if year == 2025:
        assumptions["tax_package_year"] = "2024"

    # ---- Schedule C: map sc: tags -> lines, write input, solve -----------
    summary = mapping.map_summary(sch_c_txs)
    sc_template = template_path("US_1040_Sched_C", year)
    sc_values: dict[str, float | str] = dict(summary["lines"])
    sc_values.setdefault("L1", 0.0)
    sc_values.setdefault("L2", 0.0)
    sc_values.setdefault("L6", 0.0)
    sc_input = run_dir / f"US_1040_Sched_C_{year}.txt"
    otsfile.write_input(sc_template, sc_input, sc_values, title=f"Schedule C - {year}")

    # ---- 1040: bridge Sch C L31 -> S1_3, write input, solve --------------
    sc_binary = ots_binary(year, "US_1040_Sched_C")
    sc_out = solver.run_solver(sc_binary, sc_input, timeout=OTS_TIMEOUT)
    sc_results = solver.parse_results(sc_out)
    if "L31" not in sc_results:
        raise RuntimeError("Sch C solver produced no L31 (net profit)")
    net = sc_results["L31"]

    us1040_template = template_path("US_1040", year)
    us1040_input = run_dir / f"US_1040_{year}.txt"
    us1040_values: dict[str, float | str] = {"Status": assumptions["filing_status"]}
    us1040_values["S1_3"] = net  # explicit bridge: OTS does not chain forms
    otsfile.write_input(
        us1040_template,
        us1040_input,
        us1040_values,
        title=f"US Federal 1040 Tax Form - {year}",
        allow_negative_keys={"S1_3"} | set(mapping.NEGATIVE_ALLOWED_LINES),
    )
    us1040_binary = ots_binary(year, "US_1040")
    us1040_out = solver.run_solver(us1040_binary, us1040_input, timeout=OTS_TIMEOUT)
    us1040_results = solver.parse_results(us1040_out)

    manifest = {
        "mode": "offline" if offline else "online",
        "year": year,
        "engine_id": eng.engine_id,
        "engine_version": eng.engine_version,
        "diagnostics": _compute._ots_deprecation_diagnostics(year),
        "assumptions": assumptions,
        "extracts": extracts,
        "sched_c_mapping": {
            "lines": summary["lines"],
            "unmapped_tags": summary["unmapped_tags"],
            "unmapped_untagged_total": summary["unmapped_untagged_total"],
            "unmapped_untagged_count": summary["unmapped_untagged_count"],
        },
        "bridge": {
            "sched_c_net_profit_to_S1_3": net,
        },
        "results": {
            "sched_c": sc_results,
            "us_1040": us1040_results,
        },
        "artifacts": {
            "sched_c_input": sc_input.name,
            "sched_c_out": sc_out.name,
            "us_1040_input": us1040_input.name,
            "us_1040_out": us1040_out.name,
        },
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return run_dir


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    offline = "--offline" in argv
    out_dir = "taxengine/runs"
    if "--out-dir" in argv:
        i = argv.index("--out-dir")
        if i + 1 >= len(argv):
            print("usage: python -m taxengine.engine <year> [--offline] [--out-dir DIR]", file=sys.stderr)
            raise SystemExit(2)
        out_dir = argv[i + 1]
    args = [a for a in argv if not a.startswith("--") and a != out_dir]
    if len(args) != 1 or not args[0].isdigit():
        print("usage: python -m taxengine.engine <year> [--offline] [--out-dir DIR]", file=sys.stderr)
        raise SystemExit(2)
    run_dir = run_year(int(args[0]), out_dir=out_dir, offline=offline)
    print(f"tax-year run complete: {run_dir}")


if __name__ == "__main__":
    main()
