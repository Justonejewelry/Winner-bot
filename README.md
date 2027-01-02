# Chica Ching — Free Value Intelligence Engine

The existing public URL, app identity, local records and backups are intentionally preserved.

Chica Ching is a free, mobile-friendly, local-first opportunity tracker. It helps you organize legitimate ways to recover money, reduce expenses, access free resources, and evaluate no-fee income or sweepstakes leads—while keeping every consequential action under your control.

**Live app:** https://justonejewelry.github.io/Winner-bot/  
**Repository:** https://github.com/Justonejewelry/Winner-bot

## What it does

- **Opportunity board:** save leads, official source links, categories, deadlines, estimates, success probabilities, time/cost assumptions and verification notes.
- **Prioritization:** rank opportunities with a simple score and probability-weighted expected-value estimate.
- **Approval queue:** move leads through candidate, pending, approved-to-pursue and passed states. Approval is an internal tracking status only.
- **Contextual popup helpers:** small `?` buttons explain controls and fields throughout the app, including dynamically created cards. The global **Helpers: On/Off** toggle hides or restores them and remembers your choice in this browser.
- **Daily sweepstakes entry queue:** for approved sweepstakes, record the official rules URL, confirm no-purchase eligibility, and select daily only when the sponsor explicitly permits it. Set a per-day maximum; Chica Ching shows entries due today, tracks manually confirmed completions, and stops at the limit or deadline.
- **Live discoveries:** browse the latest scheduled, read-only public-source index; search and filter grants, sweepstakes, samples and resource directories, inspect source details, and add leads to the review board.
- **Sweepstakes finder:** a dedicated feed view for all-entry, daily-entry, instant-win and one-time listings, with search, sorting, source attribution and manual tracking into the opportunity board.
- **Automation center:** refresh the published index, import unseen leads, check overdue/upcoming deadlines, build a next-action plan, remove duplicate source URLs, undo the most recent cleanup during the current page session, and download a backup.
- **Free Samples Center:** automatically imports sample and product-testing leads from the scheduled public discovery index, deduplicates offers, filters by sample vs product-testing program and status, and tracks each through new, reviewed, requested, approved, shipped and received; includes optional reusable name/email/interests answers with one-click copy.
- **Bulk sample form helper:** Copy all optional saved contact answers in a single bundle. One-time bookmark setup contains only helper code, never personal data. On a permitted HTTPS sample form, the bookmark reads the copied bundle (or prompts for paste) and previews matched empty name, email, phone, address, city, state, ZIP and interests fields. Confirm once to fill; never checks consent, handles CAPTCHA, overwrites answers, fills sensitive/payment fields, or clicks submit. Multiple matching forms require focus/clarification. Products whose rules prohibit autofill must be completed manually.
- **Wins ledger:** record cash and merchandise actually received, the date received, and out-of-pocket costs. Each record displays gross value and net value after recorded costs; the dashboard separates confirmed value from estimates.
- **Research backlog and routines:** keep research ideas and log manual routine completions.
- **Backup and restore:** export all local records to JSON. Import validates the expected data collections, asks before replacing current data, and attempts to download a safety copy first.
- **About guide:** in-app explanation of purpose, privacy, automation boundaries, discovery limitations and value measurement.

## Discovery automation

A GitHub Actions workflow runs a read-only scan approximately every six hours (best effort), on pushes to `main`, and when manually dispatched for `main`. It searches multiple pages of focused Grants.gov queries; reads Infinite Sweeps all-sweeps, instant-win, daily-entry and one-entry RSS feeds and Free Stuff Times contest listings (with a public HTML fallback when the feed yields no usable explicit links); and reads Freeflys and TrySpree by-mail sample listings. The Really Free Samples RSS feed is paused after repeatedly returning no usable leads; TrySpree's filtered public listing replaces it. The collector also includes Sweepstakes Advantage, official product-testing program directories (Highlight, MESH01, MIER MiTesting, Ipsos iSay and Peekage), and the nationwide resources described below.

The published JSON index contains source records, not a count of verified or currently actionable offers. It includes third-party listings, official listings requiring eligibility review, reference directories and previously located campaigns. Source health describes scan results, not whether a sponsor's offer is legitimate, open or free; paused sources and static directories are not counted as successful live checks. See the [published index](data/discoveries.json) for its scan timestamp and source status, and the [discovery evidence contract](docs/discovery-evidence-contract.md) for the meaning of the evidence categories.

Third-party sweepstakes and sample listings are unverified leads; product-testing programs do not guarantee selection or shipments. Confirm the sponsor or brand's own terms before taking action. Discovery listings are leads—not endorsements, sponsor verification, eligibility decisions or guarantees. Some grants are intended only for eligible organizations.

The app's **Refresh discoveries** button loads the most recently published index; it does not itself run the remote scan. **Run discovery workflow**, **Validate app** and **Deploy website** open the relevant GitHub Actions page, where GitHub requires a separate confirmation to start the workflow.

## Money and safety rules

