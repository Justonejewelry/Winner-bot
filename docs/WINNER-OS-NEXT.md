# WINNER OS — competitive product and engineering direction
Research date: 2026-12-28. Observations are a targeted qualitative review sample, not independent validation of every complaint or statistical estimates of frequency.

## Review-to-requirement matrix
| Product | Evidence and lessons | WINNER requirement |
|---|---|---|
| Rocket Money | [App Store review page](https://apps.apple.com/us/app/rocket-money-bills-budgets/id1130616675?platform=iphone&see-all=reviews): consolidated view and forgotten charges are useful; false recurring-charge classification and incomplete cancellation are reported. | Separate fact from estimate; no mandatory bank linking; show each action's limits, result and actual cost. |
| Freebie Alerts | [Google Play](https://play.google.com/store/apps/details?hl=en&id=com.rodolfogs.nextdooralerts): users praise fast alerts and radius controls; one reports inconsistent distance. | Freshness and availability before alerts; actual route distance where authorized; no travel based on unverified listings. |
| Capital One Shopping | [Trustpilot reviews](https://www.trustpilot.com/review/capitaloneshopping.com?page=4): positive rewards experiences alongside delayed credits and redemption friction. | Preserve source, offer terms, proof and redemption status; distinguish received from pending. Never buy just to earn. |
| Swagbucks | [Trustpilot](https://www.trustpilot.com/review/www.swagbucks.com), [support](https://help.swagbucks.com/hc/en-us/articles/205642184-I-completed-a-survey-but-did-not-receive-SB-What-can-I-do): missed credit, disqualification, account disputes and support friction. | Time-protection, historical provider reliability, confirmation IDs, and evidence-backed follow-up. |
| Ibotta | [BBB reviews](https://www.bbb.org/us/co/denver/profile/mobile-apps/ibotta-inc-1296-90153015/customer-reviews?page=2), [missing cashback support](https://help.ibotta.com/hc/en-us/articles/33459265632146-How-do-I-claim-my-missing-cash-back): real cashback is appealing, but receipt recognition and attribution can fail. | Receipt evidence, deduplication and payout lifecycle; surface deadlines and exceptions. |

## Open-source candidates
No code copied from these projects in this release. Before vendoring, confirm license, security maintenance, latest stable version, and cost.
- [Capacitor](https://github.com/ionic-team/capacitor): reuse app shell in Android/iOS after web quality passes.
- [Dexie](https://github.com/dexie/Dexie.js): IndexedDB migration for structured local records and larger evidence sets. Preserve fve-v1 until verified migration and export/restore parity.
- [changedetection.io](https://github.com/dgtlmoon/changedetection.io): reference architecture for conditional checks, text diffs and source-level change alerts; only monitor permitted sources.
- [Cloudflare Workflows human-in-the-loop example](https://github.com/cloudflare/docs-examples/tree/main/workflows/waitForEvent): durable checkpoints and wait-for-approval; do not adopt without explicit cost/service authorization.
- [Playwright](https://github.com/microsoft/playwright): automated browser regression, mobile viewports and offline tests.
- [Workbox](https://github.com/GoogleChrome/workbox): consider when build pipeline is modular; existing service worker is adequate for this incremental release.

## Seven Habits translated into the workflow
1. Proactive: scheduled public scans, source health and expiration flags.
2. End in mind: local net-value mission and actual recorded-value progress.
3. First things first: four-quadrant priority model using deadline, expected net value, cost and source availability. Unknowns remain candidates.
4. Win-win: legitimate mutually beneficial opportunities only; no manipulative or prohibited activities.
5. Understand: verify terms, eligibility, sources and evidence before actions; no personal data in generated URLs.
6. Synergize: one normalized opportunity record linked to discovery, approval, guided runs, and outcomes (future evidence cross-links).
7. Sharpen the saw: weekly review and test-first experiments; compare realized net value per hour and provider performance, propose changes, never self-deploy.

## Architecture and next bets
Phase 1 (this branch): dependency-free application shell, focused Today, mission, priority matrix, scan freshness, direct Actions navigation, corrected install assets, zero-cost guided review guardrails, preservation of existing records and public discovery pipeline.
Phase 2: event-sourced opportunity lifecycle (idempotency keys, source checks, user action approvals, proof, payout due, receipts, follow-up), IndexedDB migration and verified backup. Evidence stays local by default. Add one-click universal pause and no more notification noise.
Phase 3: source-specific adapters, bounded read-only monitoring, per-source success rate and time cost. Cloud jobs process public data only using free/capped infrastructure; no personal-data sync until designed and authorized. Add mandatory approval for each consequential action and human-in-loop queues. No false "AI running" labels.
Phase 4: Capacitor native packaging, share-in, optional verified push, camera receipt capture, Chica's Map integration only with authorization. Native packaging, push and external services remain proposals.
Phase 5: Strategy Lab—shadow-mode experiments, compare actual results, automate safe preparation and recommend higher-return routines. Roadmap agent proposes GitHub issues from reviews instead of committing to production.

## Non-negotiable
Default authorized spending $0. No automatic claims, entries, purchases, account creation, outreach, or sensitive data submission. No unsupported win odds. Manual approvals are tracker statuses. A source listing is not sponsor verification or entitlement. No surprise cloud spend, account touches, or changes to production.
