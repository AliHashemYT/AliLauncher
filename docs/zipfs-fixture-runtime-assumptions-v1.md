# ZIP fixture runtime assumptions

The GPU1.42 fixture in native/zipfs-source-v1/ZipFsRuntimeProbe.java uses
Files.createTempDirectory. In the pinned OpenJDK source,
src/java.base/share/classes/java/nio/file/TempFileHelper.java constructs a
SecureRandom and uses the configured temporary directory. The source-provider
host reference uses the host java.base and native filesystem; it does not
verify these Orbis implementation paths.

The fixture therefore exercises temporary-directory creation in addition to
the ZIP provider, Unicode filenames, compression and NIO lifecycle operations.
The accepted previous filesystem fixture uses a native-supplied fresh project
pathname and does not establish createTempDirectory behavior. This is a scope
difference, not proof of a bug or of successful target entropy.

If1.42 reports an exception or stalls inside Java ZIPFS invoke, inspect the
exact associated class-load/exception log before changing the provider. Check
TempFileHelper, SecureRandom/provider initialization and the configured temporary
path as possible prerequisites. Keep completed candidate inputs immutable.
An independent fixture revision can receive an exclusively created project-owned
path if isolation is needed; never substitute a predictable filename while
claiming cryptographic entropy works, and never delete a preexisting path.

If the current fixture passes, it establishes that this bounded archive test
and its temporary-path setup completed in that run. The capability reports
still leave secureEntropyVerified false. Cryptographic source quality, DNS/TLS,
real authentication and game startup need separate evidence.
