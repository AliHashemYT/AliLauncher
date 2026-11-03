# AliLauncher Dev 2.45: repair the Java25 discovery networking closure

AliLauncher — created and maintained by AliHashemYT.

## What the physical 2.44 snapshots prove

Run `j25-3024891694`, child `sdl-19556154227`, is the installed 2.44 game.
Four retained snapshots show the main thread WAITING in CompletableFuture.join
from Minecraft.userProperties -> friendsEnabled -> PlayerSocialManager's
constructor -> Minecraft's constructor. The properties, profile and service-key
workers wait on RetryableFetch's discovery readiness through
MinecraftServicesDiscoveryService.getEndpoint/getUrl. This is not a speculative
GPU fence diagnosis: the traced VMA/window/SDL Vulkan surface and present-mode/
format queries returned. No frame was submitted and no game exit was observed.

The old ELF and native registry contain JNI_OnLoad_net but none of the required
InetAddress, Net socket or SocketDispatcher methods. The initial channel build
only included a network library initializer and file-channel primitives. The
first missing-method exception itself was not retained by the physical run.

Inspection of the genuine locally obtained Authlib shows its scheduled fetch
catches Exception, but not Error; completion of its readiness future occurs
after that catch. The actual Authlib host reference reproduces a scheduled
UnsatisfiedLinkError leaving readiness pending, while ordinary no-result
completion still supplies its own normal fallback. Together with the missing
JNI closure, this is a concrete repair target. Do not mislabel the exact first
linkage message as physically captured.

See `docs/evidence/minecraft263-dev244-result.json`. Raw console/VM and bytecode
inspection files remain outside Git. No account storage or world is read.

## Implementation

- Compile genuine OpenJDK25 source at FreeBSD pin
  `2ec605459248a1a1414271800a5af2431cd2dabe`, with its generated Java25 headers.
  Match each original unit to the pinned source archive before integration.
- Add IPv4 address initialization/resolution, TCP socket creation, connect,
  accept, options, read/write, readiness polling, native socket-address layout,
  and BSD/Poll selectors. This is the HTTP/TCP closure, not a claim of all
  datagram/multicast/Unix-domain or Java25 networking functionality.
- Preserve upstream notices. Set the real BSD sockaddr length fields, initialize
  poll output flags and retain the previously tested accept-failure descriptor
  cleanup. Keep upstream's explicit DONT_ENABLE_IPV6 policy and prefer IPv4.
- Replace the minimal initializer object in a private channel-archive copy.
  Extend the real static JNI registry; never substitute Java17 VM objects or
  fabricated native return values. Keep VM, renderer, audio and input archives.
- Initialize SceNet in the fresh game process using the established native setup
  helper. Configure the application-only router DNS policy used by this private
  development environment, preserving the console's update-blocking system DNS.
  Release the owned DNS pool after JVM shutdown. This inherited local router
  setting is not an independently portable public-alpha configuration.
- Before the actual Main, invoke the genuine Authlib public discovery HTTP API
  directly. Its pinned PROD URL is
  `https://discovery.minecraftservices.com/minecraft/client`. This exposes a
  native linkage Error to the existing checked JNI caller, instead of hiding it
  in a scheduled future. Use Authlib's normal timeouts and default JSSE trust/
  hostname verification. No account or token is sent by this public request.
- Record real online metadata as result 0. Ordinary network failures or upstream
  offline metadata are explicitly result 1/deferred; let unchanged Minecraft/
  Authlib perform their own normal failure handling. Do not pre-complete a
  readiness future, supply fake endpoints/properties or bypass ownership.
- Retain the four bounded original-stream snapshots and 23 native observations.
  Regenerate boot hashes from the single table and compile both affected native
  executables. The maximum VM option-array capacity is checked at compile time.

The full 2.44 boot-JAR entries remain identical; only an original startup class
is added. Original game classes, assets and libraries are not bundled into the
PKG. Shared downloaded content and all old-version data remain untouched.

## Verification boundaries

The host reference executes the genuine Authlib failure semantics and a real
public-discovery HTTPS fetch with default certificate validation. This is a PC
result, with no account/ownership check or PS4 networking claim. Target compiler
and header checks cover the new native methods and public BSD socket ABI;
strict final-link/registration checks must pass. The final extracted package
must again pass both early native hashes, all 61 inputs and the 15 stable inputs.

Physical Java25 DNS/TCP/TLS discovery, the actual 26.3 title, controls, audio,
worlds, saving and multiplayer remain unverified. The first captured exception
or new returned native error is the next evidence to investigate. Existing
1.8.9/1.20.1, FO/Controlify, accounts, saves and rescue packages stay preserved.

After full verified FTP delivery, manually install only
`/data/pkg/AliLauncher-Dev-2.45.pkg` as an AliLauncher upgrade. Play the existing
Minecraft 26.3 Vanilla instance and report Mojang/title, the exact error/return,
or continued black. Allow three minutes; leave a stalled/error state with FTP
enabled for collection. No world loading, reset or input exercise is required.
