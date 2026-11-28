"""taxengine otsfile: template-line writer — RED tests first.

Contract: 'Key<TAB>value<TAB>; { comment }' syntax (verified against vendored
OTS 2024 templates). Every function here validates keys against the template
itself — no invented line keys anywhere in the pipeline.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from taxengine import otsfile  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
SC_TEMPLATE = FIXTURES / "mini_US_1040_Sched_C_template.txt"
US1040_TEMPLATE = FIXTURES / "mini_US_1040_template.txt"


def test_template_keys_found():
    keys = otsfile.template_keys(SC_TEMPLATE)
    assert keys == {"L1", "L8", "L22", "L25", "L26", "YourName"}


def test_set_line_writes_value_and_preserves_comment():
    out = otsfile.set_line(SC_TEMPLATE.read_text(), "L8", 456.78)
    line = next(l for l in out.splitlines() if l.startswith("L8"))
    assert line.startswith("L8\t456.78")
    assert "{ Advertising }" in line  # comment must survive


def test_set_line_unknown_key_raises():
    try:
        otsfile.set_line(SC_TEMPLATE.read_text(), "L99", 1)
    except KeyError:
        return
    raise AssertionError("unknown key must raise KeyError, never write")


def test_set_line_rejects_negative_money():
    import pytest

    with pytest.raises(ValueError):
        otsfile.set_line(SC_TEMPLATE.read_text(), "L8", -5)


def test_set_line_allows_negative_when_explicit():
    """Loss lines (S1_3, L31) are legitimately negative — explicit opt-in."""
    out = otsfile.set_line(
        US1040_TEMPLATE.read_text(), "S1_3", -1234.5, allow_negative=True
    )
    assert "S1_3\t-1234.50" in out


def test_set_line_preserves_all_other_lines():
    """Regression: set_line once DROPPED every non-target line (only the
    rewritten line survived) — presence assertions can't catch destruction,
    so assert line count + verbatim sibling survival."""
    text = US1040_TEMPLATE.read_text()
    before = text.splitlines()
    out = otsfile.set_line(text, "Status", "Single").splitlines()
    assert len(out) == len(before)
    sibling = next(l for l in before if l.startswith("L1a"))
    assert sibling in out


def test_write_input_multiple_keys_preserves_template():
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        dst = Path(td) / "two_keys.txt"
        wrote = otsfile.write_input(
            US1040_TEMPLATE,
            dst,
            {"Status": "Single", "S1_3": 0.0},
            allow_negative_keys={"S1_3"},
        )
        text = Path(wrote).read_text()
    before = US1040_TEMPLATE.read_text().splitlines()
    assert len(text.splitlines()) == len(before)
    assert "S1_3\t0.00" in text
    assert next(l for l in before if l.startswith("L1a")) in text.splitlines()


def test_set_line_replaces_defaulted_value_without_duplicating():
    """Regression: lines with a shipped default (Status Single, Dependents 0)
    kept the OLD value after the new one -> 'KEY\tNEW\tOLD {cmt}'. OTS's C
    parser is a strict token stream and rejects that. After rewrite, what
    follows the new value must be only a comment or end-of-line."""
    out = otsfile.set_line(US1040_TEMPLATE.read_text(), "Status", "Single")
    line = next(l for l in out.splitlines() if l.startswith("Status"))
    parts = line.split("\t")
    rest = parts[2] if len(parts) > 2 else ""
    assert rest == "" or rest[0] in "{;", f"old value leaked into line: {line!r}"


def test_set_line_rounds_to_cents():
    out = otsfile.set_line(SC_TEMPLATE.read_text(), "L22", 10.555)
    line = next(l for l in out.splitlines() if l.startswith("L22"))
    assert "10.56" in line  # banker's-bug guard: must round half-away


def test_answer_lines_y_n_na():
    out = otsfile.set_line(
        SC_TEMPLATE.read_text(), "YourName", "Test Business"
    )
    line = next(l for l in out.splitlines() if l.startswith("YourName"))
    assert "Test Business" in line


def test_us1040_schedule1_link_line():
    """1040 S1_3 must be writable (Sch C net-profit handshake line)."""
    out = otsfile.set_line(US1040_TEMPLATE.read_text(), "S1_3", 2050.71)
    assert "S1_3\t2050.71" in out
