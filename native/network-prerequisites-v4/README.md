# Network prerequisite revision with process-only DNS policy

The Java fixture, random helper and native Net initialization helper are exact
copies of v3. The session configures the user's router through
`native/dns-policy-v1`, captures wrapper counters and retains DNS/random tests
and cleanup. This preserves console system DNS and update-blocking settings.

`build-reference.py` passed 21 host/JNI cases. Its target resolver-wrapper calls
are injected explicitly; actual Windows DNS and unavailable Unix PRNG results
remain distinct. `test-receipt.py` passed 365 failure cases. Pure production
policy tests and actual PC router observations are bound separately.

Use `build-session-v2.py`, then `audit-final.py`. The original build-session.py
failed at direct LLD because it used compiler-driver option prefixes; its log
and script remain preserved by `dns-policy-link-option-correction-v1.json`.
The v2 recipe changes only those option spellings. It retains the exact old
runtime and adds one native policy object plus the two explicit wrap flags.
Use window-delivery-v151/stage-v2.py and network_gates-v2.py for delivery.
