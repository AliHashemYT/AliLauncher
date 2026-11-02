# Native account sign-in, revision 3

The account flow runs inside the fresh game JVM. Microsoft device authorization is followed by Xbox authentication, XSTS, Minecraft Services authentication, a Java entitlement check and a valid Java profile. Licensed launch is permitted only after those checks. Cancellation, missing configuration, TLS failure, rejected registration, missing ownership or a locked vault stop sign-in. Official demo requires its own explicit selection.

`authorizeGameProcess(Path publicConfig, boolean explicitDemo, Ui ui)` retains its existing API. The caller supplies `/data/ps4java/launcher/v1/account-public.ini`. Only the following six nonsecret settings are accepted. Unknown and duplicate settings fail closed. Empty IDs are the distributed default; there is no borrowed registration built into the package.

```properties
publicClientId=
applicationName=
privateDevelopment=false
provider=own
thirdPartyClientId=
thirdPartyApplicationName=
```

For `provider=own`, enter your public-client registration's GUID and actual registered application name. No client secret is supported. A private development override requires `provider=override`, `privateDevelopment=true`, an explicitly supplied third-party GUID and its actual registered application name. The native screen requires a separate confirmation before the device request, marks the name as not independently verified and tells the user to inspect the exact app name on Microsoft's page before approving. Cancel if it differs. A GUID alone cannot prove the consent-screen application name. Do not redistribute a third party's registration as a default.

The native screen presents the visible Microsoft user code and a QR code containing **only** the validated `verification_uri`. The QR code does not prefill a code or encode the device secret. The code is entered on Microsoft's page using the user's phone or another device. Microsoft passwords are never requested in the launcher. The QR implementation is the unmodified C version of [Project Nayuki's QR-Code-generator](https://github.com/nayuki/QR-Code-generator/tree/3c6d0b3cefb4e049dc337e82237c9644399716a8/c), pinned to commit `3c6d0b3cefb4e049dc337e82237c9644399716a8`; the MIT notice is preserved in both source files and `qrcodegen/LICENSE.txt`.

The user explicitly selects a memory-only session or encrypted remembering. Encrypted remembering uses adjacent `account.vault`, AES-256-GCM, PBKDF2-HMAC-SHA256 with 600,000 iterations, a fresh random 16-byte salt and 12-byte nonce for every write, a 128-bit authentication tag, and the selected client GUID bound as authenticated data. The password must contain 12–128 printable ASCII characters and is entered through the physical keyboard or masked controller keyboard, then repeated when creating the vault. This is a **local vault password, never a Microsoft password**. No embedded key, device-derived key, plaintext token file or OS-keystore capability is assumed. Temporary files contain ciphertext only and replace the vault atomically. Failure to unlock, tampering, a different registration, unsupported encryption or an unsupported atomic write stops the remembered-session operation. The user can select memory-only sign-in explicitly instead.

On later launches, unlocking the vault performs a refresh grant and then repeats the Xbox/XSTS/Minecraft/ownership/profile checks. A rotated refresh token replaces the encrypted vault only after verification succeeds. Local sign-out deletes the vault; it does not claim to revoke consent or invalidate all server-side sessions. Microsoft account permissions can be revoked separately on Microsoft's own account page. No refresh token crosses a job, launch ticket, loadexec boundary, environment variable or log. In-memory Java protocol strings are subject to normal JVM garbage collection; mutable password/token buffers are cleared where controlled by this implementation.

`verify.py` produces fresh revision 3 evidence. The offline fixtures cover device-flow polling/cancellation/expiry, identity and entitlement checks, default TLS hostname configuration, strict settings and rejected override confirmation, vault encryption and randomization, wrong-key/tamper/GUID-binding failures, refresh ownership/profile checks and local sign-out. Java is also compiled against the sparse native Java image. Standalone Orbis target compilation of `native_ui.cpp` and `qrcodegen.c` passes. QR scanning, real Microsoft consent/app-name verification, PS4 encryption/storage behavior, and successful physical licensed launch remain separate physical tests; PC fixture success does not establish them.

Build `qrcodegen/qrcodegen.c` as C11 and link its object alongside `native_ui.cpp`. The C implementation avoids a dependency on C++ exceptions.
