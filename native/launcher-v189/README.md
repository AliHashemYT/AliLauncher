# Native launcher 1.89

Additive repair of frozen 1.88. See ../../docs/native-launcher-1.89.md.

Build order: build_modules.py, build_modules_v2.py, build_modules_v3.py, build.py v4;
verify_final.py, verify_preservation.py, verify_outgoing.py,
auth/verify_shared.py, auth/verify_platform.py, input/verify.py,
fabric/combined_reference.py, package.py, deliver.py, finalize.py.
Scripts reject overwriting receipts. A later revision must advance explicit
candidate paths together. Never mutate frozen baseline sources or artifacts.

Uses existing Windows LLVM/OpenOrbis/JDK tools, the pinned physical1.83 engine,
and local source/build receipts. Added modules compile from pinned OpenJDK source.
Historical runtime provenance is partial; no clean public build is claimed.
