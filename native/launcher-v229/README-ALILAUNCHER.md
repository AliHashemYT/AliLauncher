# AliLauncher 2.29 — by AliHashemYT

Focused native-launcher repair for unusable controller navigation reported on 2.28.
Use the DS4 touchpad as a trackpad: slide to move, tap or press/Cross to select,
two fingers to scroll, Square for context, Circle for back. D-pad retains the
existing focus fallback. The visible cursor is now a connected outlined arrow.

Workflow: verify_ali.py → build_ali.py → package_ali.py → deliver_ali.py.
Documentation: docs/alilauncher-2.29.md at the workspace root.
No Minecraft/controller-mod/JVM/GPU/service changes. Entire runtime payload set,
including the Java bridge, remains byte-identical to 2.28. Physical verification
is pending until the user tests the new package on their PS4.
