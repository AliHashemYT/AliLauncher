# GPU1.31 integration scope

See native/gpu/window-delivery-v131/README.md and the immutable versioned build,
package, delivery and console receipts for actual state. Missing receipts mean
that step has not completed. The candidate preserves the GPU1.30 library probe,
and adds actual upstream legacy bytecode verification needed by old JOML classes.

The legacy C code is GPLv2 with Classpath exception; the HotSpot resolver is
GPLv2. Original upstream notices and exact source pins remain retained. Host
malformed tests disable only their isolated host VM verifier so the real C
engine can inspect invalid fixtures; production checks remain enabled.

The1.30 target error had no captured message. A missing dynamic libverify is
supported by source analysis and class version, but needs hardware confirmation.
