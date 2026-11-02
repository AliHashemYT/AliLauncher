# Additional target Java TLS bytecode reference for1.58

`artifacts/minecraft-source-jsse-reference-v4.json` repeats the35 socket/TLS
assertions and the exact empty-trust precursor using927 class files extracted
from the unchanged target java.base.jmod. The host load log explicitly shows
SSLSocketImpl loaded from that patch directory. These are the source-built
target JSSE classes, plus their security/util, validator, certificate-path and
javax.net.ssl dependencies; the existing source EC provider is also patched.
The host VM, native sockets and remaining Java implementation remain desktop
components. This does not replace the required PS4 run or imply external HTTPS.

The real loops pass. Empty production trust is rejected as SSLException, its
cause contains the same InvalidAlgorithmParameterException/trustAnchors error
seen in157, and the peer closes. No trust anchor, permissive trust manager,
certificate exception or production policy is added.

Earlier narrow host patches are preserved. JSSE-only needed the newer Cache
implementation; adding only Cache then exposed DisabledAlgorithmConstraints'
updated interface. The complete listed dependency packages resolve those host
version mismatches. The third run passed35 assertions but its load-proof checker
assumed forward slashes. The fourth normalizes only Windows path separators
for that proof and passes both scenarios. No target application/image changes
resulted from these host reference revisions.

The new reference is supplementary to the already compiled candidate. Its
separate source/report bindings are retained by the final delivery qualification;
it is not misrepresented as an earlier package input or console result.
