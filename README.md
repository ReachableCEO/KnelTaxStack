# KnelTaxStack


All bits related to our self hosted tax prep/filing stack

As of 8/1/2025 i have the path figured out pre OpenFIle:

1) use paperless api to make a report of each years expenses ( i need todo some setup in paperless for the schedule c categories of course) which I will document in this repo
2) use dolibar api to make a report of each years income (pulling from a list of instances) 
3) store a summary sheet of expenses in dolibar 
4) push relevant data into the appropriate ots text files and call appropriate ots programs to produce pdfs

Claude Code can easily write all the code for the above

What I don't know is what OpenFile expects as an input. It's not clear from it's docs at a first glance. 
Hmmm...

---

## Stack plan (as of 2026-11-27) — appended by KNELTaxStack scaffold, original plan above preserved

### Layout
- connect/          Python connectors (firefly, dolibarr, paperless)
- taxengine/        orchestration: tax-year runs, OTS wiring, PDF assembly
- mef-emit/         Java 21 + JAXB MeF XML emitter (XSD-driven) [forks F1/F3]
- ots/              OpenTaxSolver C source build (Docker) + input templates
- compose/          docker-compose stacks (apps + dev tooling)
- docs/             ADRs, decisions, runbooks
- TaxForms/, TaxInstructions/  IRS PDFs (2022-2024 vendored)
- TaxSoftware/      vendored OpenTaxSolver 22.07 (2024 forms)

### Status (2026-11-27)
- Scaffold + connectors skeleton in progress; no live data connected yet.
- MeF facts verified in docs/adr/ADR-0001-mef-architecture.md.
- Open founder forks: docs/decisions/OPEN-FORKS.md (F1-F5).
