# Official client entry with source ZIP classes

artifacts/minecraft-main-help-host-reference-v5.json preserves an independent
host observation of the unchanged official Minecraft1.20.1 client. Its
size/SHA1 and actual diagnostic classpath JAR bytes are checked. The command
is Main --help with a128MiB Windows Java17 heap, the source desktop subset
and source jdk.zipfs classes patched into the corresponding host modules.

The actual class-load log identifies ZipFileSystemProvider from the emitted
source ZIP class directory. Execution reaches Main:100 and stops with
MissingRequiredOptionsException for accessToken/version. No credentials or
placeholder tokens were supplied. This remains a failed/incomplete help
attempt, not a successful help command, authentication or game launch. A
Log4j warning also records unavailable JNDI Context support; it does not stop
the observed entry path. No target heap sufficiency or native behavior follows
from the host result.

The v4 observer initially rejected the class-source URL spelling file:/D:,
because Path.as_uri used file:///D:. Its raw logs remain unchanged. The v5
observer decodes and parses the URL before comparing the actual absolute
directory. The runtime/classpath change is otherwise the same. This corrects
evidence association rather than supplying a missing provider or bypassing
the argument parser.

The current console candidate is described in native-gpu-stb-1.42.md. No
official client JAR is added to its package or repository. Network activity
was not monitored; no external-network, DNS/TLS/entropy, world, Fabric, JIT
or performance claim is made.
