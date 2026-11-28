# connect/ — source-system connectors

Python 3.12, stdlib-first (requests only where needed). Each connector
reads a source system's REST API and emits a normalized yearly JSON
extract under taxengine/runs/<year>/extracts/.

- firefly.py    Firefly III: transactions -> expense categories by tax year
- dolibarr.py   Dolibarr: invoices -> income by tax year (multi-instance)
- paperless.py  Paperless-ngx: documents by tag/type -> evidence bundle
                (Schedule C receipts, broker statements)

Auth via environment variables only. No tokens in this repo.
Contract per connector: see connect/CONTRACT.md (TODO).
