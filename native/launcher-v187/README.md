# OrbisCraft 1.87 repair candidate

See `docs/native-launcher-1.87.md` for the collected physical failures, source changes and physical acceptance gates. This is an integration candidate, not a completed launcher release.

The final candidate uses `artifacts/native-launcher-build-1.87-v12.json`. Package/FTP receipts are additive. Earlier local build revisions were not separate console releases.

Authentication belongs to frontend startup, before the instance UI. The game consumes a short-lived anonymous-pipe capability; it never starts device-code login. Orbis descriptor inheritance still needs physical verification. Cold-start encrypted vault refresh requires a local vault password because no usable Orbis secure keystore has been established. No encryption key is stored beside the vault.

The preset contains upstream Controlify, YACL, Fabric API, Lithium and FerriteCore, with exact pinned artifacts in `fabric/mods.lock.json`. No new custom Minecraft controller mod is included. Existing instances are preserved; a separate marked 1.87 instance is seeded after account setup. Console mod/input/gameplay validation is pending.

The package contains no Minecraft client/derived client or game assets. An owned account enables official, hash-verified client/libraries/assets installation and local compatibility preparation. Existing worlds and the standalone rescue app are not overwritten.

Build: `python native/launcher-v187/build.py v13` for a fresh revision. Verification: `python native/launcher-v187/verify_final.py`, `python native/launcher-v187/verify_core.py`, `python native/launcher-v187/input/verify.py`, plus the Fabric reference recipe. Receipt names refuse overwrite; choose a fresh receipt revision when repeating reference recipes. Source paths/compilers and hashes are recorded. Inherited archive history is still partial; a clean public release is not claimed.
