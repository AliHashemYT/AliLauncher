# game25 contract (AliLauncher 2.71)

AliLauncher, created and maintained by AliHashemYT.
Made by `python native/mega271/game25/build_contract.py` (also called by build_game25.py).
Receipt: `artifacts/game25-contract271.json` (it names the output folder and the sha256 of the three files).
Packaged as `/app0/game25/contract.json`, `/app0/game25/contract.ini`, `/app0/game25/provided-classes.txt`.

## contract.ini
Exactly 65 bytes: the contract id (64 lower case hex) and `\n`.

## provided-classes.txt
ASCII, `\n` after every line, one class per line in internal form (`org/lwjgl/sdl/SDLInit`, `java/util/List`),
sorted by bytes, no comments, no blank lines, at most 1 MiB. Load it into a HashSet. It holds
- every org/lwjgl class that is safe on this runtime (LWJGL classes that need a missing native function are left out),
- every class of the Java 25 runtime in the package that starts with one of `checkedPrefixes`,
- names that the runtime does not have but that do no harm: what 26.3 and 26.4 already mention, and the classes of code
  parts that never run on the PS4 (java/awt, javax/swing, jdk/jfr, LWJGL's Windows and macOS classes).

## contract.json
UTF-8 (ASCII only), at most 64 KiB. The launcher's own Json class can read it.
```
{
 "schema": 1,
 "contractId": "<64 hex, same as contract.ini>",
 "baseline": {"id":"26.4","releaseTime":"2026-12-08T09:55:40+00:00"},
 "reviewed": ["26.4"],                         versions.ini; never needs an admission file
 "mainClass": "net.minecraft.client.main.Main",
 "javaMajor": 25,
 "versionTypes": ["release","snapshot"],       JSON "type"; other values are refused
 "lwjglSets": [ {"from":"26.4","modules":{"lwjgl":{"name":"org.lwjgl:lwjgl:3.4.3-mojang","sha1":"<40 hex>"}, ... 11 entries}},
                {"from":"26.3","modules":{...}} ],
 "gameArguments": ["--username","${auth_player_name}", ...],   unconditional arguments.game of 26.4, in order
 "nativeLibraries": ["ca.weblite:java-objc-bridge","com.mojang:jtracy", ...],   group:artifact
 "assetIndexPattern": "[A-Za-z0-9._-]{1,32}",
 "limits": {"inputs":512,"classpathBytes":49152,"inputBytes":536870912,"pathChars":400,"receiptBytes":262144},
 "checkedPrefixes": ["org/lwjgl/","java/","javax/","jdk/"],
 "providedClasses": {"file":"provided-classes.txt","sha256":"<64 hex>","count":12345},
 "patchShapes": [ ... see rule B3 ... ],
 "mods": { ... see "Mods" below ... }
}
```
Unknown keys may be added later; ignore them. Refuse schema other than 1.
contractId = sha256 of (contract.json with the 64 characters of contractId replaced by 64 zeros, then the bytes of
provided-classes.txt). The console does not have to check that: comparing contract.json's contractId with contract.ini is enough.

## Admission rules
The order is the order to check in; the first failure is the reason. `reason=` is ASCII, at most 120 characters, without
line ends. The texts are proposals. Missing internet or a broken download is NOT a verdict: write no file.

Stage A (version JSON only; its sha1 must equal the manifest's):
| | rule | reason |
|---|---|---|
| A1 | id matches `[0-9][A-Za-z0-9._-]{0,31}`, has no `..`, and JSON id = asked id; type is in versionTypes | Its version file is not one this launcher knows. |
| A2 | mainClass equal | It starts in a new way. AliLauncher needs an update. |
| A3 | javaVersion.majorVersion = javaMajor | It needs Java <n>. This AliLauncher has Java 25. |
| A4 | the libraries `org.lwjgl:<module>:<version>` (names with exactly 2 colons) give a map module -> downloads.artifact.sha1 that is equal to the map of ONE entry of lwjglSets: same modules, same sha1s | It uses a newer graphics and window library. AliLauncher needs an update. |
| A5 | the set of plain strings in arguments.game equals the set gameArguments. Entries that are objects (rules) are ignored | It has new start options. AliLauncher needs an update. |
| A6 | every library that carries natives is in nativeLibraries (group:artifact). "Carries natives" = its name has 3 or more colons, or it has `natives`, or downloads.classifiers. New pure Java libraries are fine | It needs a new system library: <artifact>. |
| A7 | client and every library that Official25Install would download have url, sha1 (40 hex) and size, 1 <= size <= inputBytes; the planned receipt fits limits (inputs incl. client and asset index; sum of class path length+1; path characters `[A-Za-z0-9._+-]`, path length) ; assetIndex.id matches assetIndexPattern | Its file list is too big or damaged. |

Stage B (client.jar downloaded, sha1 checked):
| | rule | reason |
|---|---|---|
| B1 | version.json in client.jar: id = version, java_version = javaMajor | Its game file does not match its version. |
| B2 | every CONSTANT_Class name in every .class of client.jar (array marks `[` and `L...;` removed) that starts with a checkedPrefixes entry is in provided-classes.txt or is itself a class inside client.jar. CONSTANT_Class covers the owners of member references too | It uses a system part this AliLauncher does not have. |
| B3 | patchShapes, below | per shape |

patchShapes entry:
```
{"class":"com/mojang/blaze3d/platform/NativeLibrariesBootstrap",
 "onMisfit":"no" | "note",         "no" = verdict no with "reason"; "note" = only a log line, the game runs without that fix
 "reason":"...",
 "ifMethodNamed":"loadJNA",        optional: no method with this name = the shape fits (nothing to change)
 "required":false,                 false: class missing in client.jar = fits; true: missing = misfit
 "methods":[["loadJNA","()V"]],    each must be declared exactly once (name, descriptor)
 "memberRefs":[["com/sun/jna/Native","getLastError","()I"]],   each must be in the class's constant pool (Methodref or InterfaceMethodref)
 "absentMemberRefs":[]}            none of these may be there
```
These are cheap constant pool checks. The game process repeats them exactly on the byte code before it changes a class.

Result file: `/data/ps4java/port25/content/versions/<v>/game25-admission.ini` as in the shared contract.
verdict=same only after Stage A AND Stage B. (After Stage A alone keep the answer in memory or in your own file.)
Write it before game25-receipt.ini. Versions in `reviewed` need none.

## Receipt
game25-receipt.ini is unchanged, except that `versionType=` may now be `release` or `snapshot` (the JSON's type).
2.71's game25.bin accepts both; older ones only `release`. Keep `release` for 26.4.

## Mods (contract.json "mods", for mods.auto)
```
"mods": {
 "fabricLoader": "0.20.1", "java": 25,
 "packaged": [ {"file":"fabric-api-0.169.4+26.4.jar","sha256":"...","modid":"fabric-api","minecraft":"~26.4-"}, ... ],
 "link": {"file":"alilauncher-controller-1.1.0.jar","sha256":"...","modid":"alilauncher-controller","minecraft":">=26.4- <26.5-"},
 "controlify": {"class":"dev/isxander/controlify/impl/driver/sdl/SDLNativesLoader","method":"loadFromLwjgl",
                "descriptor":"(Ljava/util/List;)Ljava/util/Optional;","sdlApi":["<64 hex>", ...]}
}
```
- All files lie in `/app0/game25/fabric/mods`. `packaged` is the reviewed set of 26.4 (the offline fallback).
- `link` is never part of `mods=` or `good=` in auto-mods.ini. The game process puts it into mods/ by itself when its range
  fits and Controlify is there. For mods.auto it is enough to know: outside the link's `minecraft` range, or when the
  Controlify gate fails, a newer Controlify would not get the PS4 controller. Keep the newest one that passes.
- Controlify gate: (1) `class` in the jar declares `method` with `descriptor`; (2) the jar (or one nested jar) has the
  folder dev/isxander/sdl/ with the SDL interface classes, and their digest is in `sdlApi`. Digest: take every entry
  `dev/isxander/sdl/<Name>.class` (no further folder) of the one nested jar whose file name starts with `sdl-api-`
  under META-INF/embeddedJars/ or META-INF/jars/; sort by entry name (bytes); sha256 over, for each one, the text
  `<entry name>:<lower case sha256 of its bytes>\n`.
  Game25 repeats the gate. If it fails, the game still starts; AliLauncher's own controls are used.

## auto-mods.ini, details both sides use
Keys and meaning: shared contract. Additions so that both sides compute the same:
- A set is `file:sha256:modid` joined with `;`, without a `;` at the end; empty set = empty value. file matches
  `[A-Za-z0-9][A-Za-z0-9._+-]{0,120}\.jar`, sha256 is 64 lower case hex, modid is `[a-z][a-z0-9_-]{1,63}`.
- Hash for `blocked=`: split the set at `;`, sort the entries (plain string order), join with `;`, sha256 of the ASCII bytes.
- Write plain `key=value` lines (no java.util.Properties.store: it adds a date line and escapes `:`); read with Properties.load.
- `fails` counts failed starts of the current candidate; SERVICES writes fails=0 with a new candidate.
- SERVICES never changes the file while the instance's active.lock exists.
- A new candidate replaces `mods=`; `good=` and auto-mods-good/ stay untouched by SERVICES.
- Extra key written by the game process: `removed=<modid>,<modid>`: the player took these mods out (or replaced them)
  by hand. Do not bring them back by yourself. Clear it only when the player asks for the mods again.
- The game process moves Controlify to mods/disabled-by-alilauncher after two failed starts with a proven set (the player's
  own mod is the usual reason). It then takes it out of `mods=`, adds `controller` to `missing=` and that set to `blocked=`.
- mode=off: the game process adds no packaged mods either. Rollback of a failing candidate still works.
- state=none with empty mods and mode=auto|keep: the game process adds the packaged set at the next start if it fits this
  Minecraft version and is not in `blocked`. So SERVICES may write such a file when the PS4 is offline.
