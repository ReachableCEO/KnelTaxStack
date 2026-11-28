"""taxengine solver wrapper — RED tests first.

Oracle strategy: the vendored OTS binaries are the arithmetic authority.
End-to-end tests run REAL examples through REAL binaries and assert the
known result lines. Skip (with loud reason) if binaries absent — build
via compose ots service first.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from taxengine import solver  # noqa: E402

BIN_1040 = REPO / "ots/build/taxsolve_US_1040_2024"
BIN_SC = REPO / "ots/build/taxsolve_US_1040_Sched_C_2024"
EXAMPLE_SC = (
    REPO
    / "TaxSoftware/OpenTaxSolver2024_22.07_mswin/tax_form_files"
    / "US_1040_Sched_C/US_1040Sched_C_2024_example.txt"
)
EXAMPLE_1040 = (
    REPO
    / "TaxSoftware/OpenTaxSolver2024_22.07_mswin/tax_form_files"
    / "US_1040/US_1040_example.txt"
)

needs_bins = pytest.mark.skipif(
    not (BIN_1040.exists() and BIN_SC.exists()),
    reason="OTS binaries not built; run: docker compose -f compose/docker-compose.dev.yml run --build ots",
)


def test_parse_results_basic(tmp_path):
    out = tmp_path / "x_out.txt"
    out.write_text(
        "L1 = 64518.01\n"
        "L28 = 48454.15\t\tTotal expenses\n"
        "L31 = 2050.71\t\tNet Profit (loss)\n"
    )
    res = solver.parse_results(out)
    assert res["L31"] == 2050.71
    assert res["L28"] == 48454.15


def test_parse_results_last_wins():
    out = tmp_path if False else None
    import tempfile

    with tempfile.NamedTemporaryFile(suffix="_out.txt", delete=False) as fh:
        fh.write(b"L16 = 1.00\nL16 = 1848.00\t\tTax\n")
    res = solver.parse_results(Path(fh.name))
    assert res["L16"] == 1848.00  # computed line follows echo


@needs_bins
def test_run_sched_c_example_end_to_end(tmp_path):
    inp = tmp_path / "sc_input.txt"
    shutil.copy(EXAMPLE_SC, inp)
    out_path = solver.run_solver(BIN_SC, inp)
    res = solver.parse_results(out_path)
    assert pytest.approx(res["L31"], abs=0.01) == 2050.71  # oracle: OTS itself


@needs_bins
def test_run_1040_example_end_to_end(tmp_path):
    inp = tmp_path / "us1040_input.txt"
    shutil.copy(EXAMPLE_1040, inp)
    out_path = solver.run_solver(BIN_1040, inp)
    res = solver.parse_results(out_path)
    assert pytest.approx(res["L16"], abs=0.01) == 1848.00  # oracle: OTS itself


def test_run_solver_missing_binary_raises(tmp_path):
    inp = tmp_path / "in.txt"
    inp.write_text("Title:  X\n")
    with pytest.raises(FileNotFoundError):
        solver.run_solver(tmp_path / "nope", inp)
