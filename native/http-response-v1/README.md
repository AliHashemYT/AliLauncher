# Streaming HTTP response component

`Ps4HttpResponse.java` streams one HTTP/1.1 GET/POST response to a caller-owned
staging output. It returns status and immutable headers without following
redirects or interpreting authentication data. No whole-body allocation is
needed. Limits cover metadata, line length, fields, chunks and caller-selected
body size. Duplicate/ambiguous framing and unsupported compression are rejected.

The component handles Content-Length, chunked bodies with bounded extension
parsing and discarded trailers, clean transport EOF, interim responses and
bodyless statuses. It propagates incomplete framing, transport and staging
errors. Its strict ASCII metadata subset rejects obsolete folding and non-ASCII
field values. HEAD, CONNECT, HTTP/1.0, upgrades, pipelining, compression and
connection reuse are outside this interface. No full HTTP conformance is claimed.

Framing was reviewed against the primary
[RFC9112](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3), including
[chunking](https://www.rfc-editor.org/rfc/rfc9112.html#section-7.1) and
[incomplete messages](https://www.rfc-editor.org/rfc/rfc9112.html#section-8).
Incomplete bodies remain failures; trailers never become trusted headers.

The caller must supply deadline/cancellation and authenticated TLS. For a
close-delimited body, its source must throw on missing TLS close_notify rather
than report clean EOF. The caller must also check status, hashes, redirects and
origins, discard partial staging files on failure and publish atomically only
after verification. This parser does not make those decisions or own streams.
Errors omit header/body contents. Tokens must never be included in logs.

`build-reference.py` compiled the component and its test driver against the
actual eight-module target JMODs, then passed241 checks on an interpreted
Windows JVM. Tests cover four fragmentation widths, 40KB streaming, ambiguous
framing, malformed chunks/headers, numeric overflow, metadata/body/count limits,
truncation and propagated transport/disk failures. Exact source/tool/module/JAR
bindings are in `artifacts/http-response-reference-v1.json`.

This component is outside GPU1.53. It has no console, actual TLS integration,
Internet download or authentication result yet. The immediate hardware gate
remains the separate53-assertion TLS loopback fixture.
