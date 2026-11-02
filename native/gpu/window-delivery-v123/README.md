# GPU1.23: restore required Java security configuration

GPU1.22 returned normally in two retained runs but failed in the STB preparation
phase before opening its image/font window. Its gated audio worker did not run.
Its previous native/Java pattern windows and JVM destruction completed. GPU1.21
remains the separately verified complete GPU/OpenAL baseline.

The1.22 package omitted `runtime/conf/security/java.security`. Its unchanged
STB fixture calls `MessageDigest.getInstance("SHA-256")`. A real JDK17 reference
reproduces `InternalError: Error loading java.security file` when that master
configuration is absent, and passes the SHA-256 `abc` vector after the public
OpenJDK generator creates the BSD/amd64 configuration. This is a confirmed
packaging defect; the old console logs did not contain the exact exception.

This version adds the generated configuration and checks its size/digest before
VM creation. The4273 native bindings, runtime image, Java workerJAR, PNG/font,
GPU driver and audio backend remain unchanged. A private native observer now
records bounded exception class names and numeric hints from a fixed approved
fixture/configuration list. Arbitrary exception messages are not exported.

The console test remains automatic: pattern windows, image/font window, tone,
then normal home-screen return. No keyboard/mouse exercise or remote control.
Use `/data/pkg/PS4-Java-GPU-Probe-1.23.pkg` only after upload/readback succeeds.

Before packaging, run the new security reference, native observer checks,
receiver checks, actualELF provider/dispatch/startup/TLS checks and structural
package validation. Source preservation reuses old frozen copies only after
rehashing them and matching original path, size and SHA; all new inputs are
copied and checked. Full-file FTP readback remains required.

New console execution is pending. Native Play stays locked. No Minecraft,
performance, JIT, full OpenGL conformance or shader-pack result is claimed.
