# CC-004 combined draft and evidence-aware cards

Integrated latest tested draft heads: ClearView #28 fea844a, guided fee protection #29 e0342dd, rename #30 a714444, evidence producer/adapter #31 2654f56. Based on main c974a3c. Resolved the overlapping regression-file append by retaining both suites.

## What changed
- Live Discoveries, Free Samples, and Approval Inbox share an explicit status/cost/deadline treatment. Text, border styles, and palette colors are supplementary, not color-only. Dates are reported dates, not guarantees of availability. Directory sources are research-only; known costs or expired evidence remove actionable controls. The underlying listing source remains available for research.
- Legacy/unknown schemas and missing adapter degrade to unverified research. Source claims about free items or delivery do not equal total $0, and public data never asserts personal verification. Local cost records and source evidence remain separate. New imported board candidates start with cost unknown, not an invented zero. Existing user records were not migrated or changed.
- Combined draft updates the offline shell cache for the adapter and existing ClearView guide screenshots.
- Recorded fees retain the existing manual approval and guided-review rules; source fee warnings and reported expiry also block review. No automatic claim, payment, account, application, or data disclosure.
- Added pure adapter + actual HTML rendering assertions and browser fixtures for both display modes.

## Verification
37 Python unit tests and the full Node suite (including ClearView and evidence-card tests) passed locally; application JS, adapter and browser test syntax checked. Local Chromium wrapper lacked its executable and browser installation was denied, so local rendered testing did not run. The GitHub Actions Playwright smoke suite is required on this exact combined draft; physical device, 400% zoom, keyboard-only and screen-reader/low-vision pilot checks remain separate. No production merge or published discovery scan.

Muse acceptance: review actual cards at 320/390/1440 px, verify title → status → cost/deadline → source → actions reading order, source vs local $0 distinction, no actionable controls for fee/expired/directory, and assess existing guide text and palettes. Report ACCEPT/BLOCK with code vs manual/physical verification distinguished.


## Muse independent review follow-up
Muse's 30 Dec 8:18 PM CT review accepted the evidence wording and blocked release on inconsistent reading order and missing Samples source provenance. All three card templates now place the heading, evidence block, and escaped visible source label as their first three direct children, before photos, metadata, facts and controls. Source falls back to the saved URL or Not recorded and wraps without horizontal clipping. Browser fixtures test DOM order, source text, missing/conflicting deadlines and source-reported free delivery in both Standard 390px and ClearView 320px; source-label escaping/fallback has unit assertions. Pending exact-commit CI and Muse re-review; physical device and assistive-technology checks remain unverified.