- Default spending authorization is **$0**.
- No automatic entries, claims, applications, purchases, subscriptions, account creation, outreach or personal-data submission. The daily sweepstakes queue is a reminder and limit tracker—not an entry bot. You open the official entry page, complete the entry yourself, then confirm it in Chica Ching. It does not run while the browser is closed or submit entries in the background. The Free Samples Center can prepare/copy optional reusable answers. Its optional bookmarklet can fill an allowlist of visible, empty contact and shipping fields after confirmation, but only on permitted sample forms; inspect and submit separately. Bookmarklets may be blocked by some websites; the helper does not bypass site restrictions.
- Optional name, email, phone, mailing address, city, state, ZIP and interests are stored only in browser local storage and included in backups. Birth dates, passwords, payment details and government IDs are excluded. Copy all answers places this information on the clipboard; clear it afterward. A third-party site may process typed contact information before submission.
- A sweepstakes lead must be checked against the sponsor's official rules. The app requires a human confirmation of a valid no-purchase entry method and eligibility before it can enter the approval queue.
- Verify the official source, eligibility, deadline, fees, hidden costs, privacy terms and legitimacy before acting.
- Estimated value is not money earned. Only record cash or merchandise in the Wins Ledger after it has actually been received.
- The app is an organizational tool, not financial, legal, tax, benefits or eligibility advice.

## Privacy and storage

Opportunity records are stored in the browser's `localStorage` for the browser profile and device where they were entered. The static app does not sync those records to an account or upload them to a server. Clearing browser data can erase them. Export backups regularly and keep a copy somewhere safe before changing devices or browsers.

Do not store passwords, Social Security numbers, bank details, full payment-card numbers or other sensitive personal information in Chica Ching. Public discovery requests are performed by the scheduled GitHub Actions workflow; imported records stay in your browser.

## How scoring works

Expected value is calculated as:

`(estimated cash + estimated merchandise) × success probability`

The score also considers estimated time, distance and out-of-pocket cost. It is a sorting aid—not a prediction, promise or guarantee. The Wins Ledger separately tracks realized gross value and net value after recorded out-of-pocket costs.

## Deploying the site

The repository includes a GitHub Pages workflow at `.github/workflows/pages.yml`. In GitHub, open **Settings → Pages** and set **Build and deployment → Source** to **GitHub Actions** if that one-time repository setting has not already been enabled. The workflow publishes the repository root on pushes to `main`.

## Local development

Open `index.html` in a browser, or start a local server:

```sh
python3 -m http.server 8000
```

Then visit http://localhost:8000. The live discoveries panel fetches `data/discoveries.json` from the hosted site (or your local copy when available).

## Chica Ching next-generation shell

This preview introduces a focused Today screen, net recorded value, local financial missions, priority quadrants, discovery freshness, a primary Actions destination and updated PWA install icons. Existing local storage records and daily discovery jobs are preserved. Mission progress is a goal tracker, not an earnings forecast; the priority model is deterministic and not sponsor verification. Optional saved contact answers are kept local and must never be interpolated into outbound URL templates. Guided run confirmations require a user check of official terms and manual completion.

See [competitive research and engineering roadmap](docs/WINNER-OS-NEXT.md).

## Background intelligence (Chica Ching)
The public collector is scheduled approximately every six hours (GitHub Actions schedules are best effort). It tracks stable first/last-seen timestamps, new/changed/returned listings, source warnings, and a rolling 28-scan history in the published JSON. A feed item not returned in the newest scan is not labeled expired. Static reference directories are never counted as live-checked sources. On a successful scan, the Pages workflow runs to publish the updated index; bot-authored commits alone do not trigger ordinary push workflows.

The Today briefing shows public discovery changes, source health and a local profile-aware shortlist. Eligibility, actual availability and payout are unverified until you confirm official terms. Automatic sample import and sweepstakes enrollment avoid stale/offline indices; explicit review and manual completion remain necessary. No personal profile data, saved opportunities, account credentials, submissions, spending or payout information is sent to the background collector. Only public listing metadata and aggregate scan health are published.

See [background intelligence architecture](docs/BACKGROUND-INTELLIGENCE.md).

### Chica action desk

See [Chica action desk](docs/CHICA-ACTION-DESK.md) for the approval inbox, recovery tracker, linked receipts and outcome-based priority adjustment.

### Chica Autopilot

See [Chica Autopilot](docs/CHICA-AUTOPILOT.md) for daily time budgets, persistent work sessions, overdue value tracking and weekly outcome review.

### Chica Ching Command Center

See [command center](docs/COMMAND-CENTER.md) for universal search, quick capture, prioritized notifications and optional password-encrypted backups.

## Nationwide opportunity network

