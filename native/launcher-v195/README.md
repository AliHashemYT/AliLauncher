# OrbisCraft Launcher 1.95

Focused repair for the physical1.94 Controlify setup failure: missing java.net.http.HttpClient. See ../../docs/native-launcher-1.95.md and artifacts/native-launcher-1.94-outcome-v1.json for exact evidence.

Use build_http_module.py to compile the pinned public HTTP module and standard loader-name policy, then build.py. Final native receipt: native-launcher-build-1.95-v1.json. Working boot image and VM remain byte-identical. Do not run copied historical image/contract generators as current build steps. Retain immutable1.94 resource pool/source/semantic reference; do not regenerate it for this repair.

Execute verify_modulepath.py, verify_http_integration.py, fabric/combined_reference.py and current native account/input/core/preservation checks before package.py. Module-path and HTTP integration receipts-v1 are authoritative; final bridge/boot/auth/preservation reviews-v3, directory/core-v2. Physical1.95 Fabric setup/title/world results are pending. Real upstream Controlify remains unchanged; no custom controller mod.

The host module reference needs one fixture-only qualified export matching the actual Orbis17.0.20 base; it is not a production flag. Tests contact loopback only and verify certificate/hostname rejection. No credentials, device codes, controller reports or worlds are collected by tests.

Package only after checking the exact receipts named in finalize.py. User installs/launches manually. Keep FTP192.168.1.18:2121, one connection at a time. Never touch worlds or rescuePSJV00003. Frozen candidates remain unchanged; next development additive1.96.
