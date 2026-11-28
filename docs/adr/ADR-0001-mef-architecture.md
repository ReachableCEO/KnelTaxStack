# KNELTaxStack — Architecture Decision Record 0001
Status: PROPOSED (founder decision pending on F1/F2/F3)
Date: 2026-11-27

## Verified IRS facts (checked live 2026-11-27 from this session)
- Form 1040-X may be e-filed ONLY for the current year plus two prior tax
  periods. Source: https://www.irs.gov/forms-pubs/about-form-1040x
  In Nov 2026 that window is TY2025 and TY2024. TY2022 amendment = PAPER ONLY.
- Paper Form 1040-X currently covers tax years 2022 through 2025.
  Source: IRS Form 1040-X instructions (Rev. Dec 2025), i1040x.pdf.
- Refund claims for TY2022 hit the IRC 6511 3-year lookback in April 2026;
  a TY2022 amendment can still change tax, but refund recovery is time-barred.
  [Speculation on exact cutoff date; statutory rule is standard.]
- Becoming an authorized e-file provider: e-Services account -> e-file
  application (firm info, Principals/Responsible Officials, provider option
  e.g. ERO = Electronic Return Originator) -> Livescan fingerprinting if the
  Principal is not a licensed attorney/CPA/enrolled agent -> IRS suitability
  check (credit, tax compliance, criminal background, prior e-file
  non-compliance) -> EFIN (Electronic Filing Identification Number); up to
  45 days. Source: https://www.irs.gov/e-file-providers/become-an-authorized-e-file-provider
  (page reviewed 2026-03-05 per page footer).
- OpenTaxSolver computes and prints; it produces paper-form output, not
  IRS MeF XML. Vendored in-repo: TaxSoftware/OpenTaxSolver2024_22.07_mswin.
- ustaxes/UsTaxes (open-source 1040 filer): active, pushed 2026-11-26;
  supports TY2020-2025, W2/1099-INT/DIV/B/DA, schedules incl. B/D/E, F8949,
  8889/8959/8960, credits. Reference implementation, not a library.
  Source: https://github.com/ustaxes/UsTaxes (GitHub API, live check).
- A2A direct-to-IRS transmission details (ATAAP testing, ETIN, endpoint spec):
  NOT YET VERIFIED this session. Prior-knowledge basis: A2A is the MeF channel
  for software to transmit directly to IRS; ATAAP = the IRS assurance testing
  process required to use it; firm/ETIN-based; candidate page
  irs.gov "Modernized e-File" section under Tax Pros. TREAT AS UNPROVEN.

## Founder's question, answered
"I presume you'll be using Java? Pulling xsd files?"
- Java is the RIGHT default for a MeF client: JAXB (xjc) on IRS MeF XSDs is
  the standard commercial pattern; no known open-source Java MeF client
  exists to inherit. [Speculation: prior knowledge; nobody has published one.]
- RECOMMENDED SPLIT (Java where it pays, Python everywhere else):
  - mef-emit (Java 21 + JAXB): XSD -> classes at build time via xjc,
    validates against IRS schemas, emits submission manifest + XML.
  - connectors + taxengine in Python 3.12: fast iteration, requests against
    Firefly III / Dolibarr / Paperless-ngx APIs, OTS text-file writer,
    OTS runner (repo has the C source to build in Docker), PDF assembly.
  - XSDs are pulled from IRS MeF tax-package downloads per form year and
    vendored under mef-emit/src/main/xsd/<form-year>/ — pinned, versioned,
    license-checked. NOT yet verified where IRS hosts current-year bundles.

## Amendment paths (F2)
- TY2025, TY2024: 1040-X e-file path (MeF XML via mef-emit; transmission
  depends on F1).
- TY2022: paper-only. Stack generates fillable PDF 1040-X + workpapers,
  print/mail. No e-file exists for it; any vendor claiming otherwise is wrong.

## Open forks for founder (see docs/decisions/OPEN-FORKS.md)
F1 filing path (provider status vs consumer-software rail)
F2 amendment priority (TY2022 paper kit now vs TY2025 e-file first)
F3 language split sign-off (Java+Python hybrid as above)
F4 "family office traders" identity + broker export format (Schedule D)
