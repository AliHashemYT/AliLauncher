# Native Java runtime data audit v1

Recorded 2026-10-18 for base PS4 firmware 11.00, Java 17 Zero, native
Zink/RADV, Minecraft 1.20.1 and Fabric. This audit leaves GPU1.33 unchanged:
its diagnostic still contains the same 28 libraries and 76 Java assertions,
with source-built timezone data as its sole runtime-data addition.

The next concrete runtime prerequisite is **NIO file/directory access plus
cryptographic policy data**. Adding policy files alone will not enable target
JCE. The existing native filesystem bindings cover metadata, while the JCE
initializer uses readability checks, directory iteration and stream reads.
Those operations also matter to real asset and world loading, so they take
priority over the separately identified selector/socket port.

## Scope and retained evidence

Pinned OpenJDK BSD source root is
`H:\JAVA PS4\.deps\openjdk17-bsd`, commit
`4393b4c31a406bdf46aea1c092c1828846a5b962`. Paths in the source column below
are exact paths relative to that root. Nineteen relevant source/data files
were independently checked against that commit's Git blobs, normalizing only
working-tree CRLF to LF. No dependency source was changed.

* `artifacts/runtime-data-source-audit-v1.json`: source Git-blob bindings,
  actual current jimage inventory, actual native table and source-log bindings.
* `artifacts/runtime-data-audit-host-reference-v1.json`: six actual isolated
  host executions with bound commands, Java source/class, source data,
  fixtures and full diagnostic logs.
* `native/runtime-data-audit-v1/RuntimeDataProbe.java` and
  `build-reference.py`: new host-only experiment sources.
* `artifacts/minecraft-support-tzdb-reference-v1.json`: unchanged combined
  probes reproduce the hardware-shaped 41+31 result without timezone data and
  pass all 41+35 assertions when only source timezone data is added.

The current source-built module image is 23,752,331 bytes, SHA256
`0520795e9c6709d16b13606d06e64ebd27637a60538d35463192351d33473de6`:
`D:\PS4-Java-Builds\java-logging-image-v1\run-20261017T231529399607Z\image-a\lib\modules`.
Its modules are exactly `java.base`, `java.logging`, `java.management` and
`jdk.unsupported`. GPU1.33's recipe requires exactly 47 runtime files: 15
existing runtime/probe files, 17 original library/configuration files, 14
support-library files and `lib/tzdb.dat`. Its session evidence is
`artifacts/gpu-java-window-build-1.33.json`; this audit does not classify a
package, delivery or console run as successful.

No Minecraft game JAR was analyzed or started. These are concrete API-path
requirements and gaps, not a complete Minecraft/Fabric startup dependency list.
Game assets, authorized installation, native services and game/world execution
remain separate from the contents of `java.home`.

## Files required by concrete API paths

All runtime paths in this table are relative to `/app0/runtime`, the candidate's
`java.home`.

