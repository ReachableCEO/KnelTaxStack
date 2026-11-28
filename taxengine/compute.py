"""ComputeEngine selection + OTS-legacy wrapper — green implementation.

Redmine #1489. ADR of record:
https://community.turnsys.com/t/topic/702

Contract:
- ComputeResult carries lines, diagnostics, engine_id, engine_version.
- OtsLegacyEngine wraps taxengine.engine.run_year UNCHANGED (no numeric
  behavior change) and emits a DeprecationWarning diagnostic on every
  result. OTS is deprecated by founder ruling; MeF is the target.
- MefEmitEngine FAILS CLOSED (MeFNotAvailableError naming the SOR gate)
  until IRS SOR schema packages are vendored with checksums. It never
  silently falls back to OTS.
- select_engine() resolves KNEL_COMPUTE_ENGINE at selection time
  (startup); unknown values raise ValueError — fail closed early.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from taxengine import engine  # noqa: E402

ENGINE_ENV = "KNEL_COMPUTE_ENGINE"
DEFAULT_ENGINE_ID = "ots-legacy"

# Bumped only when the wrapper's own behavior changes (never when the
# underlying OTS pipeline changes — that is the pipeline's own concern).
OTS_LEGACY_VERSION = "1.0.0"
MEF_EMIT_VERSION = "0.0.0-unavailable"


class MeFNotAvailableError(RuntimeError):
    """Raised by MefEmitEngine until IRS SOR schemas are vendored.

    This is a FOUNDER-ACTION gate, not a code defect: see Redmine #1490
    (e-file application -> e-Services SOR mailbox -> vendored XSDs with
    checksums under mef-emit/src/main/xsd/<form-year>/).
    """


@dataclass
class ComputeResult:
    """Everything a compute run must disclose. A tax result that cannot
    name its engine is a defect (ADR topic 702)."""

    lines: dict[str, dict[str, Any]]
    diagnostics: list[str] = field(default_factory=list)
    engine_id: str = ""
    engine_version: str = ""


class ComputeEngine:
    """Interface. Subclasses compute a tax year and return a ComputeResult."""

    engine_id: str = ""
    engine_version: str = ""

    def compute(
        self,
        year: int,
        forms_input: dict[str, Any] | None = None,
        out_dir: str = "taxengine/runs",
        offline: bool = False,
    ) -> ComputeResult:
        raise NotImplementedError

    def run_year(self, year: int, out_dir: str, offline: bool) -> Path:
        """Run and persist artifacts (delegates to the legacy pipeline)."""
        raise NotImplementedError


class OtsLegacyEngine(ComputeEngine):
    """Wraps the existing OTS pipeline unchanged.

    Adds ONLY: engine identity + deprecation diagnostics on every result.
    Deprecation is disclosed per-run, in the manifest, forever, until the
    MeF engine replaces it (retirement = replacement event, ADR 702).
    """

    engine_id = "ots-legacy"
    engine_version = OTS_LEGACY_VERSION

    def compute(
        self,
        year: int,
        forms_input: dict[str, Any] | None = None,
        out_dir: str = "taxengine/runs",
        offline: bool = False,
    ) -> ComputeResult:
        run_dir = self.run_year(year, out_dir, offline)
        manifest = _read_manifest(run_dir, year)
        return ComputeResult(
            lines={
                "sched_c": manifest.get("results", {}).get("sched_c", {}),
                "us_1040": manifest.get("results", {}).get("us_1040", {}),
                "bridge": manifest.get("bridge", {}),
            },
            diagnostics=_ots_deprecation_diagnostics(year),
            engine_id=self.engine_id,
            engine_version=self.engine_version,
        )

    def run_year(self, year: int, out_dir: str, offline: bool) -> Path:
        return engine.run_year(year, out_dir=out_dir, offline=offline)


class MefEmitEngine(ComputeEngine):
    """FAIL-CLOSED stub. Never silently falls back to OTS.

    Becomes real only after: e-file application (founder, #1490) -> SOR
    packages vendored WITH checksums -> xjc codegen (irs-vendor profile)
    -> emitter implementation. See ADR topic 700 for the provenance law.
    """

    engine_id = "mef-emit"
    engine_version = MEF_EMIT_VERSION

    def compute(
        self,
        year: int,
        forms_input: dict[str, Any] | None = None,
        out_dir: str = "taxengine/runs",
        offline: bool = False,
    ) -> ComputeResult:
        raise MeFNotAvailableError(
            "mef-emit is not available: IRS MeF schemas (1040 family) are "
            "distributed ONLY via the e-Services Secure Object Repository "
            "(SOR) mailbox, which requires an active e-file application "
            "(software-developer provider option). This is a founder "
            "action — see Redmine #1490 and ADR "
            "https://community.turnsys.com/t/topic/700. Third-party XSD "
            "mirrors are rejected (untrusted provenance for a filing "
            "stack). No fallback to ots-legacy is performed, by design."
        )


_ENGINES: dict[str, type[ComputeEngine]] = {
    OtsLegacyEngine.engine_id: OtsLegacyEngine,
    MefEmitEngine.engine_id: MefEmitEngine,
}


def select_engine(env: dict[str, str] | None = None) -> ComputeEngine:
    """Resolve KNEL_COMPUTE_ENGINE at selection time (startup).

    Unknown values fail closed HERE, not at first compute. Default is
    ots-legacy (disclosed in every result/manifest as engine_id).
    """
    source = os.environ if env is None else env
    chosen = source.get(ENGINE_ENV, DEFAULT_ENGINE_ID)
    cls = _ENGINES.get(chosen)
    if cls is None:
        raise ValueError(
            f"unknown {ENGINE_ENV}={chosen!r}; valid: {sorted(_ENGINES)}"
        )
    return cls()


def _ots_deprecation_diagnostics(year: int) -> list[str]:
    return [
        "DeprecationWarning: computed by ots-legacy (OpenTaxSolver); OTS "
        f"is deprecated for TY{year} — MeF is the target engine. See ADR "
        "https://community.turnsys.com/t/topic/702 and Redmine #1489/#1490."
    ]


def _read_manifest(run_dir: Path, year: int) -> dict[str, Any]:
    import json

    mpath = Path(run_dir) / "manifest.json"  # run_dir already ends with <year>
    if not mpath.exists():
        raise RuntimeError(f"engine produced no manifest at {mpath}")
    return json.loads(mpath.read_text())
