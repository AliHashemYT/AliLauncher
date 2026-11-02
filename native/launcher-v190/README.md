# Native launcher 1.90

Repairs the proven 1.89 pre-JVM image contract failure and JNI registration count.
The Java image and all other native archive members remain unchanged.

Build: build_runtime_contract.py, verify_runtime_contract.py, build.py v1,
verify_contract_integration.py, verify_auth_bindings.py, verify_final.py, verify_preservation.py,
verify_outgoing.py, fabric/combined_reference.py, auth/verify_shared.py,
auth/verify_platform.py, input/verify.py, package.py, deliver.py, finalize.py.
Pinned source-image inputs remain launcher-modules-1.89-v3.json.
Scripts reject overwriting receipts. After delivery, use additive source and receipts.
See ../../docs/native-launcher-1.90.md for evidence and limitations.
