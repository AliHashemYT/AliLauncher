# Private repository security

AliLauncher — created and maintained by AliHashemYT.

The repository is `AliHashemYT/AliLauncher`, visibility **private**. Git was
initialized in the existing workspace. Existing working builds, worlds, account
state and rescue packages were neither moved nor deleted. Git author identity
uses AliHashemYT and GitHub's account-ID-based noreply email; the global personal
Git author configuration was not changed.

## Staging and history checks

`scripts/repository-audit.py` checks the entire index and all reachable commit
trees, not just the last diff. It rejects generated/game/secret payload paths,
unexpected binary content, symlinks/submodules, large files needing review,
strong credential shapes, embedded URL credentials, private workstation paths
and non-fixture Minecraft package sources. Findings contain paths/rules/line
numbers only. Five boundary tests include planted synthetic credential shapes,
forbidden file types, malformed images and a narrow negative-test exception.

Gitleaks8.30.1 was downloaded from its official GitHub release and its Windows
archive checked against the official SHA256 list:
`d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e`.
Both staged content and reachable history are scanned with full redaction.
The staged Gitleaks scan reported no leaks over120.64MB of diff data.
Final exact file/blob/commit counts and machine-readable results are kept in
ignored local `artifacts/repository-*-audit.json` and `artifacts/gitleaks-*.json`.

The URL-credential check has one exact exception: the intentionally rejected
dummy user/pass URI in historical `auth/AuthReference.java` tests. The same URI
in production code, or changed credential text, remains blocked. The three tiny
host-only MinecraftServer owner-thread fixtures are original tests, not game
decompilations; their path/marker/size conditions are checked narrowly.

These automated scans complement review; they are not a complete code-security
or redistribution audit. No staged file is pushed until the checks pass.

`.githooks/pre-push` repeats the index/history check and Gitleaks. Enable it with
`git config core.hooksPath .githooks`; this workspace is configured already.
Other machines must install the reviewed scanner or set `GITLEAKS_BIN` to a
reviewed executable. Absence/failure blocks the push rather than skipping it.
On Windows, `python scripts/bootstrap-source-audit.py` fetches the pinned archive
with validated HTTPS and the reviewed digest before extracting/executing it.

## Exclusions retained locally

- `.deps`, `.lwjgl`, build/output/dist directories and external G:/D: archives.
- All raw artifact receipts/logs, account/vault/SaveData state and local history.
- Downloaded Minecraft/OptiFine/mod JARs, game assets, worlds and screenshots.
- PKGs, ELF/SELF/OELF/native libraries, classes, archives and generated font data.
- Private keys/certificates, token/device-code files, `.env` and local settings.
- Five historical helpers with private workstation image paths, and image
  provenance ledgers. `scripts/build-branding-assets.py` replaces the four asset
  builders portably; all11 generated image/font/header outputs matched the
  working2.31 baseline byte-for-byte in the PC check.

Original public source, dependency pins/build/patch scripts, original artwork,
licensed fonts/notices and sanitized0.12 evidence are retained. The PS4 SELF
authentication configuration is public OpenOrbis sample data, not an account
secret; its existing source/provenance notes remain.

## Commits, signing and release boundaries

Component commits import actual source changes on the real import date. No
history or timestamps were fabricated. `main`/`stable` and `experimental/java25`
remain separate, with annotated source-backup and selected-physical-test tags.
No pre-existing signing key or SSH signing agent was available, so this import's
commits/tags are unsigned. No new signing identity was invented or registered.

No public release, visibility change, force push or existing-history rewrite is
authorized. Authentication registration policy, legal/source provenance,
clean-machine builds and physical acceptance tests remain public-release gates.