| Runtime path | Current 47-file candidate | Requirement and exact source evidence |
| --- | --- | --- |
| `lib/modules` | Present | Required source-image resource store. `src/java.base/share/classes/jdk/internal/jimage/ImageReaderFactory.java:49-51` resolves this path. Boot image classes/resources are not replaced by loose host classes. |
| `lib/tzdb.dat` | Added in 1.33 | Required by legacy timezone initialization and modern region rules. `src/java.base/share/classes/sun/util/calendar/ZoneInfoFile.java:252-262` and `src/java.base/share/classes/java/time/zone/TzdbZoneRulesProvider.java:109-116`. Missing data poisoned `ZoneInfoFile`; the later Commons Compress ZIP constructor exposed `NoClassDefFoundError`. |
| `conf/security/java.security` | Present | Required security configuration. `src/java.base/share/classes/java/security/Security.java:103-106,194-198` throws `InternalError` if it cannot load the primary file. The packaged generated file selects `crypto.policy=unlimited`; the unprocessed source template must not be substituted. |
| `conf/logging.properties` | Present | Default Java logging configuration path in `src/java.logging/share/classes/java/util/logging/LogManager.java:1392-1405`. The current source-generated configuration is already bound and packaged; no extra logging data is justified by this audit. |
| `conf/security/policy/unlimited/default_local.policy` and `default_US_export.policy` | Absent | Needed for the configured JCE policy. `src/java.base/share/classes/javax/crypto/JceSecurity.java.template:307-365,399-403` requires a readable selected policy directory, iterates `{default,exempt}_*.policy`, reads its contents and requires a nonempty default policy. Source files are `src/java.base/share/conf/security/policy/unlimited/default_local.policy` and `default_US_export.policy`. A future port should retain both selected upstream files; the source code's minimum condition is a nonempty parsed default policy, not a hardcoded two-file count. |
| `lib/security/default.policy` | Absent | A conditional hard requirement when `Policy.getPolicy()` initializes the default `PolicyFile` provider. `src/java.base/share/classes/sun/security/provider/PolicyFile.java:342-348,485-504` always reads this file and throws `InternalError` on failure. Source: `src/java.base/share/lib/security/default.policy`. Existing 76 assertions do not establish this API path. |
| `conf/security/java.policy` | Absent | Additional configured policy, rather than the mandatory built-in policy above. `PolicyFile.java:381-386` can use its static policy fallback when no configured policy URL loads. Source: `src/java.base/share/conf/security/java.policy`. A host case successfully initialized Policy with only source `lib/security/default.policy`; missing this optional file therefore differs from missing `default.policy`. |
| `lib/security/cacerts` | Absent | Needed for the intended default public trust configuration unless an explicit authorized trust store is supplied. `src/java.base/share/classes/sun/security/ssl/TrustStoreManager.java:71-82,132-164,365-394` tries the selected trust store, then the default source store; no readable file yields no key store. Missing data can leave an initialized trust manager with zero accepted issuers, not an immediate startup exception. `src/java.base/share/classes/sun/security/util/FilePaths.java:34-35` defines the default path. |

The two selected source unlimited-policy files are 193 and 146 bytes, SHA256
`8d8a318e6d90dfd7e26612d2b6385aa704f686ca6134c551f8928418d92b851a` and
`758b930a526fc670ab7537f8c26321527050a31f5f42149a2dda623c56a0a1a9`.
The source `default.policy` is 10,213 bytes, SHA256
`84d5057b12f2ed66aaa7c2027a5f06b461416eee879c1f4d242ff19dab9f400c`.

An existing **source-generated** `cacerts` is already bound by
`artifacts/openjdk-runtime-image.json`: 124,591 bytes, SHA256
`f38b9650b5fb8c2047e46eb3886c2fdff007aaf9a7e2c1d597b3921a28686af7`,
at `D:\PS4-Java-Builds\runtime-image-repro\run-20261007T172503721034Z\lib\security\cacerts`.
Its generator recipe is `native/openjdk/build-runtime-image.py:318`, using
`make/data/cacerts`. This is a pinned-data provenance fact, not evidence that
any HTTPS endpoint, certificate chain, clock or hostname was validated.

## Other external configuration and security metadata

These files must not be described uniformly as either mandatory startup data
or harmless omissions. Their actual fallback behavior determines priority.

