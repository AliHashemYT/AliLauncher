# Source trust-store candidate and inventory

The selected recipe is `build-v2.py`. It uses the unchanged, pinned OpenJDK
`GenerateCacerts` tool and source CA directory, never the host or user's trust
store. Two independent generated JKS files match byte-for-byte. The auditor
checks all DER certificate bytes, aliases, certificate-only entries and source
notBefore creation dates, and rejects a wrong password and modified digest.
The standard source-tool password is public store-format metadata; no private
keys, account credentials or tokens are used.

`artifacts/java-trust-source-v1.json` records 111 certificates and six expired
at its UTC review time. The complete pinned list is retained. This is an
inventory observation, not a trustworthiness, chain-validity or current root-
program membership decision. The candidate is explicitly unapproved for
authentication and is outside GPU 1.49. Trust-policy review, source/update
selection and actual console certificate/hostname/error checks remain required.

The first recipe incorrectly assumed all canonical Git files had LF endings.
Its pin check rejected canonical CRLF certificate files before generation.
The attempt is preserved. The selected recipe verifies the exact raw Git blob
first and only permits LF checkout normalization if that same pinned blob
matches. Every source mode/blob is recorded; no source pin is skipped and no
dependency source file was edited.
