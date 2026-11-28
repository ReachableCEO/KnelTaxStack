"""taxengine run_year offline mode — RED tests first.

Offline = no connectors, no network: templates -> inputs -> real OTS
binaries -> parsed results -> manifest. The manifest must never present
a default-filled run as a complete return: assumptions are named.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from taxengine import engine  # noqa: E402

needs_bins = pytest.mark.skipif(
    not (REPO / "ots/build/taxsolve_US_1040_2024").exists(),
    reason="OTS binaries not built",
)


@pytest.fixture(autouse=True)
def _no_connector_env(monkeypatch):
    for var in ("FIREFLY_URL", "DOLIBARR_URLS", "PAPERLESS_URL"):
        monkeypatch.delenv(var, raising=False)


@needs_bins
def test_offline_run_produces_manifest_and_outputs(tmp_path):
    run_dir = engine.run_year(2024, out_dir=str(tmp_path), offline=True)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    assert manifest["mode"] == "offline"
    assert manifest["year"] == 2024
    assert (run_dir / "US_1040_Sched_C_2024.txt").exists()
    assert (run_dir / "US_1040_2024.txt").exists()
    assert (run_dir / "US_1040_2024_out.txt").exists()
    assert "L16" in manifest["results"]["us_1040"]
    assert "L31" in manifest["results"]["sched_c"]
    # empty-data run: the Sch C -> 1040 bridge must be written as 0, not dropped
    assert manifest["bridge"]["sched_c_net_profit_to_S1_3"] == 0.0
    # defaults must be disclosed, never silent
    assert "filing_status" in manifest["assumptions"]


@needs_bins
def test_offline_run_maps_sc_values_when_extract_given(tmp_path):
    """A firefly-shaped extract file in the run dir feeds the mapping."""
    ex = tmp_path / "2024" / "extracts"
    ex.mkdir(parents=True)
    (ex / "firefly_expenses.json").write_text(
        json.dumps(
            {
                "transactions": [
                    {"amount": "500.00", "tags": ["sc:advertising"]},
                ]
            }
        )
    )
    run_dir = engine.run_year(2024, out_dir=str(tmp_path), offline=True)
    sc_in = (run_dir / "US_1040_Sched_C_2024.txt").read_text()
    l8 = next(l for l in sc_in.splitlines() if l.startswith("L8"))
    assert "500.00" in l8
    manifest = json.loads((run_dir / "manifest.json").read_text())
    # expense with no receipts => LOSS on L31; bridge carries the negative
    assert pytest.approx(manifest["results"]["sched_c"]["L31"], abs=0.01) == -500.0
    assert manifest["bridge"]["sched_c_net_profit_to_S1_3"] == -500.0


@needs_bins
def test_cli_out_dir_flag(tmp_path):
    """k3s Job contract: CLI must accept --out-dir (batch runner writes to
    a mounted path, not the image's default relative dir)."""
    engine.main(["2024", "--offline", "--out-dir", str(tmp_path)])
    assert (tmp_path / "2024" / "manifest.json").exists()


def test_online_mode_without_env_raises(tmp_path):
    with pytest.raises(RuntimeError):
        engine.run_year(2024, out_dir=str(tmp_path), offline=False)


@needs_bins
def test_ty2025_uses_2024_package_and_discloses_it(tmp_path):
    """TY2025 amended-return path: 2024 is the only vendored OTS package.
    Fallback is allowed for TY2025 ONLY (fail-closed beyond that) and the
    package year MUST be disclosed in manifest assumptions."""
    run_dir = engine.run_year(2025, out_dir=str(tmp_path), offline=True)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    assert manifest["assumptions"]["tax_package_year"] == "2024"
