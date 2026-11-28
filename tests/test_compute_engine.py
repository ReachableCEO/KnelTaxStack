"""ComputeEngine interface + OTS retirement path — RED tests first.

Redmine #1489. ADR of record:
https://community.turnsys.com/t/topic/702

Hard rules under test:
- Every compute result DISCLOSES which engine computed it
  (engine_id + engine_version + diagnostics). A tax result that
  cannot name its engine is a defect.
- OTS legacy engine emits a DeprecationWarning diagnostic on every
  result (OTS is deprecated; MeF is the target).
- The MeF engine FAILS CLOSED until IRS SOR schemas are vendored:
  it never silently falls back to OTS.
- Engine selection via KNEL_COMPUTE_ENGINE happens at selection time
  (startup), unknown engine names fail closed there — not mid-run.
- No numeric behavior change: the legacy engine wraps the existing
  pipeline, and the 32-test suite stays green.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from taxengine import compute, engine  # noqa: E402

needs_bins = pytest.mark.skipif(
    not (REPO / "ots/build/taxsolve_US_1040_2024").exists(),
    reason="OTS binaries not built",
)


# ---- ComputeResult contract -------------------------------------------


@needs_bins
def test_compute_result_carries_lines_diagnostics_engine_id_version(tmp_path):
    eng = compute.OtsLegacyEngine()
    result = eng.compute(2024, {}, out_dir=str(tmp_path), offline=True)
    assert result.engine_id == "ots-legacy"
    assert result.engine_version  # non-empty
    assert isinstance(result.lines, dict)
    assert "us_1040" in result.lines and "sched_c" in result.lines
    assert isinstance(result.diagnostics, list) and result.diagnostics


# ---- Legacy engine wraps the existing pipeline (no behavior change) ----


@needs_bins
def test_legacy_engine_matches_pipeline_numbers(tmp_path):
    """Same fixture as the engine suite: one -500 tagged expense must
    produce L31 = -500.0 bridged to S1_3 — identical to run_year today."""
    ex = tmp_path / "2024" / "extracts"
    ex.mkdir(parents=True)
    (ex / "firefly_expenses.json").write_text(
        json.dumps(
            {"transactions": [{"amount": "500.00", "tags": ["sc:advertising"]}]}
        )
    )
    result = compute.OtsLegacyEngine().compute(
        2024, {}, out_dir=str(tmp_path), offline=True
    )
    assert pytest.approx(result.lines["sched_c"]["L31"], abs=0.01) == -500.0
    assert result.lines["bridge"]["sched_c_net_profit_to_S1_3"] == -500.0


@needs_bins
def test_legacy_engine_warns_deprecation_every_result(tmp_path):
    result = compute.OtsLegacyEngine().compute(
        2024, {}, out_dir=str(tmp_path), offline=True
    )
    joined = " ".join(result.diagnostics).lower()
    assert "deprecat" in joined


# ---- MeF engine fails closed ------------------------------------------


def test_mef_engine_raises_until_sor_vendored(tmp_path):
    with pytest.raises(compute.MeFNotAvailableError) as ei:
        compute.MefEmitEngine().compute(2025, {}, out_dir=str(tmp_path))
    assert "SOR" in str(ei.value)  # founder-action message names the gate


# ---- Selection: startup-time, fail-closed ------------------------------


def test_selection_defaults_to_ots_legacy(monkeypatch):
    monkeypatch.delenv("KNEL_COMPUTE_ENGINE", raising=False)
    eng = compute.select_engine()
    assert isinstance(eng, compute.OtsLegacyEngine)
    assert eng.engine_id == "ots-legacy"


def test_selection_unknown_engine_fails_closed(monkeypatch):
    monkeypatch.setenv("KNEL_COMPUTE_ENGINE", "bogus-engine")
    with pytest.raises(ValueError):
        compute.select_engine()


def test_selection_mef_engine(monkeypatch):
    monkeypatch.setenv("KNEL_COMPUTE_ENGINE", "mef-emit")
    eng = compute.select_engine()
    assert isinstance(eng, compute.MefEmitEngine)


# ---- Manifest disclosure -----------------------------------------------


@needs_bins
def test_manifest_discloses_engine_id_version_diagnostics(tmp_path):
    run_dir = engine.run_year(2024, out_dir=str(tmp_path), offline=True)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    assert manifest["engine_id"] == "ots-legacy"
    assert manifest["engine_version"]
    diags = manifest.get("diagnostics")
    assert isinstance(diags, list) and diags
    assert "deprecat" in " ".join(diags).lower()
