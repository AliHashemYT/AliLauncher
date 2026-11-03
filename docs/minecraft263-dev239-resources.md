# AliLauncher Dev 2.39: checked real paths for authentic resource archives

AliLauncher — created and maintained by AliHashemYT.

## Physical 2.38 result

The creator reports code -1 and return to AliLauncher. Read-only collection
matches native run `j25-2996467831`, graphics child `sdl-18023444537`, and build
`alilauncher-minecraft263-v238-99bc14a2d59f492e`.

- Account capability, fresh-instance gate, all game input hashes, JNI
  registration and `JNI_CreateJavaVM` passed. VM creation returned 0 at
  9.301504 seconds; actual Minecraft bootstrap began at 9.351074 seconds.
- The genuine legacy verifier again checked major 46 and returned 1.
- Minecraft progressed beyond native-library loading into its constructor,
  reaching `ClientPackSource`, `VanillaPackResourcesBuilder` and JDK ZIPFS.
  The previous `lwjgl_opengl` failure did not recur. This is selected native
  bootstrap evidence, not proof of an available GL context or rendering.
- First Java failure:
  `UnsatisfiedLinkError: byte[] sun.nio.fs.UnixNativeDispatcher.realpath0(long)`.
  It occurs through `UnixPath.toRealPath`, `ZipFileSystemProvider.newFileSystem`,
  `FileSystemUtil.safeGetPath` and the vanilla pack builder; the actual Main
  frame is now `Main.main(Main.java:278)`.
- A real crash-report file referenced by this run was retrieved and preserved
  separately. The prior `mkdir0` report-saving failure did not recur. This
  proves that selected report-writing path, not all filesystem operations.
- Process exit -1 occurred at 44.476806 seconds. The public error notice and
  instance release returned 0. The creator confirms return to the launcher.
  A normal game quit or JVM destruction is not established.
- Video snapshots still record zero submitted/acknowledged frames and 0x0
  dimensions. No title, gameplay, controls, audio or performance pass exists.

Raw console and crash-report data stay outside Git. Sanitized evidence is in
`docs/evidence/minecraft263-dev238-result.json`.

## Repair and scope

Compile the established project `nio-realpath-v1` resolver and JNI adapter
against the genuine generated Java25 `(J)[B` contract. Register its real symbol
in the existing bounded static JNI table and add the two new objects only to
a private copy of the 2.38 bootstrap archive.

The resolver checks that every prefix exists and that nonfinal components are
directories. Dot and parent components are resolved only after these checks.
Missing prefixes, wrong file types, invalid or oversized inputs, and short
output buffers remain errors. JNI returns exact UTF-8 bytes without a trailing
NUL. Symlinks remain explicitly unsupported and are rejected; no unchecked
lexical path is returned as a supposedly verified canonical path.

The existing guarded kernel metadata provider supplies the real filesystem
checks. No Java17 VM/JNI object is substituted. The Java25 VM/image, C1 policy,
61 game inputs, all existing native providers, all 15 Java17 preflight inputs,
account bridge, ownership/TLS checks and world paths remain unchanged.
Frontend sources are copied unchanged into the new build directory before
compilation so their quoted identity header resolves to the actual new build.

## Host evidence and its limits

The production resolver and JNI body pass 1,618 checks (272 native checks),
including path-prefix semantics, UTF-8, bounds, errors, symlink rejection,
pending-exception preservation, JNI arrays and real host VM cleanup. Metadata
responses at the filesystem boundary are injected; this is not PS4 execution.

The actual source-built BSD `jdk.zipfs` module opens 59 authentic local client,
library and launcher archives through host Windows I/O. It reads the real
language resource and 89 shader files (80,106 bytes), comparing shader sizes
and CRCs against an independent ZIP reader. It also checks directory/channel
reads and missing-archive rejection. All archive hashes match before and after.
This tests genuine ZIPFS/resource handling, not the PS4 I/O boundary. No game
code/assets or raw inspections are copied into Git or the launcher PKG.

Native checks must prove the new symbol is linked, original providers and all
preflight/classpath rows are preserved, and both executables link strictly.
Packaging must extract and compare every payload and preserve the account
storage keystone. FTP delivery uses one session, a unique filename and complete
SHA-256 readback. Build trees and receipts remain outside Git.

This is private incremental development using recorded local dependencies;
fresh-install/public-alpha readiness and registration approval remain separate.
The personally configured temporary authentication provider remains private;
there is no redistribution permission or ownership bypass implied here.

## Next physical test

After verified upload, install only `/data/pkg/AliLauncher-Dev-2.39.pkg` as an
upgrade. Select the existing **Minecraft 26.3 Vanilla** profile and Play. Report
the furthest stage/error. If the actual title appears, briefly check menu input
and sound, then Quit Game. No world loading/reset is needed. If startup shows
no stage change for three minutes, leave it open with FTP enabled; leave errors
visible without launching an older build. Keep all older-version worlds in
their existing instances.
