# Orbis libjava platform properties

`native/libjava/orbis_properties.c` is a replacement for the platform-specific `GetJavaProperties` and `GetStringPlatform` functions in `java_props_md.c`. It compiles against the actual pinned `java_props.h` rather than a copied approximation. In this OpenJDK 17 source, `SystemProps.Raw.platformProperties` in `System.c` consumes this table during startup.

The replacement avoids `uname` and `getpwuid` structures whose SDK layouts have not been established on Orbis. It also avoids locale and timezone mutation. The target metadata is `os.name=Orbis`, `os.arch=amd64`, little endian and a 64-bit data model. UTF-8 is an explicit port policy for filenames, property strings and text output. Locale defaults to English with no assumed country; the launcher may supply an ISO-style language and region.

Before calling `JNI_CreateJavaVM`, the launcher must configure absolute home and temporary directories using `ps4jvm_configure_properties`. The paths are copied into fixed storage and checked through the production Orbis file-metadata adapter. An optional working-directory property is explicitly marked as launcher configuration. When it is absent, a valid bounded `getcwd` result is required. Setting the property does not change native cwd; callers should use absolute profile paths or establish native cwd separately.

The same configuration step performs guarded read-only `getcwd` and `sysctlbyname("kern.osrelease")` calls. It checks adjacent canaries, bounds, termination, absolute normalized paths, UTF-8 and ASCII kernel-release contents. `os.version` contains the returned kernel release when available; otherwise it is `unknown`. A kernel release is not assumed to equal PS4 firmware 11.00. The default `user.name` is `?`, and no PSN or offline activation identifier is requested or exposed.

All essential upstream fields are present: separators, home/work/temp/user strings, UTF-8 and Unicode endianness encodings, target OS/architecture/endian/data-model fields, and display/format language. Country, script, variant, patch level and CPU instruction-set list remain unset when unavailable. Optional ABI and BSD IPv4 fields follow the same upstream preprocessor switches as their consumers. `GetStringPlatform` delegates to the existing `JNU_NewStringPlatform` after upstream `System.c` initializes encoding.

`GetJavaProperties` returns one persistent table and freezes configuration on its first successful call. Later calls do no native discovery or allocation. Invalid configuration cannot partially replace a previously valid table. Missing configuration returns null and, when a JNI environment is supplied, reports an `IllegalStateException`. The cache/configuration boundary uses C11 atomics; no JNI VM_CALLS are used for discovery.

```powershell
python native/libjava/build-properties.py
python native/libjava/test-properties-reference.py
```

The target build creates `build/libjava-properties/liborbis-properties.a` and records inputs in `artifacts/libjava-properties-build.json`. PC verification covers the production implementation with injected bounded OS outputs and directory metadata. It includes unavailable or malformed cwd/kernel release, both output canaries, UTF-8 validation, invalid paths and locale identifiers, failed directory checks, transactional updates, immutable caching and string-conversion delegation. A second build checks optional ABI/BSD table fields. These checks do not claim console JNI execution.

Integration requires replacing the upstream `java_props_md.c` unit in the libjava archive, using exactly the same table-layout preprocessor definitions as `System.c`, and linking the existing JNU and Orbis metadata implementations. Native bootstrap must call the configuration API before Java properties are requested. This adapter does not establish that the rest of libjava is complete or that a VM has started.

Primary source inputs: [pinned table ABI](https://github.com/battleblow/jdk17u/blob/4393b4c31a406bdf46aea1c092c1828846a5b962/src/java.base/share/native/libjava/java_props.h), [pinned property consumer](https://github.com/battleblow/jdk17u/blob/4393b4c31a406bdf46aea1c092c1828846a5b962/src/java.base/share/native/libjava/System.c), and [upstream platform implementation](https://github.com/battleblow/jdk17u/blob/4393b4c31a406bdf46aea1c092c1828846a5b962/src/java.base/unix/native/libjava/java_props_md.c).
