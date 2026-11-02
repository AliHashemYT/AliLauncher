# GPU1.25 automatic event-polling correction

The full frozen1.24 receiver rejected actual run2035306 because keyboardReads and mouseReads were both0. GPU/font/audio and two open/close cycles passed independently; all six owned device handles were closed. Both graphics fixtures lacked glfwPollEvents. Preserve the rejection and partial receipt; do not relax its polling gate or repeat the physical input1.38 exercise.

1.25 adds event polling/error checks after creation and before each frame in the two Java fixtures. The Java17 bytecode is compiled against pinned source-built modules and inspected for both call sites and frame-loop back edges. PNG/font data worker, resources, native input/GPU/audio, registry and security configuration remain unchanged. Native preflight uses the new JAR hashes/sizes. The collector retains the exact strict1.24 input helper.

All normal native ELF/SELF/TLS/import/JNI/payload checks and immutable FTP full readback remain required. Automatic console run only; no typing/mouse exercise. Native Play remains locked.
