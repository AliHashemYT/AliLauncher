# Private install-and-play alpha readiness

AliLauncher — created and maintained by AliHashemYT. Audit: 2026-11-02.

**Status: BLOCKED. A fresh invited tester cannot yet be told to install and play.**
No `v0.1.0-alpha.1` tag, GitHub alpha prerelease or alpha download is issued.

## Preserved baseline

- Private repository: <https://github.com/AliHashemYT/AliLauncher>.
- `main`/`stable`: `05682a082cbcdf017f3c774d8d587b01f7cc2b22`.
- Development branch: `alpha/readiness`; Java25/26.3 stays on `experimental/java25`.
- GitHub returned HTTP403 when enabling private branch protection on main/stable:
  the current account plan does not support it. Visibility was not changed. The
  local pre-push hook blocks baseline pushes unless a developer deliberately sets
  `ALILAUNCHER_VALIDATED_BASELINE_UPDATE=1` after validation. This local guard can
  be bypassed by another clone; **server-enforced protection is not active**.
- User physically confirmed 2.31 launches Minecraft past error92. Earlier
  development-console sessions established 1.8.9 and 1.20.1 gameplay, real Fabric/
  Fabulously Optimized/Controlify, C1, AMD graphics, audio, controls, multiplayer,
  and save/reload under tested workloads. This is not a new first-install pass.
- 1.8.9 controller/settings, server-lag and shutdown issues have appeared in
  earlier reports; do not advertise every legacy profile as fully stable.
- Existing instances, Bench204, worlds, configuration, account stores and rescue
  builds were not read, moved, deleted, reset or upgraded by this audit.

## Actual package audit

`release/baseline-2.31-audit.json` binds 3,547 payloads (740,378,025 bytes), 143
JARs and the whole 972,292,096-byte historical PKG. Its SHA-256 is
`5bb5c01c0549053e2f21b6c754c2475f8dc956b4fff23ec8bb22c07897965446`.
The old PKG is development/rescue evidence, **not the alpha to send testers**.
The inventory includes 207 notice/license files. Selected checks found no
client Main/authlib/OptiFine classes, game asset-object directory, worlds or
account-store files. This is not an exhaustive legal or secret-value certification.
Serialized SFO/icon metadata was read from the actual PKG, not assumed identical
to its pre-serialization staging file. Whole PKG/payload hashes match the receipt.

## Confirmed blockers and implemented repairs

| Area | Confirmed condition | Work in this branch | Remaining gate |
|---|---|---|---|
| Full build | Final link has147 direct objects and31 static archive arguments; the named receipt summary covered only56 objects | Complete source-built bridge and26-unit frontend archive, pinned public inputs, explicit audit and portable preparation | Complete C1/Mesa/Java image/provider recipes and final package still need clean-build validation |
| First registration | 2.31 has no packaged initial client configuration | Alpha AccountSession accepts validated immutable package defaults without replacing user config | Link/package alpha bridge and physically test QR on an empty installation |
| Registration authority | Own ID blank; Prism permission not evidenced | Explicit private-test config uses the requested GUID and honest Prism notice; no entitlement/TLS bypass | Authorized AliLauncher registration/Minecraft access or documented permission; fresh login/refresh/revocation tests |
| DNS | Generated engine assumes the developer's router | Application-local system/custom DNS parser and link wrapper compile for Orbis | Full engine integration, remove stale JVM property, native settings/retry UI and PS4 tests |
| 1.20.1 assets | Existing-install verification omitted asset objects; legacy development paths could provide content | Alpha installer verifies asset objects, detects missing/corrupt files and has no developer content fallback | Actual complete empty-cache official download/repair on PS4; measure verification I/O |
| Downloads | Corrupt completed cache permanently failed retry; complete partial could request an invalid end range; legacy transfers restarted | Repair/recovery fixes plus 1.8.9 use of verified resumable cache | Physical interruption/recovery for both versions and first-run storage/time/error handling |
| Licenses | A notice file existing does not establish full source/relinking coverage | All49 preset mod declarations/bundled license hashes inventoried | Complete modified GPL/LGPL/AGPL source/relinking and nonstandard-license review before distributing candidate |
| Fresh acceptance | No separate clean tester-console result for this candidate | Full matrix and fail-closed package/source/lock evidence gate | Every required real-console fresh/upgrade test remains unverified |

`release/dependencies.lock.json` pins public inputs; the bridge/frontend now have
component recipes, while the complete engine does not. Source archives for Mesa,
orbis-compat and the porting kit now have fixed archive SHA-256 pins rather than
trusting a newly downloaded file's self-written receipt.

