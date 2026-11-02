# Native OrbisCraft Launcher 1.88 repair candidate

Read [current evidence and limits](../../docs/native-launcher-1.88.md). First launch uses the QR page directly, with an app-identity notice. No secure unattended cold-start vault unlock is claimed. Existing encrypted vaults need their local password.

Final build: artifacts/native-launcher-build-1.88-v4.json. Official installer and immutable input checks remain; stale fixed configuration preflight is removed. One JVM per process remains. Fresh image account transfer uses one-use named kernel shared memory instead of an inherited pipe. Orbis namespace survival is not yet physically verified. Errors must remain visible; original worlds/rescue stay intact.

The actual upstream Controlify/Fabric preset is preserved. Passing host transformation tests is not Fabric gameplay/controller proof. No custom controller mod.

New compile revision: python native/launcher-v188/build.py v5. Final verification: verify_final.py, verify_core.py, input/verify.py, auth/verify_shared.py, fabric/combined_reference.py and verify_preservation.py. Recipes refuse receipt overwrite; use fresh receipt names when repeating. package.py builds/validates/extracts; deliver.py uploads and reads the whole file back; collectors are read-only and exclude account storage. This uses recorded existing inputs; whole-runtime clean public reproducibility remains unclaimed.
