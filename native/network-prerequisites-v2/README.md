# Explicit native setup before Java DNS

The selected host recipe is `build-reference-v2.py`: 19 real/controlled host
cases, including init/pool failures and DNS skip behavior. Its production
session includes `native_net.hpp`, which uses the actual pinned OpenOrbis
network header. It accepts init code zero, creates a 256 KiB pool and releases
the owned pool after DNS. It does not globally terminate networking or guess
nonzero firmware success codes. The SDK's void destroy call has no status to
validate. Native random/init/pool results are saved as durable scalar markers.

The first `build-reference.py` attempt failed because its host wrapper omitted
the header defining `int32_t`. That source/log/report are preserved; the selected
revision includes the real SDK header in the wrapper. No production source was
changed to solve that test-wrapper failure. The copied random-device source has
CRLF line endings; `source-delta.json` records byte equality false and the
separate normalization report establishes identical logical source. The target
Java fixture is reproduced byte-for-byte and its existing JAR binding is reused.

`build-session.py` creates the 1.49 ELF from 1.48 with one replacement native
component and version-only main/bootstrap/fault edits. `audit-final.py` verifies
the exact three new imports and retained call sites. `test-receipt.py` has 248
component failure/grammar cases and manufactures no full hardware success.
These are host/static checks; the root crash cause and repair are not hardware
confirmed. Preserve frozen versions and use a new revision for future fixes.
