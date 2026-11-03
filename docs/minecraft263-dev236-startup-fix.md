# AliLauncher Dev2.36: repair the confirmed pre-JVM rejection

AliLauncher — created and maintained by AliHashemYT.

## Physical2.35 result: failed

The creator reported immediate PS4 Home return. Two separately archived native
runs match the delivered2.35 game build `alilauncher-minecraft263-d36fd3f1c4d34774`:

| Native run | Account capability received | Transaction rejected | Actual process exit | Release result |
|---|---:|---:|---:|---:|
| j25-2755057676 | 80,686µs / code0 | 128,862µs / code22 | 129,784µs / code22 | code22 |
| j25-2815852208 | 135,857µs / code0 | 137,542µs / code22 | 138,212µs / code22 | code22 |

Times are native monotonic elapsed values, not wall-clock timestamps. Both VM,
Java and native-fault outputs are empty. Neither run reached JVM creation,
Minecraft, SDL or Vulkan initialization. This was a controlled rejection, with
no native fault recorded. The failed transaction also prevented the old return
path from requesting the launcher, explaining the direct PS4 Home return.

The three transaction IDs matched; the selected metadata correctly identifies
a fresh26.3/Vanilla/Java25 profile. Directory validation called raw `lstat`,
whose Java25 provider deliberately returns `ENOTSUP`. The2.35 transaction then
collapsed that failure into `EINVAL`22. Its Windows regular-file test aliased
`lstat` to `stat`, so it did not exercise this platform boundary.

## Isolated2.36 changes

- Use the existing launcher directory-entry plus guarded-stat no-follow helper.
  Reject symlinks, unknown entry types and wrong directory types. Never alias
  the unsupported raw `lstat` to a following `stat` call.
- Preserve actual filesystem errors and log the exact transaction phase.
- Return a failed experimental attempt to a fresh frontend with a public
  frontend-only argument, independent of whether its ticket was claimed.
  That argument cannot authorize an account or request an older game launch.
- Display the last26.3 result and startup gate in the frontend. Detailed native
  evidence remains in the per-run logs. Successful exit clears the notice state.
- Keep the Java25 VM/image, JNI providers, actual Minecraft entry point, SDL,
  Vulkan, audio, input and content hashes unchanged from2.35.
- Keep all15 Java17 preflight inputs and the account bridge unchanged. Rebuild
  and relink affected native objects instead of changing hash-bound payloads.

## Checks and limits

The host reference reproduces the old code22 with raw `lstat` returning
`ENOTSUP` (11 checks), then executes the production no-follow helper against
typed directory-entry fixtures (113 checks). These cover valid transactions,
symlinks, unknown types, wrong versions, mismatched locks, duplicate metadata,
fresh-profile markers and preservation of a fixture save. Host fixtures are
not physical PS4 filesystem evidence.

Run `python native/minecraft-263/game236/checks.py --source-only`, then commit
validated source, build with `build.py`, run `checks.py`, package with
`package.py`, and deliver with `deliver.py`. Build and delivery receipts stay
outside Git; sanitized candidate evidence records their hashes.

This is a private incremental development build using the preserved local
toolchain and dependency archives. It is not an independently reproducible
public alpha or permission to redistribute a borrowed authentication
registration. Permanent AliLauncher Minecraft Services approval remains a
separate requirement. Existing ownership/TLS checks and client-scoped saved
session storage are preserved.

## Physical acceptance still required

Install only `/data/pkg/AliLauncher-Dev-2.36.pkg` as the AliLauncher upgrade.
Select the existing **Minecraft26.3 Vanilla** instance and Play. Report the
furthest stage: returned frontend with code/gate, Mojang, real title, PS4 error,
or no progress. Leave a failure visible and FTP enabled. No world loading or
reset is needed. Keep all1.8.9 and1.20.1 worlds in their existing instances.

The2.36 title, controls, sound, world loading, saving and multiplayer are
unverified until actual physical evidence is collected. The Java17 rescue
packages and stable/main branches remain preserved.
