# AliLauncher 2.30 — by AliHashemYT

Focused native layout repair for reported overlapping buttons/text in 2.29.
Shared geometry separates profile headers/tabs, Settings, browsers and dialogs.
Labels have bounded cells and ellipses, controls have unique hit IDs, and the
native keyboard draws its buttons once. DS4 pointer speed is 20% lower;
two-finger scrolling, tap/press/Cross and the corrected arrow are preserved.

Workflow: verify_ali.py → build_ali.py → package_ali.py → deliver_ali.py.
See docs/alilauncher-2.30.md for evidence and the short manual UI test.
No game/runtime/Java service changes. All runtime payloads and Java bridge
remain byte-identical to 2.29. Physical UI verification remains pending.