| Runtime path | Behavior if absent and next action |
| --- | --- |
| `lib/security/jssecacerts` | Optional alternate store checked before `cacerts`; it is not a second required trust store. Avoid silently introducing an alternate store. See `TrustStoreManager.java:71-82,132-164`. |
| `lib/security/blocked.certs` | `src/java.base/share/classes/sun/security/util/UntrustedCertificates.java:51-83` catches a missing/read failure; without its `Algorithm` property, `isUntrusted` returns false. Thus absence omits the upstream blocked-certificate fingerprint check. Restore source-generated metadata before claiming the default TLS/certificate policy is complete. `make/modules/java.base/gendata/GendataBlockedCerts.gmk:27-34` generates it from `make/data/blockedcertsconverter/blocked.certs.pem`. This conversion is missing from the current custom image-data recipe. |
| `lib/security/public_suffix_list.dat` | `src/java.base/share/classes/sun/security/util/DomainName.java:190-230` returns no suffix rules when the file is absent. `src/java.base/share/classes/sun/security/util/HostnameChecker.java:347-359` then skips its public-suffix wildcard restriction when no suffix is known. Preserve this metadata for the eventual hostname-validation stage. `make/modules/java.base/gendata/GendataPublicSuffixList.gmk:27-35` converts `make/data/publicsuffixlist/public_suffix_list.dat` into the runtime ZIP-formatted data; copying the source text directly is not the conversion. The current custom image-data recipe does not generate it. |
| `conf/net.properties` | Optional for class initialization: `src/java.base/share/classes/sun/net/NetProperties.java:62-77` catches read errors and keeps no file defaults. It is **not** `lib/net.properties` despite stale comments in that class. Source defaults include `jdk.http.auth.tunneling.disabledSchemes=Basic` at `src/java.base/share/conf/net.properties:93`; `sun/net/www/protocol/http/HttpURLConnection.java:257-260` consumes that setting. Absence therefore changes the default HTTP proxy-authentication policy. Before HTTP tests, construct the target configuration from pinned shared and Unix source fragments; do not copy a Windows host configuration or treat defaults as verified. |
| `lib/fstypes.properties` | Optional filesystem feature hints: `src/java.base/unix/classes/sun/nio/fs/UnixFileStore.java:307-317` returns empty properties after an I/O failure. FileStore/native functionality still needs its own port. |
| `conf/chronology/*` | Optional custom chronology definitions; the built-in Hijrah data is a class resource. `src/java.base/share/classes/java/time/chrono/HijrahChronology.java:827-840,1043` distinguishes module resources from optional custom configuration. No current probe requires a custom chronology directory. |
| `conf/management/*` | Conditional remote-JMX authentication/agent configuration. This diagnostic does not enable remote management; buffer-pool/MXBean tests do not require a remote-agent configuration tree. |
| `lib/jspawnhelper` | Conditional native executable for Unix process launch: `src/java.base/unix/classes/java/lang/ProcessImpl.java:146`. A Windows helper is unusable on Orbis, and file copying does not implement target process spawning. No current probe requests a child process. |
| `release` | No demonstrated requirement for these embedded-VM diagnostic paths. Runtime/tooling introspection may use it separately. The actual restricted host experiments use homes without this file; this does not establish every launcher or third-party introspection path. |

No default trust manager, hostname checker or certificate verifier was replaced
or disabled during this audit. No certificate verification bypass is proposed.

## Resources already inside the image

| Item | Evidence and implication |
| --- | --- |
| Currency data | `src/java.base/share/classes/java/util/Currency.java:217-219` loads `/java/util/currency.data` as a class resource. The actual current image contains it. `native/openjdk/build-runtime-image.py:314-315` generates it into `classes/java/util/currency.data`. `Currency.java:240-263` treats external `lib/currency.properties` as an optional override. Do not add external `currency.data`. |
| Standard/BSD charset mappings | The actual image contains 199 `sun/nio/cs` classes and no nonclass files in that tree. `src/java.base/share/classes/java/nio/charset/Charset.java:309` uses its standard provider. `make/modules/java.base/gensrc/GensrcCharsetMapping.gmk:28-53` selects BSD mapping generation; `make/data/charsetmapping/SingleByte-X.java.template:58-70` and `DoubleByte-X.java.template:59-83` embed mapping tables. No loose mapping files are missing for these charsets. |
| Additional charset module | `jdk.charsets` is absent. Its optional `SJIS_0213` implementation reads class-relative `sjis0213.dat` at `src/jdk.charsets/share/classes/sun/nio/cs/ext/SJIS_0213.java:79-84`, and `make/modules/jdk.charsets/Java.gmk:26` includes that resource in its module. An unsupported charset would require a demonstrated module need and source build; copying arbitrary external charset files would not add its provider. |
| Current-runtime JRT filesystem | The image already includes `jdk/internal/jrtfs/JrtFileSystemProvider.class`. `src/java.base/share/classes/jdk/internal/jrtfs/JrtFileSystemProvider.java:101-109` creates the current runtime filesystem directly. Its explicit foreign-home `env["java.home"]` branch at lines 114-128 loads that home's `lib/jrt-fs.jar`. The latter is a conditional cross-home/tooling path, not a missing file for normal current-runtime resource access. `src/java.base/share/classes/jdk/internal/jimage/NativeImageBuffer.java:42,48` still requires the actual native jimage integration, which is separate from JAR presence. |

## Six executed host cases

The new host reference uses the original four-module limit, 32 MiB heap and
source loader/logging/management patch options. Each Java home is new and
isolated. Host `lib/modules` and Windows `lib/tzmappings` are explicitly
retained as **host execution support**, alongside the source timezone data and
target-bound `java.security`. No host CA store or host policy data was used.
Candidate1.33 files and reports remain unchanged.

