# Alpha acceptance matrix

AliLauncher — created and maintained by AliHashemYT.

All physical results below are **UNVERIFIED for the alpha candidate**.
Earlier gameplay on the creator's development PS4 is baseline evidence only.
Host synthetic fixtures are never physical passes. No candidate PKG exists yet.

Use a separate invited tester's jailbroken base PS4 on firmware11.00, legitimate
own Java account, empty AliLauncher install and no developer file/cache/account
imports. Do not erase the existing developer installation to simulate this.
If no separate console is available, fresh-hardware acceptance stays unverified.
FTP is not required for the release's ordinary install/sign-in/download/play path.

| Required test | Procedure and evidence | Current result |
|---|---|---|
| Clean clone | Fetch pinned public inputs; build complete runtime/PKG without historical receipts or local binaries; record tool versions/source commit | Blocked: full recipe incomplete |
| Licensing | Review exact binary/source/mod manifest, notices and source/relinking availability; record registration authority separately | Unverified |
| Fresh launch | Install candidate with native package installer; branding/icon, DS4 touchpad/buttons, mouse cursor/click/scroll, physical/onscreen keyboard | Unverified |
| New account | First QR notice names actual Microsoft app; complete Microsoft→Xbox→XSTS→Minecraft ownership/profile | Unverified; registration authority unresolved |
| Remembered session | Quit, reopen and cold PS4 restart; refresh; Sign Out; account revoked/expired; useful stage errors without tokens | Unverified |
| Official download | No preloaded game files; install both supported versions; interrupt/retry; corrupt only a disposable download fixture; hashes/size/repair | Unverified; source recovery fixtures pass on PC |
| Vanilla1.8.9 | NEW isolated1.8.9 world; title/world/DS4/USB controls/audio/network/save/quit/reload | Unverified |
| Vanilla1.20.1 | NEW isolated1.20.1 world; same checks; direct/public server and LAN as applicable | Unverified |
| Fabric/optimized | Separate instance; real loaded mod IDs; Controlify, graphics/audio/LAN; save/reload; Vanilla directories unchanged | Unverified |
| Persistence | Create/rename/clone; restart launcher/PS4; independent options/mods/worlds; original unchanged | Unverified |
| Return lifecycle | Save and Quit→title→Quit Game→launcher→second Play in fresh game process | Unverified |
| Failure recovery | Internet unavailable, rejected TLS certificate, full disk/cancel/corrupt response, denied login; useful retry; no demo fallback | Unverified; selected host checks pass |
| Upgrade | Back up an older AliLauncher test install; upgrade candidate with existing settings/worlds/account; verify no reset/deletion and rescue remains available | Unverified |

Never open a1.20.1 world in1.8.9. Do not automatically change game versions for
existing worlds. Test corrupt downloads in the cache of an isolated test
installation, **not by damaging real saves**. Do not send account tokens,
passwords, device codes, raw account stores or personal chat/server logs.

## Candidate record

Copy `release/alpha-candidate.template.json` to an ignored candidate artifact.
Bind the exact committed source, dependency-lock SHA-256, actual PKG size/SHA-256
and sanitized evidence file for each test. Keep developer/tester evidence scopes
separate. Export sanitized evidence without usernames/UUIDs/tokens/personal data;
retain raw local diagnostics privately if needed. A reviewer's attestation is
required; the gate checks evidence binding, not whether a human told the truth.

```powershell
python scripts/alpha-gate.py --candidate artifacts/alpha-candidate.json --pkg build/alpha-candidate.pkg --lock release/dependencies.lock.json
```

This command must fail until every required gate passes for the same candidate.
Do not create the alpha tag/prerelease early. The branch remains separate from
main/stable until integration is reviewed and physically validated.
