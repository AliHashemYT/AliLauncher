# Static networking inventory

artifacts/network-closure-static-audit-v1.json records a read-only audit of13
networking classes from the exact source-built java.base jmod used by this
runtime. Host javap reads extracted class files directly, rather than substituting
host platform classes. The tool checks declaration descriptors against short
and long JNI names in the actual4415-row TCP candidate registry.

It finds120 native declarations:59 have a matching static name,61 do not.
This is not61 proven blockers. Some methods can be dynamically registered or
unused in the tested path; the audit does not analyze the game call graph.
Conversely, a matching symbol does not establish correct runtime behavior.

Use the per-method list to scope later socket-option, datagram, interface and
address work, then test the actual required paths. Do not interpret it as
TCP/DNS/TLS success or complete native closure. TCP1.39 still needs its own
console result. Existing accepted1.38 selector evidence remains separate.

Source: native/network-closure-audit-v1/audit.py. Outputs, class bytes, javap
logs, tool/source/jmod/table identities and scope are retained under
D:/PS4-Java-Builds/network-closure-static-audit-v1. It performs no console access,
external downloads or source changes. Its completed report must not be overwritten.
