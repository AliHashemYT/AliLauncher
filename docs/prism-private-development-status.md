# Private-development authentication status

AliLauncher — created and maintained by AliHashemYT.

Reviewed 2026-11-02. This records the authorization investigation; it does not
enable another application's registration or start an account sign-in.

## Decision

Keep the configurable Prism private-development override disabled until
documented permission for AliLauncher is available. No AliLauncher-specific
permission or explicit private-development exception was found in the reviewed
primary sources. A previous successful technical login is not that permission.
AliLauncher is independent of Prism Launcher and is not endorsed by it.

The permanent registration remains AliLauncher's public-client application ID
`00000000-0000-0000-0000-000000000000`. AliHashemYT reports that Minecraft AppID
review has been submitted and is awaiting approval. Do not describe the Microsoft
registration alone as authorization for Minecraft Services.

## Upstream findings

- [Prism's custom-build policy](https://github.com/PrismLauncher/PrismLauncher#forkingredistributingcustom-builds-policy)
  distinguishes license compliance from its courtesy request to replace or
  disable Prism's API identifiers in changed/rebranded software. This is not a
  finding that all reuse is categorically illegal; it is also not documented
  permission for AliLauncher.
- [Prism's build configuration](https://github.com/PrismLauncher/PrismLauncher/blob/develop/CMakeLists.txt)
  publishes its public client ID and asks rebranded builds to change it. The
  identifier is configurable upstream. Publication does not by itself establish
  authorization for our separate application.
- [Discussion 5474](https://github.com/orgs/PrismLauncher/discussions/5474)
  explains that a client ID identifies the requesting application, rather than
  being an account password or token. This does not remove consent-identity or
  authorization requirements.
- [Issue 6267](https://github.com/PrismLauncher/PrismLauncher/issues/6267)
  concerns a different launcher's reuse. A Prism member declined to pursue that
  case on 2026-10-28. That case-specific decision is not an AliLauncher permission
  grant or a general private-testing exemption.

## Development and production separation

The `dev/private-2.32` branch records the active registration policy in
`config/auth-registration-policy.json`: own registration is the default, Prism
is disabled and its permission flag is false. Its isolated override example is
not a production default. Historical hash-bound sources on preserved branches
are not a current authorization decision and must not be repackaged blindly.

Both modes must retain Microsoft device-code authentication, accurate consent
identity, Xbox/XSTS and Minecraft Services authentication, entitlement checks,
TLS validation, token redaction and Sign Out. Never exchange an authorization
failure for demo/full-game success, spoof ownership, or erase existing sessions
merely because Minecraft Services rejects application authorization.

## Evidence and remaining action

Dev 2.32's physical evidence is separately recorded on `dev/private-2.32` in
`release/dev232-physical-auth.json` and `docs/dev232-auth-result.md`. Microsoft,
Xbox Live and XSTS stages were reached; Minecraft Services returned HTTP 403
before ownership could be checked. The exact server text "Invalid app
registration" was not captured, so it is not a verified response string.

Resume the own-registration test after confirmed Minecraft Services approval.
Alternatively, record explicit third-party permission and its permitted scope
before deliberately enabling an isolated override. No request was sent to Prism
as part of this review. Java 25/26.3 port work can continue independently without
account credentials or proprietary game files.
