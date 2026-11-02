# Personal-console recovery and isolated port diagnostics

AliLauncher â€” created and maintained by AliHashemYT. Updated2026-11-02.

## Playable baseline and authentication

The creator physically confirmed AliLauncher2.31 launched Minecraft. Its preserved
package is `/data/pkg/AliLauncher-2.31.pkg`,972292096bytes, SHA-256
`5bb5c01c0549053e2f21b6c754c2475f8dc956b4fff23ec8bb22c07897965446`.
The entire remote file was read back again without modifying it. TitlePSJV00004,
data root `/data/ps4java/launcher/v1` and the account keystone remain unchanged.

Reinstalling the engine is not enough to restore licensed cold-start login.
Persisted account storage currently holds a client-bound Microsoft refresh grant,
not a durable Minecraft ownership/access-token capability. Own AliLauncher client
ID `00000000-0000-0000-0000-000000000000` remains permanent. Its Minecraft AppID
review is submitted and pending; physical Dev2.32 reached Microsoft/Xbox/XSTS but
Minecraft Services returned403 before ownership could be checked. No entitlement
bypass, offline impersonation or claim of server approval is made.

The old2.31 refresh-failure path could forget a stored grant after that403. Dev2.33
therefore keeps the proven2.31 providers while incorporating the later fix that
only explicit Microsoft `invalid_grant` can discard the non-private saved grant.
It is a forward recovery candidate, not a newly verified gameplay release.

The creator explicitly selected Prism's public client ID for this personal,
private console. [Prism's current policy](https://github.com/PrismLauncher/PrismLauncher#forkingredistributingcustom-builds-policy)
requests replacing identifiers as a courtesy separate from license obligations.
No AliLauncher distribution permission or endorsement is established here.
Production policy still disables unapproved borrowed registrations. This isolated
personal capsule is not a distributable default and all corresponding permission
flags remain false. Never publish this package or silently identify AliLauncher
as Prism.

Dev2.33 discloses **Prism Launcher** on the QR page and runs the actual device-code,
Xbox, XSTS, Minecraft Services, entitlement and profile checks with TLS validation.
The temporary session is memory-only: no global SaveData/vault read, write or delete;
private Sign Out clears volatile state only. The own-registration configuration
and credentials remain intact. Cold starts can require QR again. Stop before
consenting if Microsoft's application identity is different.

## Port Check0.13 physical failure

The separate installed titleALIP26301 was independently identified as version0.13
through PS4 app metadata. Both retrieved runs match build
`alilauncher-java25-vulkan013-a59b29a05752404a` and delivered image/JAR hashes.

| Run | First failure | Home request | Draws/presents | JVM shutdown |
|---|---|---:|---:|---|
|2502600184|`AssertionError: real WSI extent`|3.843857s|0|code0|
|2519083255|`AssertionError: real WSI extent`|3.997524s|0|code0|

Both failed the Java extent assertion before swapchain creation, then requested
normal shell exit. There was no watchdog expiry, fatal native fault or successful
triangle demonstration. The two managed JVM signal observations per run are not
classified as native crashes. Wrapper code92 is EPROTO after the Java exception,
not the stable game's native preflight contract failure.

0.14 restores valid Vulkan undefined-currentExtent selection within unsigned
surface bounds and retains strict720p. Numeric0.13 capability values were not
logged, so they are not claimed as measured. New early native markers precede
JVM initialization; detailed markers cover capabilities, swapchain, pipeline,
first submit/draw/present, VideoOut acknowledgment and cleanup. Physical0.14 selected checks have now passed:716 Java-owned draws/presents,
716 VideoOut acknowledgments and clean shutdown. No Minecraft26.3 gameplay
was executed.

Verified isolated delivery: `/data/pkg/AliLauncher-26.3-Port-Check-0.14.pkg`,
82051072bytes, SHA-256
`51bbabf09b05590390684bbb9f44069284bf5a91ce8ec91c0c39d0282b04ad4f`.
Entire FTP readback matched. Source `da789ffaa726a5d6f2816117f2cc77e8da1e23dc`
on `experimental/java25`; evidence commit
`1c5efac` also records failed0.13 results. This application accesses no worlds or
accounts and does not replace AliLauncher. No Minecraft26.3 title/gameplay pass
is claimed. Raw console logs and build receipts remain outside Git.

## Manual acceptance still required

Test the recovery launcher first with legitimate QR consent and an existing,
matching-version instance. Do not reset or move worlds. Check controls/audio,
Save and Quit, and launcher return. If it fails, preserve the screen and FTP
logs rather than signing out/resetting data.

Separately install0.14 over the Port Check app. Expect a colored triangle and
changing backgrounds for about12seconds, then Home. Only matching run evidence,
actual VideoOut acknowledgments and clean shutdown can establish its physical
pass. Windows Vulkan results, compilation and package verification are PC/build
evidence only. Public-alpha approval, licensing and fresh-console gates remain.

## Recovery delivery

`/data/pkg/AliLauncher-Dev-2.33.pkg` is uploaded and fully SHA-256 readback-verified:
975831040bytes, digest
`9a304167f48c1964e6cef9a820123621f847dcfeacdd61d8bf5681c4d812c1b4`.

This is an upgrade of AliLauncher, not the isolated Port Check app.
[Dev2.33 candidate evidence](../release/dev233-candidate.json) records source,
package, preflight, preservation and PC-test results. Physical sign-in, ownership/profile verification and launcher startup passed.
The creator clarified that no Minecraft world was entered in2.33; gameplay,
controls/audio, saving and return remain untested for this recovery candidate. No public release or stable tag was created.

The exact0.14 physical report is preserved on `experimental/java25` in
`docs/evidence/port-check-0.14-physical.json`, source-evidence commits
`baea2da` and `641f1df`.2.33's narrow physical result is recorded in
[release/dev233-physical-auth.json](../release/dev233-physical-auth.json).
