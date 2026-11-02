# Security layout review for GPU 1.48

This is a read-only review of the completed candidate's bound files. It is
separate from the package's delivery validation and is not a console result.
The evidence is [network-security-layout-review-v148.json](../artifacts/network-security-layout-review-v148.json);
the inspection recipe is [audit-security-layout.py](../native/network-evidence-v148/audit-security-layout.py).

The selected `java.base.jmod` contains the Unix `NativePRNG`, its `NonBlocking`
and `RandomIO` classes, SunJSSE and `HttpsURLConnection`. The upstream Unix
source at the recorded OpenJDK commit selects `/dev/urandom` for both seeding
and output in its nonblocking variant. The SUN provider registers that variant
only when its device setup is available. These facts explain the explicit
provider choice in 1.48; class presence and output smoke checks do not certify
the console's entropy source. The Windows provider stub is a separate source
and is not evidence of PS4 availability.

The exact image contains seven modules: `java.base`, `java.desktop`,
`java.logging`, `java.management`, `java.xml`, `jdk.unsupported` and `jdk.zipfs`.
Its security configuration names SunEC, but the image does not contain
`jdk.crypto.ec`. A configuration entry alone does not supply the provider.
Before using an EC-dependent TLS configuration, implement and verify the
selected crypto provider and its dependencies. Do not infer HTTPS readiness
from a `SunJSSE` class or a supported-protocol list.

No runtime payload name contains `cacerts`, `jssecacerts` or `truststore`.
This inventory does not rule out custom trust-manager code or external console
files, but the current candidate has not established a reviewed trust-root
bundle. Supply source-bound roots, then verify chain and hostname checks,
console time and bounded network error handling. Never solve a trust failure
by accepting every certificate or disabling hostname validation.

The next console observation remains 1.48's DNS and explicit random-source
fixture. Later HTTPS verification must include an actual successful exchange
and expected failures for an untrusted certificate, wrong host and invalid
validity period. There are no credentials, authentication requests or changes
to the candidate, existing accounts or console state in this review. Native
Play, TLS and cryptographic entropy strength remain unverified.
