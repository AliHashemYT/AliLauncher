# AliLauncher development instructions

AliLauncher — created and maintained by AliHashemYT.

- Target native Orbis on the base PS4, firmware11.00. Preserve working1.8.9,
  1.20.1, FO/Controlify, C1, graphics/audio/networking, accounts and worlds.
- `native/launcher-v231` and existing build receipts are frozen baselines.
  Add isolated new revisions rather than editing hash-bound stable sources.
- `main` and `stable` hold the preserved launcher baseline. Java25/26.3 work
  belongs on `experimental/java25`. Never open an older world in a newer game
  automatically. Never delete/overwrite saves or rescue packages.
- The user installs/launches PS4 packages manually. Do not remote-control PS4.
- Preserve upstream notices. Attribution of original integration work must not
  claim ownership of upstream code or assets.
- No proprietary game files, credentials, raw console/account logs, local build
  trees or PKGs in Git. Run `scripts/repository-audit.py` on the index and full
  reachable history before every push. Keep audit output sanitized.
- Microsoft client IDs are configurable. Borrowed registrations are disabled
  for distributable builds unless documented authorization exists. Preserve
  ownership checks, TLS validation, honest consent identity and token redaction.
- Distinguish PC checks from physical PS4 evidence. A menu/button, compilation,
  colored screen or normal Home return alone is not a full feature pass.
- After each validated milestone, create a focused, current-dated commit with
  actual changed files and evidence. No invented historical commits/timestamps.
  Keep verified baseline and experimental tags separate. No force push/history
  rewrite or public release without explicit user authorization.
