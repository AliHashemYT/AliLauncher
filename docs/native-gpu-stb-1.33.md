# GPU1.33: source-built timezone runtime data

GPU1.32 is a partial run:41 old assertions and31 new assertions pass, then
CommonsCompress ZIP sees NoClassDefFoundError from an earlier failed
ZoneInfoFile initialization. Both raw runs and the formal rejection remain.
The exact55/31 failure is reproduced on host by omitting lib/tzdb.dat; adding
source-generated data alone restores63/35 and the combined76 assertions.

This candidate adds the pinned-source tzdb database at runtime/lib/tzdb.dat
with an exact byte/SHA256 preflight. Java probes, official JARs, four-module
image,510-member VM,4347 JNI and graphics/input/audio paths are unchanged.
No timezone property workaround is added. Two independent source builds,
actual Java consumers and missing/repaired same-options tests are required.
All previous packaging/import/ELF/collector gates remain required.

PC repair does not establish PS4 success. User installs and runs manually;
no remote control or repeated physical keyboard/mouse exercise. Native Play
stays locked. JIT, gameplay, network/auth, Fabric and performance remain open.
Private fixture notice and historical source-reproducibility limits remain.
