"""tests/test_connectors_offline.py — hermetic tests, no network.

Contract checks that don't need live instances:
- firefly summarize_by_tag_prefix math (mapped/unmapped buckets)
- taxengine template_path finds the vendored OTS template
- taxengine write_ots_input preserves template structure + sets year
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from connect.firefly import summarize_by_tag_prefix  # noqa: E402
from taxengine import engine  # noqa: E402


def test_summarize_mapped_and_unmapped():
    txs = [
        {"amount": "10.00", "tags": ["sc:advertising"], "category": "x"},
        {"amount": "2.50", "tags": ["sc:supplies", "other"], "category": None},
        {"amount": "7.25", "tags": [], "category": None},
        {"amount": None, "tags": [], "category": None},
    ]
    out = summarize_by_tag_prefix(txs)
    assert out["mapped_by_line"] == {"advertising": 10.0, "supplies": 2.5}
    assert out["unmapped_total"] == 7.25
    assert out["unmapped_count"] == 2


def test_unmapped_includes_non_sc_tags():
    txs = [{"amount": "5.00", "tags": ["personal"], "category": None}]
    out = summarize_by_tag_prefix(txs)
    assert out["mapped_by_line"] == {}
    assert out["unmapped_total"] == 5.0


def test_template_found_for_2024():
    p = engine.template_path("US_1040", 2024)
    assert p.exists() and "US_1040" in str(p)


def test_template_missing_year_raises():
    try:
        engine.template_path("US_1040", 2099)
    except FileNotFoundError:
        return
    raise AssertionError("expected FileNotFoundError for far-future year")


def test_write_input_copies_template_sets_year_preserves_lines(tmp_path):
    """Engine path rewritten (run_year does template->write_input->solve);
    contract unchanged: template copied, Title year set, L1a survives."""
    from taxengine import otsfile

    dst = tmp_path / "US_1040_2024.txt"
    wrote = otsfile.write_input(
        engine.template_path("US_1040", 2024),
        dst,
        {"Status": "Single", "S1_3": 0.0},
        allow_negative_keys={"S1_3"},
    )
    text = Path(wrote).read_text()
    assert f"US Federal 1040 Tax Form - {2024}" in text
    # template structure preserved: L1a line still present
    assert "L1a" in text
