"""taxengine/mapping.py — Firefly III sc: tag buckets -> OTS Sch C line keys.

Line keys verified against the vendored OTS 2024 Sch C template (and
asserted against it in tests/test_mapping.py — any upstream key rename
breaks CI before it can produce a wrong return).

IRS Schedule C (2024) expense lines: L8 advertising, L9 car/truck
(non-mileage), L10 commissions, L11 contract labor, L12 depletion,
L13 depreciation/179, L14 employee benefits, L15 insurance (non-health),
L16a/b interest, L17 legal/professional, L18 office, L19 retirement,
L20a/b rent-lease, L21 repairs, L22 supplies, L23 taxes/licenses,
L24a travel, L24b deductible meals (50%), L25 utilities, L26 wages.
Bridge (1040 side): S1_3 Schedule 1 line 3 'Business income/loss (Sched C)'.
OTS binaries do NOT chain automatically (verified in C source) — the engine
copies Sch C L31 into 1040 S1_3 explicitly.
"""
from __future__ import annotations

SC_TAG_TO_LINE: dict[str, str] = {
    "advertising": "L8",
    "ads": "L8",
    "car-truck": "L9",
    "commissions": "L10",
    "contract-labor": "L11",
    "contractor": "L11",
    "depletion": "L12",
    "depreciation": "L13",
    "sec179": "L13",
    "employee-benefits": "L14",
    "insurance": "L15",
    "interest-mortgage": "L16a",
    "interest-other": "L16b",
    "legal-professional": "L17",
    "legal": "L17",
    "office": "L18",
    "retirement": "L19",
    "pension": "L19",
    "rent-vehicles": "L20a",
    "rent-property": "L20b",
    "repairs": "L21",
    "supplies": "L22",
    "taxes-licenses": "L23",
    "travel": "L24a",
    "meals": "L24b",
    "utilities": "L25",
    "wages": "L26",
}

US1040_BRIDGE_LINES: dict[str, str] = {
    "sched_c_net_profit": "S1_3",
}

NEGATIVE_ALLOWED_LINES: frozenset[str] = frozenset({"S1_3", "L31", "L1", "L2", "L6"})


def map_summary(transactions: list[dict]) -> dict:
    """Bucket sc:-tagged transactions into OTS line keys.

    Returns lines (mapped sums), unmapped_tags (sc:* with no mapping —
    flagged, never dropped), unmapped_untagged_total (spend with no sc: tag).
    """
    lines: dict[str, float] = {}
    unmapped_tags: dict[str, float] = {}
    untagged = 0.0
    untagged_count = 0
    for tx in transactions:
        amount = abs(float(tx["amount"])) if tx.get("amount") is not None else 0.0
        tags = [t for t in (tx.get("tags") or []) if t and t.startswith("sc:")]
        if not tags:
            untagged += amount
            untagged_count += 1
            continue
        for tag in tags:
            bucket = tag[len("sc:"):]
            line = SC_TAG_TO_LINE.get(bucket)
            if line is None:
                unmapped_tags[bucket] = round(unmapped_tags.get(bucket, 0.0) + amount, 2)
            else:
                lines[line] = round(lines.get(line, 0.0) + amount, 2)
    return {
        "lines": lines,
        "unmapped_tags": unmapped_tags,
        "unmapped_untagged_total": round(untagged, 2),
        "unmapped_untagged_count": untagged_count,
    }
