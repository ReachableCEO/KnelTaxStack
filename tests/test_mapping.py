"""taxengine mapping: firefly sc: tags -> OTS Sch C keys — RED tests first.

Design law (ADR-0001 spirit): a mapped key must exist in the real vendored
OTS template. Tests below import the REAL vendored Sch C template, so any
upstream key rename breaks CI here before it can produce a wrong return.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from taxengine import mapping  # noqa: E402
from taxengine import otsfile  # noqa: E402

REPO_P = Path(REPO)
REAL_SC_TEMPLATE = (
    REPO_P
    / "TaxSoftware/OpenTaxSolver2024_22.07_mswin/tax_form_files"
    / "US_1040_Sched_C/US_1040Sched_C_2024_template.txt"
)
REAL_1040_TEMPLATE = (
    REPO_P
    / "TaxSoftware/OpenTaxSolver2024_22.07_mswin/tax_form_files"
    / "US_1040/US_1040_template.txt"
)


def test_sc_map_keys_exist_in_real_template():
    real = otsfile.template_keys(REAL_SC_TEMPLATE)
    bad = {k: v for k, v in mapping.SC_TAG_TO_LINE.items() if v not in real}
    assert not bad, f"mapped keys absent from real Sch C template: {bad}"


def test_s1040_bridge_keys_exist_in_real_template():
    real = otsfile.template_keys(REAL_1040_TEMPLATE)
    for key in mapping.US1040_BRIDGE_LINES.values():
        assert key in real, f"bridge key {key} absent from real 1040 template"


def test_well_known_bucket():
    assert mapping.SC_TAG_TO_LINE["advertising"] == "L8"
    assert mapping.SC_TAG_TO_LINE["supplies"] == "L22"
    assert mapping.SC_TAG_TO_LINE["utilities"] == "L25"
    assert mapping.SC_TAG_TO_LINE["contract-labor"] == "L11"
    assert mapping.SC_TAG_TO_LINE["legal-professional"] == "L17"


def test_map_summary_basic():
    txs = [
        {"amount": "100.00", "tags": ["sc:advertising"]},
        {"amount": "5.00", "tags": ["sc:supplies"]},
        {"amount": "9.00", "tags": ["sc:unknown-bucket"]},
        {"amount": "3.00", "tags": []},
    ]
    out = mapping.map_summary(txs)
    assert out["lines"] == {"L8": 100.0, "L22": 5.0}
    assert out["unmapped_tags"] == {"unknown-bucket": 9.0}
    assert out["unmapped_untagged_total"] == 3.0


def test_map_summary_sums_same_line():
    txs = [
        {"amount": "10.00", "tags": ["sc:advertising"]},
        {"amount": "1.25", "tags": ["sc:ads"]},  # alias, same line
    ]
    out = mapping.map_summary(txs)
    assert out["lines"]["L8"] == 11.25


def test_all_expense_lines_covered():
    """Every Sch C expense line (L8-L26 incl. split lines) has >=1 tag."""
    expected = {
        "L8", "L9", "L10", "L11", "L12", "L13", "L14", "L15",
        "L16a", "L16b", "L17", "L18", "L19", "L20a", "L20b",
        "L21", "L22", "L23", "L24a", "L24b", "L25", "L26",
    }
    assert set(mapping.SC_TAG_TO_LINE.values()) == expected
