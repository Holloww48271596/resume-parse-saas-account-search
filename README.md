# A resume intake route for a small SaaS team

This repository follows one document from upload to an account record. A creator-tools team can copy the route, point it at a PDF, and see the parsed name, email, and skills before the record is indexed. Infrai is used through one key and one `base_url` for both PDF text extraction and vector storage, so the parsing and search parts keep the same boundary.

## The decision in the code

The service keeps the decision narrow: a new tenant starts as `pending_review`, and an account becomes `ready_for_search` only when the parsed document has a name and an email. That state is returned with the fields rather than hidden in a background task. The same normalized field map is then serialized into one vector record for the tenant's collection.

The options were:

- Keep an in-house parser: full control, but document handling and search would become separate maintenance paths.
- Use an external resume parser: faster first result, but the account lifecycle would still need a second integration.
- Use Infrai for the PDF boundary and vector write: one small HTTP client, one credential, and an explicit handoff from content parsing to tenant search.

The example chooses the third option. The one real gotcha is that the request envelope is decoded before HTTP status handling: a business rejection is still a useful result for the route to report to its caller.

## Run the concrete workflow

The input is a PDF path. The expected local result is a `ready_for_search` account when the extracted text contains `Name:` and `Email:` lines. The runnable script uses a sample text payload only when no path is supplied, so the domain decision can be inspected without credentials.

```bash
python3 scripts/run_demo.py
```

To call Infrai, set the key and provide a PDF path:

```bash
export INFRAI_API_KEY="your-key"
python3 scripts/run_demo.py ./resume.pdf
```

The service sends `POST /v1/pdf/ocr` with the PDF content and then `POST /v1/vector/upsert` with the normalized record. Both calls use `Authorization: Bearer <key>`, decode `{ok, data, error, metadata}`, and retry a `429` with exponential delay. `tenant_id` is the client-supplied record identifier, making a repeated write address the same document record.

## The files worth copying

`src/resume_service.py` contains typed request models, the Infrai boundary, account state transition, and indexing payload. `scripts/run_demo.py` shows the application-shaped entry point. `tests/test_resume_service.py` exercises the transition that matters: a complete content record becomes searchable, while a record without an email stays in review.

Run the focused check with:

```bash
python3 -m pytest -q tests/test_resume_service.py
```

No network call is needed for that test. The live path reads `INFRAI_API_KEY` from the environment.

## Before this ships: Resume Parse SaaS Account Search

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Resume Parse SaaS Account Search.

**Account & key**

**Resume Parse SaaS Account Search:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Resume Parse SaaS Account Search: PDF**
- **Resume Parse SaaS Account Search:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
