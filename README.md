# Business Key Collision Assurance

**A full-stack data-governance and forensic reconciliation workbench for detecting unsafe business-key joins.** Two identifiers may look identical after cleaning yet refer to different legal entities, ledgers or record namespaces. This AI-assisted independent technical demo compares four matching policies, exposes every candidate, checks the declared key contract, and requires corroborating evidence before returning a candidate match. All records are entirely synthetic; no actual banking or customer linkage is performed.

## Application preview

Run the local app to see four side-by-side candidate paths, raw versus canonical identifiers, scope and witness evidence, editable test record, synthetic oracle and downloadable comparison. Actual app screenshots could not be captured here (local Chromium missing, cloud browser cannot reach shell loopback); none are fabricated. Optional `browser_qa.py` verifies the running app and saves genuine desktop/mobile screenshots on a machine with Playwright Chromium installed.

## Quickstart (Windows / Linux / macOS)

Python 3.10+:
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8768
```
Visit http://127.0.0.1:8768. Load "Valid leading-zero alias" or "Case-distinct opaque codes" to compare semantic requirements. Load "Valid but incorrect key" at row 0 to see a correct hold when the independent witness disagrees, then "Wrong key and false independent-witness assertion" to see a synthetic false link defeat the gate. Change the record fields and evaluate; edited records intentionally have no oracle. Export four candidate rows as CSV. Interactive API documentation at /docs.

```bash
python -m unittest -v
python keys.py > regenerated.json
# Optional: python -m pip install playwright
# python -m playwright install chromium
# With server running: python browser_qa.py
```

## Architecture and method

```text
Synthetic authoritative master (scope, contract, raw key, UID)
         -> separate indexed candidate maps
Fixture or edited inbound row + asserted provenance witness
         -> exact/raw | unsafe global first | unsafe scoped unique | strict contract
FastAPI /api/evaluate -> HTML interactive comparison / candidate list
         /api/export -> four-row CSV with context and reasons
         /api/benchmark -> frozen synthetic benchmark
```

POST /api/evaluate:
```json
{"scenario":"ordinary","seed":502,"row_id":0,"override":{"scope":"NORTH-ERP","kind":"numeric","raw":"0002","witness":"NORTH-ERP/numeric/01","witness_state":"independent"}}
```

Three illustrative ledger scopes, two identifier contracts, 24 UIDs per scope/contract = 144 base authoritative rows per seed. Numeric contract accepts ASCII digits, strips leading zeros (zero is represented as "0"); opaque contract accepts ASCII letters/digits/underscore/hyphen and preserves exact case and leading zeros. These are declared fictional data contracts, not generic normalization rules. Unknown scope/contract or invalid grammar holds. An opaque code in a real system might have different character rules. Preserve original raw value for investigation; never replace it with a cleaned key blindly.

Methods:
1. Exact raw scope + contract: unique raw candidate, may miss numeric aliases or match an incorrect but valid key.
2. Unscoped normalized first: NFKC, trim, casefold, remove leading zeros from digit-only text; selects first candidate in randomized master order (intentionally unsafe).
3. Scoped normalized unique: same normalization within scope/contract, abstains on ambiguous candidates; still changes opaque semantics and accepts prohibited fullwidth lookalikes.
4. Strict contract + witness: canonicalize only per declared contract, require exactly one authoritative UID within scope and contract, require asserted independent witness and exact UID concordance. A known shared or unknown witness holds. The app does not independently verify provenance; a lying or mistaken source assertion can still produce a false match. No actual master write or merge.

## Repeated synthetic benchmark

30 paired seeds 502–531 × nine scenarios × 144 inbound records = **38,880 scenario records**, each four method decisions; scenarios reuse seeded base rows, not independent external cases. Master order is permuted per seed. All outcomes compare candidate UID with planted original UID; holds are neither correct nor wrong matches. A wrong-key or shared-wrong scenario alters every third record (48 per seed), missing scope/Unicode lookalike/unknown witness likewise. Canonical duplicate inserts two numeric aliases per scope (six total) with distinct UID and sends affected records using the alias. Opaque collision replaces ordinary opaque identifiers with pairs differing only in case. In the shared-wrong scenario the witness falsely claims independence while using the wrong key's UID.

Each cell: correct / wrong / hold out of 4,320 records per scenario.

| Scenario | Exact scoped | Global first | Scoped normalized | Strict |
|---|---:|---:|---:|---:|
| Ordinary | 4320 / 0 / 0 | 1440 / 2880 / 0 | 4320 / 0 / 0 | 4320 / 0 / 0 |
| Numeric alias | 2160 / 0 / 2160 | 1440 / 2880 / 0 | 4320 / 0 / 0 | 4320 / 0 / 0 |
| Opaque collision | 4320 / 0 / 0 | 1080 / 3240 / 0 | 2160 / 0 / 2160 | 4320 / 0 / 0 |
| Canonical duplicate | 4140 / 180 / 0 | 1405 / 2915 / 0 | 4140 / 0 / 180 | 4140 / 0 / 180 |
| Missing scope | 2880 / 0 / 1440 | 1440 / 2880 / 0 | 2880 / 0 / 1440 | 2880 / 0 / 1440 |
| Confusable | 2880 / 0 / 1440 | 1440 / 2880 / 0 | 4320 / 0 / 0 | 2880 / 0 / 1440 |
| Wrong key | 2880 / 1440 / 0 | 967 / 3353 / 0 | 2880 / 1440 / 0 | 2880 / 0 / 1440 |
| Shared wrong | 2880 / 1440 / 0 | 967 / 3353 / 0 | 2880 / 1440 / 0 | 2880 / 1440 / 0 |
| Unknown witness | 4320 / 0 / 0 | 1440 / 2880 / 0 | 4320 / 0 / 0 | 2880 / 0 / 1440 |

The strict approach restores correct numeric aliases without silently merging case-distinct opaque keys; it prevents 1,440 wrong links with a genuinely concordant/discordant independent UID witness in the wrong-key stress. It deliberately holds 1,440 confusable rows even where unsafe normalization happened to match the synthetic oracle, because contract validity is a separate evidence requirement. When the witness is actually derived from the wrong key but falsely asserted independent, the strict policy still makes all 1,440 false links. The test does not establish that no other false links exist in real data.

## Validation and limitations

Unit tests exercise key grammar, leading zeros, Unicode confusables, scope, duplicate authoritative UID, canonical collisions, witness disagreement, no oracle for edits and CSV formula mitigation. Independent SQLite parameterized candidate queries verify the Python indexing results across all nine scenario fixtures. API tests verify endpoints, bounds, export and hold. Reproducible JSON and JavaScript syntax verified. The browser QA script could not run here. Public synthetic technical demonstration; no reuse license granted here. Production needs supported character/domain contracts, stable versioned authoritative UIDs, collection-source evidence, complete master inventory, secure audit trail, reviewer decisions, authorization, and data-quality SLAs. It is not a real identity determination or regulatory certification.
