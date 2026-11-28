# ots/ — OpenTaxSolver build + input conventions

- Source of truth: vendored C source under TaxSoftware/OpenTaxSolver2024_22.07_mswin/src
- Build: docker compose -f compose/docker-compose.dev.yml build ots (binaries land in ots/build/)
- Input syntax: read the vendored templates before writing any input. Lines look like `L1a <amount> ;` with `Title:` header; templates live in tax_form_files/<FORM>/
- Rule: no input file is written by engine.py without the corresponding template present and reviewed. No invented line keys.
