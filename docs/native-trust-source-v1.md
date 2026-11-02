# Reproducible source certificate candidate; trust review pending

The completed [source trust report](../artifacts/java-trust-source-v1.json)
records two byte-identical JKS files generated with the unchanged OpenJDK
`GenerateCacerts` source tool at commit
`4393b4c31a406bdf46aea1c092c1828846a5b962`. The input is that commit's source
certificate directory, not a Windows or user trust store. Source blob and
SHA-256 bindings are retained for every input.

The candidate contains 111 certificate-only entries. Its 124,591 bytes have
SHA-256 `f38b9650b5fb8c2047e46eb3886c2fdff007aaf9a7e2c1d597b3921a28686af7`.
The host audit checks every DER certificate and alias against source, exact
notBefore-derived creation dates and rejection of a wrong password or tampered
digest. This is reproducibility and inventory evidence, not a PS4 TLS exchange.

Six entries were expired at the recorded UTC review time. The audit reports
their aliases and leaves the pinned list unchanged. This observation alone
does not determine path validation, trustworthiness or current root-program
membership. The bundle is explicitly **not approved for authentication**;
maintainers must review the trust policy and source/update choice before
integrating a default bundle. No certificate checks have been disabled.

The first recipe's LF-only source-pin check rejected canonical CRLF files
before generating any store. That failure is preserved. The selected
[build-v2.py](../native/trust-source-v1/build-v2.py) first compares the exact raw
Git blob and only permits LF checkout normalization when it matches the same
pinned blob. All matches are recorded; no input source or source pin changed.

This candidate is outside GPU 1.49 and has no console result. It adds no private
keys, tokens, account changes or authentication traffic. Console entropy,
crypto/image startup, chain/hostname/time validation and HTTPS success/failure
behavior remain required. Do not treat a JKS load or its public format password
as evidence that those runtime requirements work.
