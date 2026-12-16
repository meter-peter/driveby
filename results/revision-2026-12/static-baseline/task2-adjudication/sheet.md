# Authors' adjudication of flagged real-change pairs (R1.C10) — EVIDENCE SHEET AND AUTHOR LABELS
Run `20261216-mdpi-rev-realchange-adjudication`. DriveBy v3.3.0 (`driveby-v2`, de9a2bb) re-run on both versions of the 30 pairs (memory cap 2.5 GB, 180 s; 6 pairs give no report, as before, 3 of them killed at the cap). Spectral and Vacuum findings reused from task 2 (deterministic tools, same files).
A pair is **flagged** when a tool reports on the new version a failed check (DriveBy) or an error-severity finding (Spectral, Vacuum) that it did not report on the old one.

With v3.3.0, **4 pairs are flagged** (pair01, 15, 18, 24). The fifth flag of the original run (pair17, tvmaze) is gone: it was the P003 determinism defect, the two versions are identical after parsing.

Labels: **real** = the change introduced a genuine contract or documentation problem; **warning** = legitimate finding about a practice or preference, not a contract defect; **false positive** = the finding is wrong; **ambiguous**.
The column "proposed" is PROVISIONAL (Claude, from the diff and the reports). Only the author column counts. **Author labels: P.E. Triantafyllis accepted all proposed labels on 2026-12-16** (Author column filled accordingly). Diffs: `pairNN.diff` in this directory.

## pair01 — versioneye.com (2023-03-09 → 2023-04-23); 1 changed path
Change: the only change removes `info.description` ("VersionEye is a cross-platform search engine for free/libre/open source software libraries.").
| # | Tool | Finding on new version | Proposed | Why | Author |
|---|---|---|---|---|---|
| 1a | DriveBy P002 | API has no general description | real | The API's only description was deleted | real |
| 1b | DriveBy P008 | Versioning strategy not documented | ambiguous | True for both versions: neither documents a versioning strategy. The old version passed only because the keyword check matched the product name "VersionEye" in the description, so the *change* in the result is a keyword artefact (an earlier false negative) | ambiguous |
| 1c | Vacuum `info-description` | `info` must have a description | real | Same deletion as 1a | real |

## pair15 — nowpayments.io (2021-08-09 → 2023-03-06); 43 changed paths, +1577/−108 lines
Change: new Recurring Payments / subscription endpoints and plans added.
| # | Tool | Finding on new version | Proposed | Why | Author |
|---|---|---|---|---|---|
| 15a | DriveBy P002 | 7 new bodies without examples (e.g. `GET /v1/sub-partner` 200 response) | warning | The new operations are documented less completely than the old ones; a documentation gap, not a contract defect | warning |
| 15b | DriveBy P004 | 2 numeric fields without min/max (`PATCH /v1/subscriptions/plans/{plan-id}` amount, interval_day) | warning | Bounds are a precision preference | warning |
| 15c | DriveBy P004 | 3 request bodies without schema (`text/plain` bodies on `GET /v1/subscriptions`, `GET`/`DELETE /v1/subscriptions/{sub_id}`) | real | Request bodies on GET/DELETE with no schema: what to send is undefined | real |
| 15d | Spectral `oas3-valid-*-example` (3) | `nullable` used without `type` in the new plans schemas | real | In OpenAPI 3.0, `nullable` requires `type`; the new schemas are invalid | real |

## pair18 — listennotes.com (2020-07-22 → 2020-08-10); 81 changed paths, +509/−28 lines
Change: playlists and custom audio added.
| # | Tool | Finding on new version | Proposed | Why | Author |
|---|---|---|---|---|---|
| 18a | DriveBy P002 | Enum `PlaylistVisibilityField` values (private, public, unlisted) have no descriptions | warning | The values are self-explanatory; describing them is good practice, not a contract defect | warning |

## pair24 — clever-cloud.com (2021-07-12 → 2023-03-06); 42 changed paths, +916/−35 lines
Change: network-group endpoints, shared examples and responses added.
| # | Tool | Finding on new version | Proposed | Why | Author |
|---|---|---|---|---|---|
| 24a | DriveBy P003 | Error responses use inconsistent formats (`[id,message,type]` vs an unstructured one) | real | Clients cannot parse errors uniformly across the API | real |
| 24b | DriveBy P003 | 32 new error responses without an error code | warning | Error codes are a convention | warning |
| 24c | DriveBy P004 | 17 new schemas (`*/*` content of network-group operations) without a data type | real | The response or request structure is undefined | real |
| 24d | Spectral `oas3-valid-media-example` | Example `NetworkGroupLabelAlreadyTaken` lacks a required property | real | The example contradicts its schema | real |
