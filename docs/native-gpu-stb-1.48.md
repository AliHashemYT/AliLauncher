# GPU 1.48 candidate: DNS and random-source prerequisites

GPU 1.47's actual isolated official-client entry validation and earlier 312
selected Java assertions, management, GPU/input/audio and clean VM exit pass.
This revision preserves those exact fixtures, the 128 MiB Zero VM/image,
4424-entry registry, native adapters, stack and 120-second worker deadline.

One new JAR and native session observe three independent prerequisites after
the entry test, before VM destruction:

- Read 64 bytes from `/dev/urandom` with O_NONBLOCK, bounded short-read/EINTR
  handling, close checks, buffer guards and volatile wiping. Only status,
  counts and guard/change booleans are recorded.
- Eight Java address checks, including resolving `piston-meta.mojang.com`,
  validating returned unicast addresses, numeric loopback and malformed-input
  handling. No returned address is logged; this does not prove TLS or a DNS
  query on the wire rather than a valid resolver cache.
- Twelve Java checks using only SUN `NativePRNGNonBlocking`. They exercise
  outputs, seed generation, error paths and cleanup. No default, clock-based,
  scripted or other random provider is permitted on the target.

Unavailable sources are explicit failed subresults; all three observations
are attempted independently so one missing facility does not hide the others.
The VM still closes after an ordinary failure. The overall new session cannot
pass until every prior check and all new operational checks pass. Random-output
smoke checks are not cryptographic-strength certification, and secure entropy
and TLS remain unverified for authentication use. No credentials, HTTP request,
account changes, game/world arguments or physical input exercise are used.

The actual source Java compiles against the seven target modules. Windows
passes the DNS method and explicitly rejects the unavailable Unix provider;
it does not substitute WindowsPRNG. Fourteen production JNI/native-helper
cases check that diagnostic plus controlled I/O, buffer corruption, repeated
interrupts, short/error/closed paths and Java failures. Five additional cases
execute the unchanged entropy method with a supplied deterministic host-only
SPI to check validation and wiping on success/failure. That SPI is absent from
the target JAR and proves no random-source quality. There are 181 new component
receiver cases alongside the retained 1203 schema checks. Console 1.48 is
pending; native Play, authentication, gameplay, Fabric, JIT and performance
remain unverified, as do the historical source/license release qualifications.
