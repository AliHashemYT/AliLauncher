# Native EC provider integration candidate

This separate revision composes the source-built eight-module image with the
accepted 128 MiB HotSpot Zero VM. `prepare.py` derives new files without changing
completed inputs. `build-vm.py` changes only the exact modules-image byte count;
all 509 other archive members remain identical. `test-image-gate.py` executes
the real old/new configuration and startup gate bodies with failure cases.

`EcRuntimeProbe.java` checks the actual SunEC provider, its platform/module
identity, P-256 ECDH/ECDSA, key encoding and invalid inputs, X25519 and Ed25519.
Its target entry point explicitly requests SUN NativePRNGNonBlocking. No random
provider fallback, network exchange, keys or random output are logged.

`build-reference.py` compiles against the target modules, exercises all 26
functional checks on the unchanged source provider using the Windows
interpreter and explicit host SUN DRBG, and runs seven production JNI cases.
These include the real unavailable target RNG on Windows, controlled success,
wrong count, exception, missing method/signature/class, null environment and
duplicate invocation. Exception messages are excluded. Host results do not
establish target crypto, entropy strength or TLS.

`build-session.py` requires the accepted exact 1.51 console result and produces
a separate 1.52 candidate. It retains the resolver policy, original 58 runtime
payloads other than the modules image, JNI registry, GPU/audio/input and existing tests. It adds one fixture
JAR, one native wrapper and the EC image/one-constant VM change. The trust-store
candidate is deliberately outside this integration; no trust policy has been
approved. Actual PS4 provider and clean-exit evidence is still required.
