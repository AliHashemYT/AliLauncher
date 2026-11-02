# Minecraft 1.8.9 content preparation

This component prepares the authentic official 1.8.9 client, applicable library
artifacts, assets and official logging configuration. It does not itself start a
game or establish that the native PS4 bindings are compatible.

`Legacy189Content` compiles with the existing strict `services/Json.java` and
`services/TrustedHttps.java`. Those dependencies are referenced from the working
launcher source, rather than copied or altered. HTTPS certificate and hostname
verification stay enabled. A change to the reviewed Mojang metadata SHA-1 stops
installation for review instead of silently changing the dependency set.

## Native integration

```java
Legacy189Content content = new Legacy189Content(launcherRoot,
    (stage, completed, total) -> updateNativeProgress(stage, completed, total));
content.prepare(() -> currentVerifiedSessionOwnsMinecraftJava());
content.verify();
Path descriptor = Legacy189Content.configuration(launcherRoot);
```

The ownership callback must reflect the existing launcher's verified, unexpired
Minecraft account session. It is not a way to grant ownership. The production
entry rejects absent/unverified ownership before requesting metadata or game
downloads. The package-private reference entry only prepares publicly available
official files for PC testing; it does not authenticate or launch Minecraft.

Layout below the supplied launcher root:

- `metadata/1.8.9.json`: reviewed metadata, verified against the manifest SHA-1.
- `shared/1.8.9/client.jar`: hash/size-verified authentic client.
- `shared/libraries/<Maven path>`: shared verified Java artifacts.
- `shared/assets/indexes/1.8.json` and `shared/assets/objects/<prefix>/<hash>`.
- `shared/assets/virtual/<index>/<logical path>` if the asset index requests a
  virtual asset tree. The real 1.8 index currently does not request this mapping.
- `shared/logging/client-1.7.xml`: official logging configuration, hash verified.
- `shared/1.8.9/launch-plan.json`: credential-free launch descriptor.
- `shared/1.8.9/installed.json`: inventory and launch-plan hash.

Per-instance game directories must remain under
`instances/<validated instance ID>/game`. This helper neither opens nor copies a
world. Its descriptor retains the official 1.8.9 `minecraftArguments` tokens so
the game bootstrap can substitute the verified account **in memory** immediately
before launch. Do not write expanded access tokens to a descriptor or log.

The plan preserves ordered Mojang rules while evaluating the OS as Orbis. It
retains the reviewed LWJGL 2 Java classes for the native compatibility bridge but
never selects a Linux, Windows or macOS native classifier. JNA, JInput, Twitch,
LWJGL 2, legacy audio, Java 17 compatibility and the legacy logging behavior still
need platform validation; preparation is not a physical launch pass.

The four requested targets are represented honestly: Vanilla, Forge, Optimized
(optional user-provided OptiFine), and Forge Custom. Forge and mod compatibility
are separate work. This helper downloads neither Forge nor OptiFine and makes no
unverified compatibility claim. No Minecraft client JAR or assets are included
in source or intended for distribution inside the PKG.

## PC verification

Run from the workspace root:

```
python native/legacy189/verify.py
python native/legacy189/verify.py --live
```

Results and downloaded public content are written under
`G:/OrbisCraft-Builds/legacy189/run-<UTC>`, outside the source directory. A repeat
run can use `--content-root <previous run>/content` to reuse files only after
verifying each expected hash and size. Fixture tests exercise ownership gates,
integrity mismatch, truncation/oversize, atomic preservation, path escapes,
unapproved HTTPS origins, ordered OS rules, argument placeholders and virtual
asset mappings. None of these tests reads console accounts, saves or tokens.

Official metadata endpoint:
https://piston-meta.mojang.com/v1/packages/d546f1707a3f2b7d034eece5ea2e311eda875787/1.8.9.json

Reviewed client SHA-1: `3870888a6c3d349d3771a3e9d16c9bf5e076b908`, 8,461,484 bytes.
Metadata SHA-1: `d546f1707a3f2b7d034eece5ea2e311eda875787`.

Physical PS4 execution, title, world loading, controls, audio, saving and
multiplayer are not verified by these content tests.
