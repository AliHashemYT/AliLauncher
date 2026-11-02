# Official client entry-point diagnosis and source ZIP provider

These are PC-only observations using the unchanged cached official Minecraft
1.20.1 client, verified against its official size/SHA-1, and the actual project
JAR order. No game JAR was added to the repository or 1.41 package. No account
credentials or placeholder access tokens were supplied. The command was
net.minecraft.client.main.Main --help; it did not start a game world.

| Attempt | Host settings | Observed stop |
| --- | --- | --- |
| v1 | 32 MiB maximum heap, six requested modules | OutOfMemoryError during signed-JAR verification/ICU normalization |
| v2 | 128 MiB maximum heap, same module set | Main:83, IllegalStateException: No jar file system provider found |
| v3 | 128 MiB maximum heap, jdk.zipfs additionally enabled | Main:100, MissingRequiredOptionsException for accessToken/version |

Reports are artifacts/minecraft-main-help-host-reference-v1.json through v3.
The corresponding immutable recipes are in native/minecraft-main-help-reference-v1.
Each failure is retained as observed; the reports do not call any attempt a
successful help command. The argument parser does not provide a successful
standalone --help path in these attempts. It reaches required-option validation
after the ZIP-provider change; no authentication or game startup follows.

The host VM uses desktop native implementations and host modules, with only
the small source AudioFormat/JavaBeans subset patched. Therefore the memory
threshold and startup behavior cannot be relabeled as PS4 results. The 1.41
diagnostic remains deliberately bounded at 32 MiB; that diagnostic setting is
not established as a sufficient heap for Minecraft.

A separate source component now exists:

- Selected recipe: native/zipfs-source-v1/build.py
- Report: artifacts/java-zipfs-source-v1.json
- Source: 14 unchanged Java files from OpenJDK commit
  4393b4c31a406bdf46aea1c092c1828846a5b962
- Output: 37 class files, source-built jdk.zipfs module archive
- New native headers/bindings: zero
- Fixture: 32 assertions for installed provider/module/platform-loader identity,
  two archive create/write/read/normalize/UTF-8/reopen/close cycles and cleanup
- Negative case: missing provider rejects

The module and fixture compile against the actual six source-built target module
archives. The fixture runs on a host VM patched with the emitted ZIP-provider
classes. Source license notices are retained; no host classes are copied into
the target module. The upstream loader policy places jdk.zipfs in the platform
loader set.

Future native integration must build a new seven-module image, generate the
correct bootstrap/platform loader map, audit preservation and module metadata,
update the exact VM image-size gate, and validate the actual provider's native
filesystem behavior on PS4. Do not put jdk.zipfs into the existing boot set
merely to suppress a loader error. This component is not in GPU 1.41 and has
no linked image or console success. It does not establish secure entropy,
certificate verification, real authentication, Minecraft gameplay or JIT.
