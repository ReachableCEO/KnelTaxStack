# Open forks — founder decisions required
Status: OPEN (blocking specific workstreams, not the scaffold)
Date: 2026-11-27

## F1 — Filing path (the big one)
The IRS does not accept self-prepared returns transmitted directly by a
taxpayer's own code unless you are an authorized e-file provider.

- Option A (recommended): Software-developer + transmitter provider status in
  your own name (sole proprietor is fine). EFIN via e-Services e-file
  application; Livescan fingerprints (unless licensed CPA/EA/attorney);
  suitability check; up to 45 days; then A2A transmitter testing before any
  live transmission. Fully FLOSS stack end-to-end, you are your own filer.
  Risk: multi-month IRS process; ATAAP test regime is serious work.
- Option B: Generate valid MeF XML now, transmit through an existing licensed
  provider/transmitter service. Faster to a filed return; your data transits
  a third party; not fully "your own institutional filer".
- Option C: Paper filing everywhere. Zero approval friction, but no e-file at
  all, and 1040-X paper covers only TY2022-2025 for the amended path.

Decision needed: A, B, or C (or A with B as bridge for TY2025 season).

## F2 — Amendment priority
- TY2022 1040-X: paper-only, and the refund window (3-year rule) closed in
  April 2026 — filing now can fix tax but not recover a refund. [Speculation
  on exact date; rule standard.]
- TY2025 1040-X: e-fileable now; refund corrections still fully recoverable.
- Recommendation: TY2025 e-file path first (value + proves the pipeline);
  TY2022 paper kit second (cheap: PDF gen + workpapers, no IRS approval).

## F3 — Language split
Java (JAXB/xjc) for MeF schema emission only; Python for connectors, tax
engine orchestration, OTS wiring. Rationale in ADR-0001. Sign-off needed.

## F4 — "Family office traders"
Unidentified. Needed: what it is (broker? aggregator? internal tool?), and
its export format (CSV? TXF? OFX?) for Form 8949/Schedule D generation.
Cannot scaffold the Schedule D connector without this.

## F5 — Governance (this repo's CI gate)
Repo carries a D34 author-class gate: PRs to main/release must be authored by
`techcompliance-builder-ic` per registry/lane-chain-map.tsv (enforce mode).
Your ruling says this is your own project under reachableceo. The gate is
in-repo and mechanical — I will not silently edit the registry to make me
pass. Options:
- F5a (recommended): change the KNELTaxStack row to reachableceo with a
  documented exception note; PR the change like anyone else.
- F5b: keep the gate, author PRs as techcompliance-builder-ic (violates your
  identity ruling).
- F5c: remove the workflow from this repo (it is your personal repo; the map
  row then just goes stale in the org registry — flag to whoever owns D34).
