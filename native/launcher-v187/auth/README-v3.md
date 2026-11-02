# 1.87 account repair

The frozen `native/launcher-v186/auth/` retains the previous game-process design for provenance. The 1.87 runtime uses `LauncherAccount` at native frontend startup. AccountSession implements device-code, Xbox, XSTS and Minecraft ownership/profile verification with sanitized stage-specific errors.

The game consumes a native-memory capability through an anonymous pipe during Sce LoadExec. No access/refresh token is placed in a ticket, environment, command line or plaintext file. Only a descriptor number crosses argv. Orbis descriptor inheritance remains unverified and fails closed. The game never starts device-code login.

A passphrase-encrypted cold-start vault needs the local vault password. No usable Orbis secure keystore or unattended vault unlock has been established. In-memory refresh does not write secrets. Sign-out clears native capabilities before a fresh image.

Native sign-in borrows screen/input handles after platform API initialization. APIs initialize once per process, handles close/reopen between screens, and held confirmation inputs must be released before the next screen accepts a new action.

The private Prism override stays external and optional, with native confirmation. The human must check Microsoft's exact registered application name before consent. Public defaults contain no borrowed ID. Native code never requests a Microsoft password.

See docs/native-launcher-1.87.md for evidence and physical acceptance gates.
