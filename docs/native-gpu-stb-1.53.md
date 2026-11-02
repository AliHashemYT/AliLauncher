# GPU 1.53: bounded Java TLS loopback candidate

This private OpenOrbis candidate extends the accepted GPU 1.52 workload on a
base PS4, firmware 11.00. Build UUID is
`133e47bd-662f-4a1c-a6e9-7ae0b1560296`. Native Play remains locked.

The accepted source SunEC provider, eight-module image, Zero VM, 128 MiB heap,
4424 global JNI mappings, GPU, audio, direct USB input and process-only router
DNS policy are preserved. One Java fixture JAR and one native wrapper are added.
All existing 60 runtime payloads remain unchanged; the new inventory has 61.
The package report now calculates its runtime count from the actual inventory.

The new transport uses Java 17 SSLEngine with nonblocking SocketChannel and
Selector. It bounds buffers, steps and cooperative I/O deadlines, handles
delegated tasks and requires close_notify before accepting clean EOF. The
application worker retains its separate 120-second deadline. Cryptographic
delegated tasks cannot be preempted by the transport's cooperative deadline.

The automatic fixture runs 53 assertions across seven IPv4 loopback cases:
TLS 1.3 encrypted HTTP bytes with mutual closure, wrong hostname, unrelated
root, expired leaf, stalled peer, missing close_notify and response-size bound.
Fresh contexts prevent session resumption hiding certificate failures. Standard
SunJSSE PKIX and HTTPS endpoint verification remain enabled. Target execution
explicitly selects SUN NativePRNGNonBlocking without a fallback.

The included identity is a deliberately PUBLIC TEST CA, certificate and key.
It is confined to this loopback fixture and cannot become the launcher's live
trust policy. No external TLS host, account or credential is used. This test
does not establish Internet HTTPS, production roots, authentication, Minecraft
startup, JIT or gameplay performance. The separate source trust-store candidate
remains unapproved and outside this package.

The interpreted Windows reference passed all seven scenarios and 53 assertions
with the pinned source EC provider. Its JSSE/java.base and I/O remain host code;
this is not PS4 execution. Twelve production JNI cases cover callback order,
missing methods/classes, exceptions, cleanup, wrong counts and target RNG
unavailability on Windows. One scoped callback is unregistered on every
registered path. Fifteen durable checkpoints will locate target failures.

The receiver retains the previous 358 selected Java assertions, management and
graphics/audio/input/lifecycle requirements, then adds exact TLS fields and
ordered checkpoints. Component tests reject malformed TLS, network and EC
claims without manufacturing a complete positive hardware receipt. Actual
console results require a separate package/run-bound receipt and manual exit
confirmation. System DNS, firmware and accounts remain unchanged. Historical
source-reproducibility and dependency-license qualifications remain in force.
