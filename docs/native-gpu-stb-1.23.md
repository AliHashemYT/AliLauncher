# GPU1.23 runtime configuration repair

See `native/gpu/window-delivery-v123/README.md` for the failure, exact change
and test sequence.1.22 failed safely before the image/font window and audio.
Its two retained runs are1799980 and2182243. The formal1.22 receipt rejects
full success; no earlier graphics/audio milestones are revoked or broadened.

The new `gpu-security-reference-1.23.json` binds the public OpenJDK security
template and generator. The actual desktop failure/success pair demonstrates
why `java.home/conf/security/java.security` must be part of the runtime layout.
Generation retains the upstream security/provider policy; no custom digest,
disabled hash check, borrowed credential or security-policy bypass is used.

The native exception observer and strict parser preserve future failure details
without recording arbitrary message/stack contents. Expected enum hint1 means
the exact known missing-master-security message; other hints identify approved
fixture assertions. The target exception remains unverified until new logs
are retrieved. The unchanged Java image/font/GPU test must actually pass before
that integration is marked console-verified.