| Case | Actual outcome |
| --- | --- |
| Missing JCE policies | Process rejected with `ExceptionInInitializerError`, caused by `SecurityException: Can't read cryptographic policy directory: unlimited`. |
| Both source unlimited policies present | Seven assertions pass: selected policy, allowed AES key length, SunJCE selection, AES known ciphertext, AES decryption and an AES/CFB8 encrypt/decrypt round trip. |
| Missing `lib/security/default.policy` | `Policy.getPolicy()` rejects with `InternalError: Failed to load default.policy`. |
| Source `default.policy` present | Policy initializes successfully even though optional `conf/security/java.policy` remains absent. |
| Missing default trust store | Default X509 trust manager initializes with **0 accepted issuers**. This is not a successful trusted connection. |
| Source-generated `cacerts` present | Default X509 trust manager loads **111 accepted issuers**. No handshake or certificate-chain validation was attempted. |

Full experiment directory:
`D:\PS4-Java-Builds\runtime-data-audit-v1\run-20261018T062124193670Z`.
The Java key/plaintext/IV values are public fixed test fixtures. They test
algorithm/data reachability; they do not generate a session key or establish
target secure entropy. These are host OS/native and host `java.base` results,
not execution of the source-built Orbis base runtime.

## Native closure and next bounded stage

The actual current 4,347-entry table bound by
`artifacts/hotspot-nio-init-v1.json` contains only these filesystem dispatcher
entries: `getcwd`, `init`, `stat0`, `strerror`. Its absence of additional
filesystem operations is recorded in `runtime-data-source-audit-v1.json`.

JCE first checks directory type/readability, then enumerates and reads policy
files. `JceSecurity.java.template:354-365` reaches
`src/java.base/unix/classes/sun/nio/fs/UnixFileSystemProvider.java:272-311,402-442`,
`UnixDirectoryStream.java:90,165`, and `UnixNativeDispatcher.java`.
The required closure includes the actual path's stat/readability operations
(`stat1`/`access0` as selected by this source), `opendir0`, `readdir`, `closedir`,
and file opening/reading/closing. `open0`, dispatcher `read`/`close0`, and
`sun.nio.ch.FileDispatcherImpl` read/close operations are also absent from the
current table. The exact initialization/error/cleanup closure must be traced
when implementing it; metadata success does not cover these operations.

1. Keep1.33's timezone repair and unchanged76 assertions intact until its
   hardware receipt passes. This audit introduces no candidate payload change.
2. Build one bounded NIO file/directory stage: exact reads of packaged source
   policy fixtures, access checks, enumeration, missing-path/readability errors
   and all handle cleanup. Preserve real platform error semantics. This is
   useful to both JCE initialization and later assets/world storage.
3. Combine that closure with the selected source JCE policy files and
   `lib/security/default.policy`; execute meaningful AES/CFB8 and further
   required cryptographic operations in the same VM as the existing library
   and GPU checks. Do not make repeated console builds that merely add one
   unexercised file at a time.
4. Before generating keys, login tokens or TLS sessions, establish a target
   secure entropy backend independently. The configured `securerandom.source`
   is `file:/dev/random`. `src/java.base/unix/classes/sun/security/provider/NativePRNG.java:134-190`
   requires readable random-device sources; `src/java.base/share/classes/sun/security/provider/SeedGenerator.java:88-139`
   can fall back to its threaded generator if OS seeding is unavailable. No
   target entropy path or fallback quality was tested here. A target crypto
   stage must prove its intended secure OS source and failure behavior; fixed
   seeds, zero bytes or an assumed fallback are not a repair.
5. Treat algorithm providers, sockets/DNS and TLS as separate dependencies.
   `SunJCE` and `SunJSSE` belong to `java.base`, but a provider name in
   `java.security` does not install its module. The current image lacks
   `jdk.crypto.ec`/`jdk.crypto.cryptoki`; determine needed algorithms from actual
   bounded operations rather than adding every advertised provider. This
   audit does not infer a blanket native-library requirement for SunEC.
6. For default public TLS, bind source-generated `cacerts`, blocked-certificate
   and public-suffix metadata plus the intended source networking
   configuration; then exercise trust validation, expiry/clock checks and
   hostname rejection with known positive/negative fixtures. Keep all
   verification enabled. Accepted-issuer counts alone prove none of these.

The KQueue/selector and Java/Netty TCP loopback work identified earlier remains
necessary for networking. The filesystem/JCE closure is the next more direct
bounded runtime stage because it also blocks local cryptographic initialization
and broader file access.
