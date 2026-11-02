# GPU1.36: source XML and explicit Log4j lifecycle

Target remains native base PS4 firmware11.00, Minecraft Java1.20.1, Java17 Zero
and eventual Fabric. Native Play stays locked. This private diagnostic is not
a Minecraft game build and establishes no JIT or gameplay performance claim.

## Evidence carried forward

GPU1.35 has two preserved outcomes:1672696 fails logging127/37 but passes the
new35-check NIO fixture;1716250 passes the full collector, all76 original
library assertions, NIO35, management/GPU/input/audio and normal JVM destruction.
The user confirms return home. See `gpu-window-console-1.35-mixed-results.json`.
Do not discard the failed run or claim stable logging from a single full pass.

The last1.35 build-level VM log contains `NoClassDefFoundError:
org/xml/sax/SAXException` while verifying Log4j XmlConfiguration, propagated to
and caught by Netty's logger selection. That log is overwritten on each VM
startup, so it cannot prove the exact first error in the earlier failed run.
The missing XML dependency is established; the sole root cause is not.

## Implementation

`native/xml-image-v1/build.py` builds all1857 java.xml Java sources from pinned
OpenJDK commit4393b4c31a406bdf46aea1c092c1828846a5b962 (use the receipt for the
authoritative source count). The resulting module has2221 class files and146
resources. All6985 prior non-generated image resources remain byte-identical;
only the three loader-map family entries and two jlink metadata entries are
permitted to change. Two independently linked images match exactly.

The image also includes unchanged OpenJDK PropertyChangeEvent and
PropertyChangeListener implementations. They are required by actual Log4j
context startup/stop. The deliberately limited java.desktop module descriptor
exports java.beans and contains only these two classes. **It is not a full
java.desktop, AWT, Swing, clipboard or desktop graphics implementation.** This
scope must remain explicit in future capability/public-release descriptions.

The source-built image is34272920 bytes,SHA256
`0232d374a4862dc22aed3f8e330d8cf072d59bc82ab1a7754fbb25e930075ed3`.
`java-xml-image-v1.json` records each source/class/resource and command. No host
classes are copied into the target. Host tests patch source XML and event
classes into a host VM; that host has its own complete desktop module graph.
The exact smaller target loader map is separately executed/audited.

`build-vm.py` changes only the exact image-size constant in the510-member
HotSpot archive. The other509 members, actual legacy/modern verifiers,
management, signals, native implementations and4371-entry JNI table are retained.
`build-session.py` compiles current bootstrap/main/fault identities, the checked
XML JNI wrapper and a strict final executable. XML checks run after NIO and
before DestroyJavaVM. Their failure remains an application failure.

The16-check Java fixture covers DOM parsing/entities, XPath, transformation,
SAX, StAX, actual Log4j XML configuration, private context startup/stop and
event-class lifecycle. Its explicit in-memory XML has no appenders or remote
entities. The fixture adds no network/XML/JNDI bypass. Existing41+35 library
assertions and NIO7/20/8 are unchanged. Four desktop JNI cases test the real
wrapper's success, wrong result, exception and missing class, including local
frame cleanup, repeated-call rejection and exception-message exclusion.

Each1.36 VM log uses its build UUID **and native run ID**. A later launch cannot
overwrite an earlier run's trace. The receiver requires XML16 plus all existing
result gates and ordered XML invocation/cleanup;887 malformed/partial-record
rejections are recorded, with no synthetic full hardware success accepted.
Private packages retain the five java.xml third-party legal notices in addition
to existing OpenJDK source/global notices. Public binary readiness remains false.

## Reproduction and continuation

Completed reports/sources/frozen copies are immutable. The scripts refuse new
canonical outputs where applicable; use new revisions for changes. Build order:

1. `python native/xml-image-v1/build.py`
2. `python native/xml-image-v1/build-vm.py` and `test-session.py`
3. `python native/xml-diagnostics-v136/build-session.py`
4. `python native/xml-link-checks-v136/test-verifier-link.py`
5. `python native/gpu/stb-runtime-v136/test-session-link-v3.py`
6. Seven `native/gpu/audio-v136/test-*.py` executable inspections.
7. `python native/gpu/window-delivery-v136/schema-reference.py` and `test-freeze.py`.
8. `python native/gpu/window-delivery-v136/package.py`, then read-only stage
   validation, freezing and full FTP readback before any installation request.

Package and transfer status must come from `gpu-java-package-1.36.json` and
`gpu-window-delivery-1.36.json`; this document is not delivery evidence.
Only a new run's typed collector and user outcome establish console execution.
Keep the raw failure if one occurs. No remote console control; installation and
launch remain manual. No repeated physical keyboard/mouse exercise is needed.