The private search-region selector supports all 50 states, DC and five U.S. territories; no ZIP or IP is used to infer a state. All-U.S. search includes all indexed locations, a selected state includes nationally scoped and unknown-geography leads (verify eligibility), and nationwide-only limits to explicitly national resources. The read-only collector adds NAUPA state unclaimed-property links, USAGov state social service links and FTC active refund notices. State links are references, not locally verified offers. FTC notices may be payment-only or no longer accepting claims. National directories remain available directly even if any source scan fails. Scam Shield flags link/payment warning signs, not a safety certification. No claims, purchases or account openings are performed by the collector.

## Chica Money Radar

Create up to 12 private watches with keywords (all words must match), a category, U.S. search region, an optional official-source preference, and an organization-only inclusion setting. Radar evaluates the published index when the app runs, excludes expired or invalid dates and known mismatched state records, and tracks each materially changed listing as unreviewed until explicitly reviewed. Opening a watch or scanning again does not silently mark matches as reviewed. Identical results across different watches are deduplicated in the Today count; watch-specific review history is independent. Up to 1,000 matches per watch and 2,500 reviewed versions are retained; narrow broad searches where needed. Paused watches do not generate notifications. New or changed unreviewed matches appear in the local notification inbox only when the scan is fresh. Cached results are labeled and require verification. Add a match as an unverified board candidate with an unconfirmed cost, or open the public source manually. Watch definitions and review history are stored in the existing browser database and backed up alongside other records; no server receives watch terms. No new subscription, background push service, account creation, claim submission, or automatic purchase is created by this release.


### Sample merchandise imagery
The Samples tab starts directly with its controls and uses product photography only. Choose Actual product photos only to display curated matches. A photo is shown only when the listing title and URL match an approved product photograph; retail sizes or alternative eligible variants are explicitly identified. Ambiguous brand-only images, category artwork, stock placeholders, and the Samples category banner are omitted. Offers without an approved product match remain visible as compact text-only cards. Each real product photo is credited inline and linked to its redistribution license. Photographs do not verify offer availability, eligibility, cost, shipping, or redemption terms. See [media credits](assets/media-credits.md).

The sample collector now reads the individual offer lists on Freeflys' by-mail page rather than its category landing page, deduplicates links and excludes non-merchandise promotional leads. Third-party sources remain unverified; a missing feed never creates an invented sample. Existing personal sample logs are retained.


### Opportunity Stacks
From Today, select a goal and build one private research plan containing up to four distinct source links, one per recovery or assistance lane. Chica uses current public scans and local board entries, skips explicit fees, scam-shield warnings, expired records, organization-only eligibility, and mismatched or unspecified state-specific resources. A public listing is not proof of eligibility or zero cost. Review each source and separately confirm that programs permit combination and cannot duplicate reimbursement; changed or unavailable records and region changes suspend review status. Stacks are stored locally and included in normal and encrypted backups. No forms, purchases, or claims are submitted; displayed counts are research progress, not money earned.


### Sweepstakes direct destinations
Cards prioritize an actual campaign page (sponsor or administrator located) and retain a separate source listing and rules link. The entry-link filter shows only located, non-expired destinations or unresolved listings. The public read-only RSS collector accepts only explicitly labeled external HTTPS entry links; directory redirects, shortened links, login wrappers, unsafe/ambiguous URLs and generic destinations are rejected. Source-reported links remain unverified. Independently located campaign links are recorded against exact listing URLs and titles in `data/sweep-entry-links.json`. This registry is bounded by known campaign dates (unknown-date entries expire from the registry after 30 days); the app does not submit, register, log in or spend money. Existing source identities and local tracking records are retained, and the guided review opens the direct campaign link where available. Always personally verify current official rules, eligible location/age, free entry and limits. A located page is not a guarantee of availability or eligibility.


### Deadline-aware sponsor campaign library
Recent independently located campaigns with a recorded close date remain visible when a short RSS feed rotates them out. The collector preserves the original listing URL and stable ID, uses the sponsor destination and rules link, labels the retained record as not rechecked, and excludes it after the recorded deadline or 30 days from independent research, whichever comes first. Unknown deadlines, unsafe destinations, and currently observed listing identities are never filled from the library as missing records. The library is a static research reference, excluded from live source-check counts. A close date is not a guarantee a promotion remains open until that date; verify the exact cutoff time, time zone, early closure rules and your eligibility on the sponsor site. No automated entries or account actions are performed.

## Current reliability and accessibility notes

- **Freshness is explicit:** discovery imports are enabled only after a successful network scan. Cached or unknown transport data remains browse-only so an offline snapshot cannot be mistaken for a fresh opportunity list.
- **Human control stays in the loop:** the sample-form helper previews matched fields and requires confirmation; it never fills payment/sensitive fields, handles CAPTCHA, checks consent, or submits forms.
- **ClearView is included:** larger controls, high-contrast styling, named dialogs, keyboard-visible focus, and the Standard/ClearView presentation choice are part of the current app shell.
- **What still needs device validation:** physical iPhone/Android install, VoiceOver/TalkBack, 400% zoom, and a complete keyboard-only journey remain manual follow-ups; automated CI covers the browser shell, offline upgrade, discovery provenance, and regression suites.
