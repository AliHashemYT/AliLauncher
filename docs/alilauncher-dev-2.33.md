# AliLauncher Dev2.33 â€” personal recovery candidate

AliLauncher â€” created and maintained by AliHashemYT.

This is a private personal-console development candidate. Do not publish or
redistribute this package. It does not establish Prism's permission for use in
an AliLauncher distribution or Minecraft Services approval of AliLauncher's own
registration. No public release is created by this build.

The production configuration keeps AliLauncher's own public-client ID. A
separate, explicitly selected package capsule chooses Prism Launcher solely for
this personal test, with the application's actual identity disclosed on QR and
Microsoft consent screens. Stop if Microsoft identifies a different application.
No password is entered into AliLauncher. Microsoft/Xbox/XSTS/Minecraft ownership
and profile checks and HTTPS certificate validation remain required.

This temporary override is **memory-only**. It never replaces or deletes the
existing own-registration refresh store or password vault. A cold application
restart can require QR sign-in again. Persistent personal-provider accounts
need separately scoped secure storage before that can be offered safely.

The preserved2.31 Java17/C1, graphics, audio, network, game runtime and49-mod
Fabulously Optimized configuration are inherited without a new engine rewrite.
The frontend/account bridge and all15 native game-preflight hashes are rebuilt
against actual packaged contents. This is not a whole-runtime/fresh-clone or
public-alpha claim.

Install as an upgrade of titlePSJV00004. Existing data paths and account keystone
are preserved. Do not reset, delete or migrate any world; never open a1.20.1 save
in1.8.9 or an older world in an experimental newer game.

Physical Dev2.33 sign-in and launcher startup have now passed on the creator's
PS4. Gameplay remains untested in this candidate. A compiled/hash-verified PKG
alone is not a physical pass.

The exact private selection is `native/dev-v233/private-personal.ini`; it is
packaged at `/app0/launcher/private-personal.ini` only after explicit
`--private-personal` build/package flags. Production
`config/auth-registration-policy.json` and own-registration defaults are unchanged.
Neither the permission flag nor distribution permission is set to true.
The capsule cannot be enabled by adding a refresh token to configuration.

Existing own-registration encrypted credentials are not read, replaced, migrated
or forgotten by this temporary mode. Native Account settings are read-only;
Sign Out clears only volatile credentials/handoff. On game-to-launcher return,
an unexpired authenticated capability may return without another login, while
its in-memory refresh credential does not cross into the next process. A cold
restart or expired capability requires QR again in this isolated mode.

All game data paths remain `/data/ps4java/launcher/v1` with independent versioned
instance directories; there is no world upgrade/downgrade or automatic reset.
The full2.31 rollback PKG at `/data/pkg/AliLauncher-2.31.pkg` was independently
read back in full and matched SHA-256
`5bb5c01c0549053e2f21b6c754c2475f8dc956b4fff23ec8bb22c07897965446`.
Blind reinstall is not a login fix:2.31 can forget a refresh grant on a generic
authentication rejection. This candidate preserves it except for explicit
Microsoft `invalid_grant` on the non-private production path.

PC checks passed:180-class source-built bridge; existing service/download/first-run
checks;165 authentication assertions;41 failure-preservation assertions;34 private
service-chain/isolation assertions;37 rejected capsule cases; actual native account
adapter with injected storage/handoff; unchanged production release-policy tests;
DNS host checks and Orbis component compilation. These are not new PS4 passes.

## Delivered personal candidate

`/data/pkg/AliLauncher-Dev-2.33.pkg` — 975831040 bytes. The complete
FTP readback matched SHA-256
`9a304167f48c1964e6cef9a820123621f847dcfeacdd61d8bf5681c4d812c1b4`.

Source: `2a75358273554b633b5826c530e0691069aa0631` on `dev/private-2.33`. Build:
`alilauncher-dev233-e2a9ff4cfe434df6`. All3,586 extracted payload hashes and all15
native game-preflight inputs matched. [Candidate evidence](../release/dev233-candidate.json).
Selected physical sign-in/launcher checks passed as recorded below; gameplay
is not yet verified in this candidate.

## Physical account/launcher result

The creator clarified that2.33 was tested through sign-in and launcher only.
Read-only FTP collection obtained10 stable project logs with zero errors.
Microsoft authenticated17:08:09Z, Xbox/XSTS17:08:10Z, Minecraft17:08:11Z, and
Java ownership/profile verification17:08:12Z on2026-11-02. Matching frontend
build `alilauncher-dev233-e2a9ff4cfe434df6` reports account-result0, video-open0
and HID-open0. These do not establish world entry, controls, audio, saving or
launcher return after gameplay. No saved-account cold-start or own-AppID approval
is inferred from this memory-only private test.

[Sanitized physical account evidence](../release/dev233-physical-auth.json).
Continue with the installed2.33 package for the first matching-world test; no
unchanged replacement PKG or world reset is needed.

## Subsequent physical gameplay report

The creator reports that gameplay works and that the next cold use requires
sign-in again. Separate collection confirms game loadexec0, the fresh-game
capability ticket0, normal game-end/return request0 and subsequent launcher
account-result0. Cold remembered login is not a2.33 feature: the private grant
was deliberately memory-only. [Gameplay/return evidence](../release/dev233-physical-gameplay.json).
Save-file integrity and individual controls/audio results were not itemized.
The isolated2.34 candidate adds per-client encrypted persistence;2.33 remains
a playable rollback.
