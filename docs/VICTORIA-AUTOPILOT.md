# Victoria Autopilot

## Daily operation
- Select a 10–120 minute daily time budget. Autopilot orders overdue/due follow-ups first, then urgent saved leads, local reviews, already-approved work, checks and guided/discovery sessions. It allocates tasks only within remaining planned minutes, reports overflow and regenerates on open/refresh. Time boxes are work-session estimates, not total effort.
- Start a session to persist the task and start timestamp. Resume the original workflow after navigation/reload. Finish explicitly, confirm actual minutes (1–360), or discard without logging. Time logs do not mark an opportunity as submitted, approved, entered, claimed, won or paid. One task is suggested per day after a work log; tomorrow recalculates from the latest local state.
- Follow-ups due today and overdue are surfaced without altering their recorded dates. The radar totals potential values for overdue cases only and excludes closed/received cases.
- Weekly review covers the last seven calendar dates, including today. Actual net ledger entries and logged minutes are independent measures. Lifetime observed net per logged hour is calculated only from resolved recovery cases with linked pursuit or follow-up time; pursuit time is attributed only when a single case references the opportunity. Unlinked receipts/time are not used in the rate. A high rate from a small or partially measured sample is not a forecast.

## Privacy and safety
The time budget, active session and logs are local in existing browser storage and explicit backup exports/imports. No background tracking of activity, network submissions, account creation, paid services, or new recurring charges. When the installed PWA is closed, the existing public scanner continues independently; the personalized plan recalculates when opened. Timestamps persist even if the browser sleeps; the user confirms actual minutes to exclude inactive time.

## Verification
Validation runs the existing collector, syntax, regression and desktop/mobile browser tests. New regression coverage includes strict budget allocation, duplicate suppression, daily reset, import sanitization, overdue exclusion after receipt, and linked time accounting. Browser checks exercise start/resume/reload, receipt reconciliation, and the weekly review.
