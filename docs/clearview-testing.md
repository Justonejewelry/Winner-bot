# ClearView verification
- Draft PR #28. Do not merge or publish before checks are green and manual low-vision review.
- Existing application script intentionally unchanged. Navigation-only voice allowlist; microphone is opt-in per command; no voice approval, claims, spend, account or data entry.
- First-run high-contrast display chooser: Standard skips customization; ClearView opens its contrast/text/reading options. The chooser can be reopened anytime.
- Screenshot guide uses public Chica Ching Standard captures from 2026-12-30: Today, Free Samples Center and Approval inbox. ClearView uses the same functionality in a simplified layout.
- Automated: standard smoke + ClearView onboarding, persistence, single-offer UI, walkthrough images, navigation and non-microphone voice fallback; original approval regressions remain.
- Manual gates: keyboard-only focus, VoiceOver/TalkBack, Windows Narrator/NVDA, physical microphone permission/denial, 200% text and 400% browser zoom, 320px reflow, all four palettes at each text size, view and dialog clipping, Android APK, and actual users with low vision. Verify no accidental action or approval. Review all status labels with color-independent contrast.
