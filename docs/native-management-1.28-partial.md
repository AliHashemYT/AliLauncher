# GPU 1.28 partial console result

Run 2182790, build 508b6414-59fb-43b8-bfd0-bd1e65a3786b, binds package SHA-256
2fb28280833ec5b0c204834a72d668e574e4759e576da61741d7c14c8aeb6171.
The user reported returning home. Java creation and destruction returned zero,
the native worker joined, and native presentation completed four patterns.

The combined receipt was rejected because management returned code 92 with
java.lang.UnsatisfiedLinkError. Its JNI local frame was popped. The subsequent
Java window/font/audio/input sessions were skipped, so no new pass or regression
is established for them. The exact missing native method message was not saved.

The optional build-level class log reaches IOUtil and FileChannelImpl through
VM.BufferPoolsHolder. Source inspection finds missing net OnLoad and NIO
initialization bindings in this runtime; this is the inferred dependency under
investigation. That log may be overwritten by another launch of this build and
cannot establish individual run identity. The strict run-bound receipt remains
authoritative. Native Play remains locked and 1.25 is the last combined pass.
