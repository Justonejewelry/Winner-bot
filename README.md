# Free Value Intelligence Engine

A mobile-first, browser-local tracker for legitimate ways to recover money, obtain free value, identify no-fee income opportunities, and reduce expenses.

## Live app
Once the GitHub Pages workflow finishes, the app will be available at:
https://justonejewelry.github.io/Winner-bot/

## Deploy
This repository includes a GitHub Actions workflow at `.github/workflows/pages.yml`. In GitHub, open **Settings → Pages** and set **Build and deployment → Source** to **GitHub Actions**. The connected GitHub automation cannot enable Pages at the repository level, so this one-time setting must be selected by the repository owner. The workflow publishes the repository root on pushes to `main`.

## Current capabilities
- Opportunity board with search, scoring, expected-value estimates and source links.
- Approval queue and explicit human status transitions.
- Scheduled, read-only discovery index for Grants.gov public listings and a third-party sweepstakes RSS feed.
- Discovery results carry source, timestamp, and eligibility-verification warnings; search/filter the index and add a listing to the review board manually.
- Sweepstakes cannot be moved into the approval queue until a human confirms the sponsor's official rules establish a valid no-purchase entry method and eligibility.
- One-click automation center: refresh the published discovery index, import unseen leads, check deadlines, build a prioritized action plan, remove duplicate source URLs, and download a JSON backup.
- GitHub Actions shortcuts for manually starting discovery, validation, and Pages deployment; GitHub asks for a final confirmation on its workflow page.
- Scheduled read-only discovery runs daily, and local browser actions run immediately when their buttons are pressed.
- Manual routine run logging; no entry, claim, account, or purchase automation.
- Wins ledger for value actually received.
- Research ideas backlog.
- JSON export and import backup.
- Browser localStorage persistence.

## Important limitations
This is a static, local-first tracker with a separate scheduled GitHub Actions discovery job and browser-local one-click utilities. The job reads the public Grants.gov search API and the Infinite Sweeps RSS feed, then publishes a JSON index. It does **not** submit sweepstakes entries, file claims, contact organizations, create accounts, purchase items, or submit personal information. Sweepstakes feed listings are third-party leads, not sponsor verification. Federal grant listings may be restricted to organizations; eligibility is not inferred. “Approve to pursue” only changes an internal status. It is not permission to spend money or submit personal information.

Data stays in the browser profile where it was entered. It is not synchronized across devices. Export backups regularly. Do not enter passwords, Social Security numbers, financial account details, or other sensitive information.

## Authorization policy
Default spending authorization is **$0**. Any purchase, subscription, account opening, claim submission, disclosure of personal information, acceptance of terms, or financial commitment requires separate, specific human approval. Verify official sources, eligibility, deadlines, hidden costs, privacy terms, and legitimacy before acting.

## Scoring
Expected value = (estimated cash + estimated merchandise) × probability. Score is a prioritization aid, not a prediction or guarantee. Estimates are not earnings.

## Local development
Open `index.html` in a browser or run:
```sh
python3 -m http.server 8000
```
Then visit http://localhost:8000. The live discovery panel requires the hosted JSON index; it refreshes when the page is loaded.
