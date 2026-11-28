"""taxengine/solver.py — run vendored OTS binaries, parse their results.

Conventions verified against the 2024 binaries themselves:
  - Invocation: <binary> <input-file>; on success the binary writes
    '<input-stem>_out.txt' next to the input and returns rc=0.
  - Out lines: 'KEY = VALUE[<TAB><TAB>Label]' (echoed inputs first,
    computed lines later; later duplicate KEY wins when parsing).
"""
from __future__ import annotations

import re
from pathlib import Path
from subprocess import STDOUT, CompletedProcess, run

_RESULT_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_.]*)\s*=\s*(-?[\d,]+\.?\d*)")


def run_solver(binary: Path, input_path: Path, timeout: int = 180) -> Path:
    """Run one OTS solver; return the out-file path. Fail loud on rc != 0."""
    binary = Path(binary)
    if not binary.exists():
        raise FileNotFoundError(f"OTS binary not built: {binary}")
    proc: CompletedProcess = run(
        [str(binary), str(input_path)],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    log_path = Path(input_path).with_suffix(".solver.log")
    log_path.write_text(
        f"rc={proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
    if proc.returncode != 0:
        raise RuntimeError(f"OTS rc={proc.returncode}; see {log_path}")
    out_path = Path(str(input_path).removesuffix(".txt") + "_out.txt")
    if not out_path.exists():
        raise RuntimeError(f"OTS reported success but wrote no {out_path}")
    return out_path


def parse_results(out_path: Path) -> dict[str, float]:
    """'KEY = VALUE [Label]' -> {KEY: float}; later duplicate keys win."""
    results: dict[str, float] = {}
    for raw in Path(out_path).read_text().splitlines():
        m = _RESULT_RE.match(raw)
        if m:
            results[m.group(1)] = float(m.group(2).replace(",", ""))
    return results
