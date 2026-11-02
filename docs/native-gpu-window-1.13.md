# Native window dispatch tracing 1.13

The two1.12 runs1756598 and1834609 created the native window surface, then
stopped inside eglMakeCurrent before Java startup. Their exact records are
preserved. Native signal-handler installation reported success, but fault files
were empty. No instruction address or definitive crash cause is established.
JVM shutdown is not required for this failure.

Version1.13 preserves the prior window test, adds transparent driBindContext
observation and observes six actual WSI calls: headless surface creation,
surface support, present modes, capabilities, swapchain creation and images.
Argument and output pointers and return values are forwarded unchanged.
Native driver archives remain unchanged. These markers distinguish context
binding from swapchain setup without claiming a driver fix.

The actual observer C source passed125 PC checks with supplied typed endpoints.
The linked ELF has six dispatch-table relative relocations to the WSI observers
and a direct context-binding call to its observer. The receiver rejects missing
dispatch evidence as well as the existing malformed lifecycle/frame results.
PC checks and static interception do not establish console presentation.

Prior Java17/LWJGL GPU correctness from1.10 remains verified. Native window
presentation, Java GLFW window handoff, audio audibility, Minecraft/Fabric worlds
and sustained performance remain pending. Native Play remains locked. Target:
base PS4 firmware11.00, Minecraft1.20.1/Fabric and Java17.
