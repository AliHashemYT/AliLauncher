# EC runtime-image candidate prepared on PC

The [source EC provider](native-ec-source-v1.md) now has a separate eight-module
image candidate. The selected recipe is
[ec-image-v1/build.py](../native/ec-image-v1/build.py), and the completed report
is [java-ec-image-v1.json](../artifacts/java-ec-image-v1.json).

Two independent jlink outputs have identical module-image bytes. The audit
preserves 9394 prior resources, permits the two actual changed module-loader
classes and two regenerated jlink metadata classes, and verifies all 88 added
EC resources against the pinned source build. It also checks the module
descriptor and executes ten actual mapping-function checks on the host. The
new EC and existing ZIPFS modules map to the platform loader. Old/wrong maps
and a mutated EC class are rejected.

The new modules file has 34,673,370 bytes, SHA-256
`ae2c05621bfe79fcfbbed151ca02d0df446e9ce021be3d60743c51206444f59e`.
No native bindings or host class copies are added. This composition step binds
historical reports and audits their relevant archive/image bytes; it does not
rehash the entire historical source closure. The report retains that limit.

This image is outside GPU 1.49 and has no console execution result. Its native
VM archive and exact image-integrity gate have not been built. The active
package continues using the unchanged seven-module image. A later integration
must update those gates, verify source-image startup and crypto operations on
the console, review entropy and trust roots, and demonstrate verified HTTPS
with certificate/hostname failures handled correctly. There is no new
authentication, game, performance or JIT claim.
