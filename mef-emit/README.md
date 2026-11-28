# mef-emit/ — IRS MeF XML emitter (Java 21 + JAXB)

Status: skeleton only; activation gated on founder fork F1 (filing path).

- XSDs: IRS publishes MeF tax packages per form year (1040 family incl.
  schedules and 1040-X). Download, checksum, and vendor under
  src/main/xsd/<form-year>/. Vendor location to be confirmed against the
  IRS MeF pages before first build (NOT yet verified this session).
- Codegen: JAXB xjc at build time (maven plugin), never hand-edit
  generated classes.
- Output: validated IRS MeF submission XML per return + manifest.
- Validation: XML Schema validation + IRS business-rules check is a
  separate, later work item (ATS test scenarios required for F1 Option A).
