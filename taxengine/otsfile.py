"""taxengine/otsfile.py — write values into OpenTaxSolver template files.

Verified input syntax (vendored OTS 2024 templates, read not recalled):
  'Key<TAB>value<TAB>; { comment }'  e.g.  'L8\t456.78\t { Advertising }'
Blank template lines are 'Key<TAB><TAB>{ comment }' or bare 'Key'.

Rules encoded here:
  - Keys are validated against the template itself; an unknown key raises
    KeyError and nothing is written. No invented line keys, ever.
  - Money values round HALF-UP to cents (Python round() is banker's
    rounding — wrong for tax math) and are written with 2 decimals.
  - Negative money is refused unless allow_negative=True (loss lines
    like 1040 S1_3 / Sch C L31 legitimately carry losses).
  - Comments in the template are preserved byte-for-byte on all
    untouched lines and kept (suffix) on written lines.
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

# 'L8', 'S1_3', 'YourName:', 'Fmethod:' etc. — key = first token, optional
# trailing ':' stripped. Key may end at line end (bare 1040 keys like 'L1a')
# or be followed by whitespace. Title: is file metadata, not a writable key.
_KEY_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_&+()/]*:?)(\s|$)")
_NON_KEYS = {"Title"}


def _norm(key: str) -> str:
    return key[:-1] if key.endswith(":") else key


def _comment_of(raw: str, keylen: int) -> str:
    """Comment part of a template line ('{ ... }' or '; ...'), else ''.
    The old VALUE is never reused: template lines can ship defaults
    ('Status Single {cmt}') and the OTS C parser is a strict token
    stream — a stale value after the new one desyncs it (hard error)."""
    rest = raw[keylen:]
    for i, ch in enumerate(rest):
        if ch in "{;":
            return rest[i:].strip()
    return ""


def template_keys(path: Path) -> set[str]:
    """Every writable key the template exposes (comments stripped)."""
    keys: set[str] = set()
    for raw in Path(path).read_text().splitlines():
        m = _KEY_RE.match(raw)
        if m and _norm(m.group(1)) not in _NON_KEYS:
            keys.add(_norm(m.group(1)))
    return keys


def set_line(
    text: str,
    key: str,
    value: float | int | str,
    allow_negative: bool = False,
) -> str:
    """Return template text with `key` set to `value`.

    Raises KeyError if the key does not exist in this template (fail-closed:
    a typo must never silently produce a wrong return).
    """
    written = False
    out: list[str] = []
    target = _norm(key)
    seen: set[str] = set()
    for raw in text.splitlines():
        m = _KEY_RE.match(raw)
        if (
            m
            and _norm(m.group(1)) == target
            and target not in _NON_KEYS
            and not written
        ):
            if isinstance(value, (int, float)):
                d = Decimal(str(value)).quantize(Decimal("0.01"), ROUND_HALF_UP)
                if d < 0 and not allow_negative:
                    raise ValueError(f"{key}: negative money needs allow_negative")
                sval = f"{d:.2f}"
            else:
                sval = str(value)
            comment = _comment_of(raw, len(m.group(1)))
            if comment:
                out.append(f"{m.group(1)}\t{sval}\t{comment}")
            else:
                out.append(f"{m.group(1)}\t{sval}")
            written = True
        else:
            out.append(raw)
            if m:
                seen.add(_norm(m.group(1)))
    if not written and target not in seen:
        raise KeyError(f"key {key!r} not present in template; nothing written")
    return "\n".join(out) + "\n"


def write_input(
    template: Path,
    out_path: Path,
    values: dict[str, float | int | str],
    title: str | None = None,
    allow_negative_keys: set[str] | None = frozenset({"S1_3"}),
) -> Path:
    """Apply many values to a template, atomically-ish, once.

    Every key is validated against the template first; a single bad key
    aborts the whole write (no partial return files on disk).
    """
    text = Path(template).read_text()
    keys = template_keys(template)
    bad = [k for k in values if _norm(k) not in keys]
    if bad:
        raise KeyError(f"keys not in template {template.name}: {sorted(bad)}")
    allow = allow_negative_keys or set()
    for k, v in values.items():
        text = set_line(text, k, v, allow_negative=k in allow)
    if title:
        out: list[str] = []
        replaced = False
        for line in text.splitlines():
            if line.startswith("Title:"):
                line = f"Title:  {title}"
                replaced = True
            out.append(line)
        text = "\n".join(out) + "\n"
        if not replaced:
            raise KeyError("template has no Title: line to set")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text)
    return out_path
