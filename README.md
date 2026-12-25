# Free Value Intelligence Engine

A mobile-first, browser-local tracker for legitimate ways to recover money, obtain free value, identify no-fee income opportunities, and reduce expenses.

## Live app
Once the GitHub Pages workflow finishes, the app will be available at:
https://justonejewelry.github.io/Winner-bot/

## Deploy
This repository includes a GitHub Actions workflow at `.github/workflows/pages.yml`. In GitHub, open **Settings → Pages** and set **Build and deployment → Source** to **GitHub Actions** if Pages is not already enabled. The workflow publishes the repository root on pushes to `main`.

## Current capabilities
- Opportunity board with search, scoring, expected-value estimates and source links.
- Approval queue and explicit human status transitions.
- Manual routine run logging; no background crawler is included.
- Wins ledger for value actually received.
- Research ideas backlog.
- JSON export and import backup.
- Browser localStorage persistence.

## Important limitations
This is a static, local-first tracker. It does **not** autonomously browse websites, submit sweepstakes entries, file claims, contact organizations, create accounts, purchase items, or run scheduled automations. “Approve to pursue” only changes an internal status. It is not permission to spend money or submit personal information.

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
Then visit http://localhost:8000.
