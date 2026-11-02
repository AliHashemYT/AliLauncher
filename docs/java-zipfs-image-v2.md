# Seven-module ZIP-provider image

This is independent follow-up work and is not part of GPU 1.41. The missing
provider was exposed by the PC observations in
minecraft-main-host-entry-and-zipfs-v1.md. No new console result is established.

Selected recipe: native/zipfs-image-v1/build-v2.py.
Report: artifacts/java-zipfs-image-v2.json.
The two independently linked images are identical: 34,453,886 bytes,
SHA-256 19b1f1986ca1472a96fbc1e03959e6f9aa5878ebe3dae54f8887e2113b0b9051.

The previous six bootstrap modules remain in the bootstrap loader. jdk.zipfs
is added to the platform loader, following the pinned upstream loader policy.
The unchanged upstream generator and template produce the new loader-map
source; it compiles against the actual target module archives. Three loader
class files are emitted and checked, with only one changed from the prior
image. No host implementation classes are copied into the image.

The ImageReader audit accounts for every old resource. It preserves 9,357
resources byte for byte, checks all three loader classes against their emitted
source bytes, permits two generated jlink metadata classes, and adds exactly
37 ZIP-provider resources. The new descriptor matches the module archive and
source descriptor's requires/provides/exports. The real generated mapping
function is exercised on the host: six bootstrap mappings, ZIP's platform
mapping and both module sets pass, giving nine mapping assertions.

Three negative cases reject: missing loader classes, the old empty-platform
loader map, and an altered provider class byte. Existing ZIP-provider source
and 32-check host file-lifecycle evidence remain in java-zipfs-source-v1.json.
The new image itself has not executed on PS4.

The first image recipe stopped when its binding checker detected that an
already recorded staging java.base.jmod had been replaced with the updated
loader version. Its source/run remain unchanged. V2 keeps that initial module
snapshot intact and writes a separate final-jmods set for linking. This
preserves the old and new module identities without weakening the checker.

This composition check hashes the actual baseline image/module bytes, source
ZIP component and map-generator inputs. It binds historical reports but does
not rehash every old source-tree input; the report explicitly records
completeHistoricalSourceClosureReverified=false. A future combined build and
fresh full staging must validate that historical closure separately.

Next native integration needs an exact VM image-size-gate update, ZIP fixture
JNI wrapper and final session/link/packaging checks. The target run must verify
provider discovery, the platform loader, actual file operations and cleanup
alongside the existing workload. No whole-game, authentication, JIT, full
desktop, performance or public release readiness follows from this image.
