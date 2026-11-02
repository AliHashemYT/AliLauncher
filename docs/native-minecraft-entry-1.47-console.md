# GPU 1.47 accepted console entry validation

Run `2134494`, build `1f8ba5cb-60f4-43c4-80b5-6144d11e6148`, passes the complete
receiver and the user's normal-home confirmation. The package is 584712192 bytes,
SHA256 `0ec323cfbad293eeb82730923f1c0c2fe3f1420804bd299a8d310fe9cac4260a`.

The exact separate official Minecraft 1.20.1 client loads in its isolated URL
loader, resolves its real Main method and produces the required missing
accessToken/version response. All eight entry assertions and ordered checkpoints
pass, including the fresh complete native SHA, code-source/loader checks and
loader closure. This is argument validation, not successful game startup.

The previous 304 selected Java assertions and 19 management checks also pass;
the selected Java total is now 312. Native/Java GPU scenes, window presentation,
STB image/font, input lifecycle, nonzero PCM output and cleanup pass. The worker
joins, VM destruction returns0, and the final marker is shell-exit stage6/code0.
The user confirms return home. There is no native fault record. Audibility and
repeat-run stability are not independently established by this run.

All ten runtime gates pass with the actual 128 MiB VM profile, including its
full bounded mapping audit. The bootstrap and VM agree on Xmx128m/MaxRAM256m;
the latter is a configuration policy, not a measured physical-memory capacity.
The VM remains HotSpot Zero, without C1/C2 JIT.

- [Accepted evidence](../artifacts/gpu-window-console-1.47-success.json).
- [Remaining work](../artifacts/launcher-progress-entry-1.47-success.json).
- [Verified delivery](native-entry-hash-1.47-delivery.md).
- Formal receipt:
  `D:/PS4-Java-Builds/gpu-window-console-1.47/run-20261019T223723062534Z/console-receipt.json`.
- Stable raw capture:
  `D:/PS4-Java-Builds/gpu-window-console-1.47-preflight/run-20261019T222638366517Z`.

No credentials, game/world arguments or account changes were used; the client
was not distributed inside the PKG. Native Play, authenticated startup, worlds,
Fabric, TLS/DNS, secure entropy, game frame rate and shader-pack compatibility
remain unverified. Public binary readiness and clean-rebuild provenance limits
also remain. Next, test the existing Java resolver and explicit Unix random
provider/device before selecting any additional firmware/network adapters.
