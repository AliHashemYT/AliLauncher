# HTTP over the TLS transport: host integration

`Ps4TlsInputStream.java` exposes the existing SSLEngine transport as a single
reader InputStream for `Ps4HttpResponse`. Deadlines and authenticated EOF remain
the transport's responsibility. Closing the stream owns and closes that
transport; the caller must perform orderly TLS shutdown first when appropriate.
The adapter does not choose trust, DNS, request targets, credentials or status
policy. It never catches a truncated TLS error as ordinary EOF.

The host reference uses real encrypted IPv4 TCP loopback with the unchanged
TLS fixture JAR, unchanged HTTP component JAR and pinned source EC provider.
Six cases passed34 checks: Content-Length, chunked extensions/trailers, verified
close-delimited data, short Content-Length rejection, raw TLS truncation
rejection and body-size rejection. Worker threads joined, sockets closed and
the owning stream rejected reads after close. No network or TLS stub supplied
the successful exchanges.

Only the host harness reflects into the existing private PUBLIC TEST fixture
setup to obtain standard PKIX contexts; this is not a launcher API or a trust
workaround. It explicitly uses host SUN DRBG and no live account/key/root store.
The source adapter/test driver compiled against the target eight-module JMODs.
Execution used Windows HotSpot with `-Xint`; this is not the native PS4 Zero VM
or a target java.base execution. The earlier HTTP build helper's informal
"Zero-like" wording describes interpreter-only intent, not VM equivalence.

Exact inputs, tools, logs and output JAR are bound in
`artifacts/http-tls-reference-v1.json`. This is outside GPU1.53 and requires
future target integration. It does not establish Internet HTTPS, approved
production trust, authenticated downloads, atomic file publication, Minecraft
startup or performance. The caller retains status, redirects/origin policy,
hash verification and staged-file commit/discard responsibilities.
