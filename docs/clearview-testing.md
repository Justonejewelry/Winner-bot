# ClearView verification
- Draft PR #28. Do not merge or publish before checks are green and manual low-vision review.
- Existing application script intentionally unchanged. Navigation-only voice allowlist; microphone is opt-in per command; no voice approval, claims, spend, account or data entry.
- Screenshot guide uses actual public Chica's Map captures from 2026-12-30: map date filter, List, sale details and directions. Dates/counts are examples only.
- Automated: standard smoke + ClearView onboarding, persistence, single-offer UI, walkthrough images, navigation and non-microphone voice fallback; original approval regressions remain.
- Manual gates: keyboard-only focus, VoiceOver/TalkBack, Windows Narrator/NVDA, physical microphone permission/denial, 200% text and 400% browser zoom, 320px reflow, all four palettes at each text size, view and dialog clipping, Android APK, and actual users with low vision. Verify no accidental action or approval. Review all status labels with color-independent contrast.
- Chica's Map is a separate website. ClearView preferences do not change the map's interface; full sale list is recommended over pins for users with low vision.
