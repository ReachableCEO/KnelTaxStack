# mef-emit/ — IRS MeF XML emitter (Java 21 + JAXB)

Status: skeleton only; activation gated on founder fork F1 (filing path).

## Schema sources — VERIFIED 2026-11-28 (supersedes earlier "not yet verified")
- The 1040-family MeF XML schemas (1040, 1040-NR, 1040-SS, 4868, 2350, 9465, 56)
  are NOT publicly downloadable. IRS distributes schema + business-rules packages
  ONLY through the e-Services Secure Object Repository (SOR) mailbox:
  - irs.gov release memo, TY2024 v5.5 (Sept 2025): "available for distribution
    through the registered user portal and your e-Services mailbox."
  - Requirement: active e-Services account + listing on an e-file application
    with provider option "software developer"; role = principal, responsible
    official, or delegated user with MeF authorities.
- Consequence: the same founder action that opens fork F1 (EFIN / e-file
  application path) also unlocks schema access. Registration lead time is
  unknown (speculative: weeks) — start early.
- Public MeF artifacts that ARE available without SOR: Pub 4164 (irs.gov/pub/
  irs-pdf/p4164.pdf, confirmed), MeF stylesheets page, MeF State and Trading
  Partners ICD (contains Send Submissions sample, section 4.3.1), ATS test
  scenarios page. Third-party GitHub mirrors of IRS XSDs exist but are
  UNTRUSTED provenance — not acceptable as the codegen source for a filing stack.
- When packages arrive: vendor under src/main/xsd/<form-year>/ with checksums.
- Codegen: JAXB xjc at build time (maven plugin), never hand-edit generated classes.
- Output: validated IRS MeF submission XML per return + manifest.
- Validation: XML Schema validation + IRS business-rules check is a separate,
  later work item (ATS test scenarios required for F1 Option A).
