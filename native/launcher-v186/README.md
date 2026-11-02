# OrbisCraft 1.86

Native PS4 integration candidate; not a completed release. Start with `docs/native-launcher-1.86.md` for the A–P acceptance matrix and exact physical/PC limitations.

Final consumed build: `artifacts/native-launcher-build-1.86-v4.json`. Private package: `artifacts/native-launcher-package-1.86-v1.json`. FTP readback: `artifacts/native-launcher-delivery-1.86-v1.json` when uploaded. Earlier local1.86 builds are development outputs, not alternate installation choices.

Run from the workspace root:

```
python native/launcher-v186/verify_core.py
python native/launcher-v186/build.py v5
```

Build revisions write fresh output and refuse to overwrite a receipt. To repeat packaging, select the intended new build receipt and a new package receipt in a copied recipe; do not edit or thaw a delivered build. Packaging requires .NET roll-forward, included in `package.py`. The exact compiler/link/packaging commands and source hashes are in each receipt. Inherited archive/source-history limitations remain explicit; a full public clean-machine release is not claimed.

`core/` contains the native store, UI, input bridge, service JVM lifecycle and account settings. `input/` contains actual guarded Orbis USB readers and the multimodal model. `services/` contains official catalogs, Modrinth, transactional installation and safe archives. `fabric/` contains the genuine Knot/Mixin bridge, pinned private derived client and experimental preset receipts. `auth/` contains device code, ownership/profile validation, token filtering, passphrase-encrypted refresh storage and native QR/confirmation UI. Account configuration and vaults never belong in the package or source distribution.

The launcher keeps one service JVM until Play, destroys it, then self-execs a fresh game process. Minecraft Quit self-execs the launcher. A service JVM is never reinitialized within the same image. Unsafe/unknown lifecycle results stop rather than pretending another JVM is safe.

Default optimized saves are new and isolated. Existing schema1 instances and worlds are not migrated or replaced automatically. Other game versions may be selected in metadata but Play blocks unsupported runtimes. Only the native1.20.1 baseline has physical evidence; Fabric and the new account path require their own hardware verification.
