"""Stage verified official 1.20.1 inputs and explicit native demo launch data.

Game content stays outside source. HTTPS uses the host's default certificate
validation. This does not grant ownership, alter a game JAR or replace sign-in.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, re, shutil, ssl, time, urllib.request, uuid

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path('D:/PS4-Java-Builds/minecraft-launch-content-v1')
SHA1 = re.compile(r'[0-9a-f]{40}\Z')
ALLOWED = {'piston-meta.mojang.com', 'piston-data.mojang.com',
           'resources.download.minecraft.net', 'libraries.minecraft.net'}

def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def checked(path, size, sha1):
    if not SHA1.fullmatch(sha1) or not 0 <= size <= 128 * 1024 * 1024:
        raise ValueError('Invalid official object descriptor')
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha1').hexdigest() == sha1

def fetch(descriptor, target):
    from urllib.parse import urlsplit
    target = Path(target)
    size, sha1, url = descriptor['size'], descriptor['sha1'], descriptor['url']
    if checked(target, size, sha1):
        return binding(target)
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in ALLOWED or parsed.username or parsed.password:
        raise ValueError('Non-official HTTPS origin')
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + '.' + uuid.uuid4().hex + '.part')
    try:
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, context=ssl.create_default_context(), timeout=40) as response:
                    final = urlsplit(response.url)
                    if final.scheme != 'https' or final.hostname not in ALLOWED:
                        raise ValueError('Unexpected redirect origin')
                    count = 0
                    with temporary.open('wb') as stream:
                        while chunk := response.read(128 * 1024):
                            count += len(chunk)
                            if count > size:
                                raise ValueError('Oversized official download')
                            stream.write(chunk)
                if not checked(temporary, size, sha1):
                    raise ValueError('Official download size/hash mismatch')
                if target.exists():
                    # Never replace a previously valid immutable content object.
                    if checked(target, size, sha1):
                        return binding(target)
                    raise ValueError('Existing content object is corrupt: ' + str(target))
                temporary.rename(target)
                return binding(target)
            except (OSError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
    finally:
        temporary.unlink(missing_ok=True)

def permitted(library, platform):
    allowed = not library.get('rules')
    for rule in library.get('rules', []):
        os_rule = rule.get('os', {})
        # Native Orbis has no Mojang desktop classifier. All unconditional
        # Java artifacts apply; desktop-only artifacts are excluded explicitly.
        if os_rule and os_rule.get('name') != platform:
            continue
        if os_rule.get('arch') and os_rule['arch'] not in ('x86_64', 'amd64'):
            continue
        if rule.get('features'):
            continue
        allowed = rule['action'] == 'allow'
    return allowed

def demo_arguments(game, assets):
    # Actual unmodified Main accepts these options. Empty token is deliberately
    # not a credential. Demo mode retains the game's own restrictions.
    name = 'PS4JavaDemo'
    digest = bytearray(hashlib.md5(('OfflinePlayer:' + name).encode()).digest())
    digest[6] = (digest[6] & 15) | 48
    digest[8] = (digest[8] & 63) | 128
    player = str(uuid.UUID(bytes=bytes(digest))).replace('-', '')
    return ['--username', name, '--version', '1.20.1', '--gameDir', game,
            '--assetsDir', assets, '--assetIndex', '5', '--uuid', player,
            '--accessToken', '', '--userType', 'legacy', '--versionType', 'release',
            '--width', '1280', '--height', '720', '--demo', '--disableMultiplayer',
            '--disableChat']

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--assets', action='store_true')
    parser.add_argument('--desktop-reference', action='store_true')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out = Path('D:/PS4-Java-Builds/minecraft-launch-prepare-v1') / stamp
    out.mkdir(parents=True)
    audit_path = ROOT / 'artifacts/minecraft-java-dependency-audit-1.20.1.json'
    audit = json.loads(audit_path.read_text())
    manifest_path = Path(audit['manifest']['path'])
    if binding(manifest_path) != audit['manifest']:
        raise ValueError('Pinned version manifest changed')
    manifest = json.loads(manifest_path.read_text())
    if manifest['id'] != '1.20.1' or manifest['javaVersion']['majorVersion'] != 17:
        raise ValueError('Unexpected Minecraft/Java version')
    session_path = ROOT / 'artifacts/gpu-java-window-build-1.54.json'
    session = json.loads(session_path.read_text())
    replacements = {'org.lwjgl:lwjgl:3.3.1': session['coreJar'],
                    'org.lwjgl:lwjgl-glfw:3.3.1': session['javaGlfwJar'],
                    'org.lwjgl:lwjgl-openal:3.3.1': session['javaAudioJar'],
                    'org.lwjgl:lwjgl-stb:3.3.1': session['javaStbJar']}
    native = []
    desktop = []
    excluded = []
    audit_by_name = {row['name']: row for row in audit['libraries']}
    for library in manifest['libraries']:
        descriptor = library['downloads'].get('artifact')
        if not descriptor:
            continue
        name = library['name']
        if permitted(library, 'orbis'):
            original = audit_by_name[name]['file']
            if binding(original['path']) != original or not checked(Path(original['path']), descriptor['size'], descriptor['sha1']):
                raise ValueError('Original library identity mismatch: ' + name)
            actual = replacements.get(name, original)
            if binding(actual['path']) != actual:
                raise ValueError('Adapted library identity mismatch: ' + name)
            native.append(dict(name=name, official=descriptor, original=original,
                               actual=actual, adapted=name in replacements,
                               target='/data/ps4java/minecraft-1.20.1/libraries/' + Path(actual['path']).name))
        else:
            excluded.append(dict(name=name, rules=library.get('rules', [])))
        if args.desktop_reference and permitted(library, 'windows'):
            file = fetch(descriptor, CACHE / 'desktop-libraries' / descriptor['path'])
            desktop.append(dict(name=name, official=descriptor, file=file))
    client = session['entryClient']
    if binding(client['path']) != client or not checked(Path(client['path']), manifest['downloads']['client']['size'], manifest['downloads']['client']['sha1']):
        raise ValueError('Existing legitimate client identity mismatch')
    assets = CACHE / 'assets'
    index = fetch(manifest['assetIndex'], assets / 'indexes/5.json')
    content = json.loads(Path(index['path']).read_text())
    objects = {}
    for name, row in content['objects'].items():
        p = PurePosixPath(name)
        if p.is_absolute() or '..' in p.parts or '\\' in name or not SHA1.fullmatch(row['hash']):
            raise ValueError('Invalid asset entry')
        if row['hash'] in objects and objects[row['hash']]['size'] != row['size']:
            raise ValueError('Conflicting asset size')
        objects[row['hash']] = dict(size=row['size'], sha1=row['hash'],
            url='https://resources.download.minecraft.net/' + row['hash'][:2] + '/' + row['hash'])
    asset_files = []
    if args.assets:
        def download(pair):
            sha1, descriptor = pair
            return dict(sha1=sha1, **fetch(descriptor, assets / 'objects' / sha1[:2] / sha1))
        with ThreadPoolExecutor(max_workers=8) as workers:
            futures = [workers.submit(download, pair) for pair in sorted(objects.items())]
            for count, future in enumerate(as_completed(futures), 1):
                asset_files.append(future.result())
                if count % 250 == 0 or count == len(futures):
                    print(json.dumps(dict(assetsVerified=count, total=len(futures))), flush=True)
    mappings = fetch(manifest['downloads']['client_mappings'], CACHE / 'mappings/client-1.20.1.txt')
    (out / 'game').mkdir()
    native_cp = [session['entryClientTarget'], *[row['target'] for row in native]]
    # Keep property and argv arrays structured: no shell parsing or token logs.
    native_options = ['-Djava.awt.headless=true', '-Dio.netty.noUnsafe=true',
        '-Dio.netty.noPreferDirect=true', '-Dorg.lwjgl.system.allocator=system',
        '-Dorg.lwjgl.util.NoChecks=false', '-Dminecraft.launcher.brand=PS4Java',
        '-Dminecraft.launcher.version=native-bringup-v1']
    result = dict(schema=1, status='official_inputs_prepared_for_demo_startup',
        outputDirectory=str(out), manifest=binding(manifest_path), audit=binding(audit_path),
        runtimeSession=binding(session_path), client=client, clientTarget=session['entryClientTarget'],
        mainClass=manifest['mainClass'], minecraftVersion='1.20.1', javaMajor=17,
        classpath=native_cp, classpathSeparator=':', libraries=native, excluded=excluded,
        assetIndex=index, assetsRoot=str(assets), assetObjectCount=len(objects),
        assetLogicalEntries=len(content['objects']), assetBytes=sum(x['size'] for x in objects.values()),
        assetsComplete=bool(args.assets), assetFiles=sorted(asset_files,key=lambda x:x['sha1']),
        mappings=mappings, nativeVmOptions=native_options,
        nativeArguments=demo_arguments('/data/ps4java/minecraft-1.20.1/game', '/data/ps4java/minecraft-1.20.1/assets'),
        hostArguments=demo_arguments(str(out/'game'), str(assets)), desktopLibraries=desktop,
        nativeIntegration=dict(core='existing static JNI',glfw='existing Orbis GLFW/EGL',
            opengl='existing Mesa Zink/RADV',openal='existing Orbis OpenAL/AudioOut',
            stb='existing static STB JNI',jemalloc='system allocator configured; game override needs checking',
            tinyfd='not yet integrated',jna='not yet integrated',oshi='platform support needs checking'),
        explicitDemo=True, multiplayerDisabled=True, chatDisabled=True, credentialsUsed=False,
        authenticationComplete=False, gameJarModified=False, certificateValidationBypassed=False,
        actualGameStarted=False, titleScreenVerified=False, consoleTested=False,
        source=binding(__file__))
    report = out/'launch-inputs.json'
    report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(report=str(report),libraries=len(native),assetsComplete=result['assetsComplete'],
                         assetObjects=len(objects),assetBytes=result['assetBytes'])),flush=True)

if __name__ == '__main__':
    main()
