# Dev2.32 physical authentication result

AliLauncher — created and maintained by AliHashemYT.

The physical console test reached Microsoft device-code authentication, Xbox Live
and XSTS. Native logs contain two time-correlated attempts, at11:04:18–19 and
11:07:08–09 UTC on2026-11-02. The frontend lifecycle identifies
`alilauncher-dev232-a544eade79d74cb4`; unchanged engine auth-stage files retain
their historical2.27 labels. DNS calls returned code0 in the matching bootstrap
log. No accounts, vaults, SaveData, game saves or HTTP response bodies were read.

The user's visible error was:

> Host: api.minecraftservices.com; HTTP:403; reason:
> minecraft_authorization_forbidden; ownership was not checked

This identifies rejection at `/authentication/login_with_xbox` **before** a
Minecraft access token, entitlement or profile was obtained. The native stage
logs contain no subsequent `minecraft_authenticated` or ownership/profile pass.
It is not evidence of missing game ownership, a JNI/GPU crash, or failed DNS.
Successful full-game login, remembered own-client credentials, game launch and
Dev2.32 gameplay remain unverified. The Microsoft consent display name was not
independently reported, so it is not recorded as a separate physical pass.

AliHashemYT confirmed that Minecraft AppID review for
`00000000-0000-0000-0000-000000000000` was submitted and is awaiting approval.
The403 is consistent with that pending authorization. The server's actual text
`Invalid app registration` was **not** captured/confirmed; a generic403 alone
does not establish the exact server-side policy. Do not relabel it as a verified
approval failure string, networking fault or no-entitlement result.

Sanitized evidence/checksums: `release/dev232-physical-auth.json`.
Private raw collection: the existing ignored local build/evidence archive.
`native/dev-v232/collect_auth.py` preserves the bounded read-only collection
workflow for subsequent results. It never retrieves credential stores.

## Source fix prepared after this result

The source now classifies a generic Minecraft login403 as its own service-denied
failure with an actionable, sanitized message. It keeps an explicit server
`Invalid app registration` response distinct and never claims ownership passed.

The inspection also found that startup refresh previously discarded a matching
saved credential for every non-network authorization failure. A Minecraft policy
rejection does not prove the Microsoft refresh grant was revoked. The fix now
forgets it only after an explicit Microsoft token `invalid_grant` response.
Other failures preserve the store and propagate their actual error.

PC verification:165 existing offline authentication assertions,41 additional
generic/known403, ownership-stop, response-wiping and credential-retention checks;
74 service and15 installer-recovery checks passed with the rebuilt source bridge.
These new failure-handling changes have **not** been deployed or tested on PS4.
They do not change server authorization or turn403 into a successful login.

No new PKG/sign-in retry is requested solely to retest pending approval. Keep
Prism disabled, preserve TLS and ownership verification, retain existing worlds
and the verified2.31 rollback, and resume the same own-client flow once actual
Minecraft Services approval is confirmed. Private runtime/UI/port development
and public-alpha build work can continue independently in the meantime.
