"""Pin live official 26.3 metadata and inventory native port requirements.

This fetches public metadata only, never game JARs, credentials or worlds.
The returned target stays blocked until a real Orbis runtime passes its gates.
"""
from common import *
import urllib.request,urllib.parse

MANIFEST='https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'
def fetch(url,limit=16*1024*1024):
    p=urllib.parse.urlsplit(url)
    if p.scheme!='https' or p.hostname!='piston-meta.mojang.com' or p.username or p.password:raise ValueError('Unexpected metadata host')
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AliLauncher/26.3-port by AliHashemYT'}),timeout=30) as r:
        if urllib.parse.urlsplit(r.url).hostname!='piston-meta.mojang.com':raise ValueError('Unexpected redirect host')
        data=r.read(limit+1)
        if len(data)>limit:raise ValueError('Oversized metadata')
        return data
def plan(manifest,raw):
    row=next(x for x in manifest['versions'] if x['id']=='26.3')
    if row['type']!='release' or hashlib.sha1(raw).hexdigest()!=row['sha1']:raise ValueError('Official version metadata hash/type mismatch')
    meta=json.loads(raw)
    if meta['id']!='26.3' or meta['javaVersion']['majorVersion']!=25:raise ValueError('Target Java/version changed; review before build')
    native=[];java=[];desktop=[]
    for lib in meta['libraries']:
        name=lib['name'];parts=name.split(':');artifact=lib.get('downloads',{}).get('artifact')
        if len(parts)>3 and ('natives-' in parts[3] or parts[3].startswith(('linux-','osx-','windows-'))):desktop.append(name);continue
        if name.startswith('org.lwjgl:') or name.startswith(('com.mojang:jtracy:','net.java.dev.jna:jna:','com.mojang:text2speech:','at.yawk.lz4:')):
            native.append(dict(coordinate=name,officialArtifact=artifact,orbisPortVerified=False))
        else:java.append(dict(coordinate=name,officialArtifact=artifact,metadataRules=lib.get('rules',[])))
    return dict(schema=1,brand='AliLauncher by AliHashemYT',version='26.3',officialVersionEntry=row,
        metadataSha256=hashlib.sha256(raw).hexdigest(),javaFeature=25,classFileMajor=69,
        lwjgl='3.4.3',windowBackend='SDL3',rendererCandidates=['native-vulkan-radv','opengl-zink-if-ported'],
        officialClientDescriptor=meta['downloads']['client'],officialAssetIndex=meta['assetIndex'],mainClass=meta['mainClass'],
        officialArguments=meta['arguments'],javaLibraries=java,nativeIntegrations=native,excludedDesktopNativeArtifacts=desktop,
        root='/data/ps4java/ports/minecraft-26.3',instanceId='i-263-vanilla',instanceName='Minecraft 26.3 Vanilla',
        gameDirectory='/data/ps4java/ports/minecraft-26.3/instances/i-263-vanilla/game',
        defaultXmsMiB=256,maximumHeapMiBUntilPortTested=1536,desktop4GiBDefaultAdopted=False,
        runtimeSelection='orbis-openjdk25',fallbackToJava17=False,compatibility='unsupported-until-native-runtime-verified',
        launchEnabled=False,ownershipVerificationRequiredBeforeGameDownload=True,downloadedGameFiles=False,
        existingInstancesModified=False,existingWorldsUpgraded=False)
if __name__=='__main__':
    out=output('minecraft-26.3-target');manifest=fetch(MANIFEST);m=json.loads(manifest)
    entry=next(x for x in m['versions'] if x['id']=='26.3');raw=fetch(entry['url']);target=plan(m,raw)
    (out/'manifest.json').write_bytes(manifest);(out/'26.3.json').write_bytes(raw)
    target['latestAtFetch']=m['latest'];target['rawMetadata']=bind(out/'26.3.json');target['rawManifest']=bind(out/'manifest.json')
    report('minecraft263-target-v1.json',target)
