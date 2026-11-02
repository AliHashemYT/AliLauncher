# Native launcher 1.91

Startup recovery candidate after two physical 1.90 failures inside VM module boot.
Restores the exact working 1.88 boot image/archive and retains source-built API
additions as external modular JARs with a platform-loader policy. Adds frontend
fault capture. Effectiveness still requires physical PS4 testing.

Use the recipe in ../../docs/native-launcher-1.91.md. Final inputs are
launcher-modulepath-1.91-v2.json and native-launcher-build-1.91-v2.json.
Local v1 candidates are superseded. Copied legacy image-contract builder/test
scripts are not the 1.91 recipe. Do not rebuild a replacement VM image guard.

Scripts reject overwriting receipts. After delivery, use additive source/reports.