## Checks actually performed in this branch

- In the initial audit, alpha Java source compiled on host JDK17 with an explicitly retained
  unchanged dependency bridge. Existing service fixtures: **74 passed**.
- New installer fixtures: **15 passed**, including disconnect/resume, corrupt
  cache repair, complete-partial recovery, missing/corrupt assets, ownership
  rejection and preserving a synthetic save sentinel. No actual game/account used.
- First-run configuration: package defaults, existing user preference precedence,
  no account-file creation, invalid/missing registration handling passed on PC.
- DNS boundary checks passed on PC; both production DNS translation units
  compiled to native Orbis objects. They have not been linked/run on PS4.
- Pinned libffi and public Mozilla CA downloads were fetched over validated HTTPS
  and checksum verified. The initial12-entry lock was schema checked. Later bridge
  APIs and JNI header pins are recorded in the component-build report below.
- LWJGL3.3.1 public Git source freshly fetched at its pinned commit/tree; clean
  offline reuse passed and a deliberate untracked cache marker was rejected
  without deleting work. This is source acquisition, not an Orbis LWJGL build.
- Public118-root JKS rebuilt portably, byte-identical to stable2.31:
  `7b9c36bf5aac025102472bbab02fe0a00443cbf9c89fa25861632ab3f488b4b1`.
- Authentication policy and release-boundary tests pass. A synthetic evidence
  fixture tests the validator only; it is never physical acceptance evidence.
- A fresh local Git clone of `0f004ba` had no prior `.deps` or `artifacts`.
  Its18 policy/audit tests, verified public downloads, locked Python/branding,
  trust-store build and explicit private config preparation passed. The full
  historical builder failed at its missing2.30 receipt, confirming the build
  blocker. This is not another clean PC or fresh PS4 acceptance. See
  `release/fresh-clone-check.json` for exact commit and step evidence.
- The local pre-push baseline guard rejected an actual `--dry-run` update to
  main. GitHub main/stable refs remain unchanged; no server protection is claimed.

## Source component build milestone

`release/alpha-components-evidence.json` records the following PC/build results:

- Complete baseline Java bridge rebuilt without an inherited compiled bridge:
  **177/177 class files byte-identical**, no missing/extra classes. The old JAR
  was opened only for post-build comparison, never used on the compiler path.
- Alpha bridge built from source/public pinned compile APIs:179 classes,
  **719,695 bytes**, SHA-256
  `ce8e0ce05fb70d8ce7c19c921e48f59dd340e0aafb56b856862f3fe518fab10d`.
  Repeated builds matched byte-for-byte. No Minecraft client/assets were inputs.
- Native frontend archive:26 Orbis units,197 recorded transitive compile inputs,
  JNI/ELF ABI checks passed; repeated archives were byte-identical. It is not a
  linked executable and has not been run on PS4.
- The74 existing service checks and15 recovery checks passed using the fully
  source-built alpha bridge. The optional retained-bridge override is no longer
  needed by the default verification path.
- The immutable15-file input table was generated/verified for the new bridge in
  a local development fixture. Its other14 runtime inputs were retained for this
  fixture, so this is not proof they were rebuilt from source. Stale bridge
  hashes and missing/unsafe inputs are rejected by dedicated tests.
- Deeper audit corrected the link-closure count:147 direct object files,94 not
  represented in the56-entry named-object summary, plus31 static archive
  arguments. The full engine closure remains incomplete.

No component result above is a physical PS4 test or an alpha PKG/release.

The separate Git checkout at `dd5c148985851fc2aa5eee5051e88af7832e49b8`
then fetched its own OpenOrbis, compiler/JDK and bridge/header dependencies.
With no historical `artifacts` directory, its179-class alpha bridge and26-object
native frontend archive matched the original checkout byte-for-byte. The74
service and15 recovery checks passed using that new bridge. This closes the
old retained-bridge dependency for these component tests; it does not establish
a complete native runtime clean build or a fresh physical console pass.
Exact summaries/checksums are in `release/fresh-components-check.json`.

## Release rule

Use `scripts/alpha-gate.py` against a completed candidate record, the actual PKG
and dependency lock. Every physical result must identify the same package/source
and carry sanitized evidence with a checksum. A PC pass cannot satisfy it. A
separate fresh tester console must not use this developer's caches/accounts.
Only after all gates pass may a private prerelease/tag be created and invited
testers given its exact PKG/checksum. No experimental port is merged into stable.
