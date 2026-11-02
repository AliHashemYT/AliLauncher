# Bounded TLS transport and loopback reference

`Ps4TlsChannel.java` is a transport component around Java17 SSLEngine and
nonblocking SocketChannel/Selector. It bounds encrypted/application buffers,
steps and I/O deadlines, runs delegated tasks, enables HTTPS endpoint identity
for clients, and requires verified close_notify before reporting clean EOF.
Deadline checks are cooperative around cryptographic delegated tasks; they do
not preempt a native cryptographic call. The application's120s worker limit
remains a separate safeguard.

The first target is TLS1.3/AES128-GCM. A caller supplies an explicitly trusted
SSLContext. This component neither selects a system trust store nor installs
a permissive TrustManager. The private probe uses standard SunJSSE PKIX with
a deliberately PUBLIC TEST CA/key/certificate. Those resources are never a
live authentication policy and must not become default launcher roots.

`GenerateTestCertificates.java` deterministically generates two identical
copies of five test resources. Its seeded SHA1PRNG is confined to the host
PUBLIC TEST identity generator; it is not the transport's RNG or a fallback.
The target entry point explicitly selects SUN NativePRNGNonBlocking, while
the interpreted Windows reference explicitly uses host SUN DRBG.

`TlsLoopbackProbe.java` creates fresh contexts per case to avoid session
resumption hiding validation failures. It exercises53 assertions across seven
IPv4-loopback scenarios: verified encrypted HTTP bytes and mutual closure,
wrong host, unrelated root, expired leaf, stalled peer, missing close_notify
and response-size bound. No external host, live credential, account change or
system trust-store change is involved. All sockets/workers must be cleaned up.

The host reference patches the pinned source SunEC provider into an interpreted
Windows JVM and compiles the fixture against the target eight-module image.
Its JSSE/java.base/I/O are host implementations. Its successful seven-case
exchange is not a target TLS result. Source certificates/keys, exact class/JAR
bytes and generator/tool bindings are retained in
`artifacts/java-tls-loopback-reference-v1.json`.

`session.cpp` registers one scoped checkpoint native and unregisters it on
every registered path. The existing4424-entry global JNI registry is unchanged.
Fifteen ordered durable checkpoints identify initialization and each case's
entry/return. Production JNI has12 host cases covering missing/duplicate/short
checkpoints, wrong counts/mask, exceptions, failed lookups and actual target RNG
unavailability on Windows. Only exception types are serialized.

API contracts were checked against the primary
[Java17 SSLEngine documentation](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/javax/net/ssl/SSLEngine.html)
and [SSLParameters documentation](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/javax/net/ssl/SSLParameters.html).
Buffering, delegated tasks and orderly closure remain the adapter's job;
certificate/hostname validation must stay enabled. Public Internet HTTPS,
reviewed production trust/entropy policy and authentication remain later gates.
