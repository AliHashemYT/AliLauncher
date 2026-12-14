"""AliLauncher by AliHashemYT. Assemble 2.63 from the delivered 2.62 payload.

Adds game25.bin and /app0/game25/ (boot.jar, versions.ini, ready.ini): the generic Java 25 + SDL3 route,
listing 26.4. Changes eboot.bin and game-c2.bin (2.63 frontend objects) and the launcher jar (install hook +
Official25Install). game263.bin, game263/* and jre25/* stay byte-identical to 2.62: game263.bin is carried
over as delivered, not converted again.
"""
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, SDK, bind, output, report, run

VERSIONS = ['26.4']


def load(name):
    return json.loads((ROOT / 'artifacts' / name).read_text(encoding='utf8'))


def validator(version):
    path = HERE.parent / version / 'verify_package_structure.py'
    spec = importlib.util.spec_from_file_location('validator_' + version, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def checked(cmd, out, label, cwd=None):
    row = run(cmd, out, label, cwd=cwd)
    assert not row['exitCode'], row['log']['path']
    return row


def main():
    assert subprocess.check_output(['git', 'branch', '--show-current'], text=True).strip() == 'experimental/java25'
    assert not subprocess.check_output(['git', 'status', '--porcelain', '--', str(HERE)], text=True).strip(), 'commit native/mega263 first'
    source = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    old = load('alilauncher-dev262-package-v1.json')
    front253 = load('frontend253.json')
    front = load('frontend263.json')
    c2 = load('game-c2-263.json')
    game25 = load('game25-263.json')
    game263 = load('minecraft263-game262.json')
    # Offer only versions game25.bin was link-checked and scope-scanned for.
    assert VERSIONS == game25['versions'], (VERSIONS, game25['versions'])
    for row in [front['executable'], front['jar'], c2['executable'], game25['executable'], game25['bootJar'], old['package']]:
        assert bind(row['path']) == row, row['path']
    for row in front['sources'] + list(game25['sources'].values()):
        assert bind(row['path']) == row, row['path']
    out = output('alilauncher-mega263-package')
    print(out, flush=True)
    stage = out / 'package'
    shutil.copytree(Path(old['outputDirectory']) / 'package', stage)
    for row in old['payloads']:
        if row['target'] != 'sce_sys/param.sfo':
            assert bind(stage / row['target'])['sha256'] == row['sha256'], row['target']
    v = validator('launcher-v231')
    v25 = validator('minecraft-263')
    prior = load('alilauncher-dev251-package-v1.json')
    auth = prior['commands'][0]['command'][-1]
    commands = []
    images = {}
    modules = prior['structure']['needed_modules']
    game_modules = prior['additionalNativeImages']['game263']['oelf']['needed_modules']
    for target, row, allowed in [('eboot.bin', front['executable'], modules), ('game-c2.bin', c2['executable'], modules),
                                 ('game25.bin', game25['executable'], game_modules)]:
        elf = Path(row['path'])
        dest = stage / target
        if dest.exists():
            dest.chmod(0o666)
        oelf = out / (target + '.oelf')
        commands.append(checked([SDK / 'bin/windows/create-fself.exe', '-in', elf, '-out', oelf, '--eboot', dest, '--paid',
                                 '0x3800000000000011', '--authinfo', auth], out, 'convert-' + target))
        images[target] = dict(lifecycle=v.validate_lifecycle(elf), tls=v.validate_tls_layout(elf, oelf),
                              converted=v.validate_self(dest, oelf, True, bytes.fromhex(auth)), imports=v25.validate_oelf(oelf, set(allowed)))
    # The launcher jar, and /app0/game25.
    jar = stage / 'runtime/ps4-real-minecraft-launch.jar'
    assert bind(jar)['sha256'] == front['baseJar']['sha256']
    jar.chmod(0o666)
    shutil.copyfile(front['jar']['path'], jar)
    g25 = stage / 'game25'
    g25.mkdir()
    shutil.copyfile(game25['bootJar']['path'], g25 / 'boot.jar')
    (g25 / 'versions.ini').write_bytes(('# Minecraft versions on the generic Java 25 + SDL3 route (game25.bin).\n'
                                        + ''.join(x + '\n' for x in VERSIONS)).encode())
    (g25 / 'ready.ini').write_bytes(b'schema=1\nroute=game25\nstatus=experimental\nnativeJava=25\ngraphics=vulkan\n')
    meta = stage / 'alilauncher-build.json'
    metadata = json.loads(meta.read_text())
    build_id = 'alilauncher-mega-dev263-' + game25['executable']['sha256'][:16]
    metadata.update(version='2.63', frontendVersion='2.63', buildId=build_id, game25BuildId=game25['buildId'],
                    game25Versions=VERSIONS, sourceCommit=source, physicalPS4Tested=False)
    meta.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf8')
    shutil.copytree(HERE, stage / 'sources/mega263', ignore=shutil.ignore_patterns('__pycache__'))
    doc = 'alilauncher-mega263.md'
    shutil.copyfile(ROOT / 'docs' / doc, stage / doc)
    tool = SDK / 'bin/windows/PkgTool.Core.exe'
    sfo_file = stage / 'sce_sys/param.sfo'
    sfo_file.chmod(0o666)
    for key in ['APP_VER', 'VERSION']:
        commands.append(checked([tool, 'sfo_setentry', sfo_file, key, '--type', 'Utf8', '--maxsize', '8', '--value', '2.63'], out, 'sfo-' + key))
    manifest = stage / 'c1-payload-manifest.json'
    payload = {p.relative_to(stage).as_posix(): dict(bytes=p.stat().st_size, sha256=bind(p)['sha256'])
               for p in sorted(stage.rglob('*')) if p.is_file() and p != manifest and p.suffix != '.gp4'}
    manifest.write_text(json.dumps(dict(schema=1, buildId=build_id, version='2.63', payloads=payload), indent=2) + '\n')
    targets = sorted([*payload, manifest.name])
    content = 'IV0000-PSJV00004_00-ORBISCRAFT000000'
    for g in stage.glob('dev2*.gp4'):
        g.unlink()
    gp4 = stage / 'dev263.gp4'
    commands.append(checked([SDK / 'bin/windows/create-gp4.exe', '-out', gp4.name, '--content-id=' + content, '--files', 'sce_sys/param.sfo'], out, 'gp4', cwd=stage))
    tree = ET.parse(gp4)
    files = tree.getroot().find('files')
    attrs = dict(files.find('file').attrib)
    files.clear()
    files.set('img_no', '0')
    root = tree.getroot().find('rootdir')
    root.clear()
    dirs = {'': root}
    for rel in targets:
        ET.SubElement(files, 'file', dict(attrs, targ_path=rel, orig_path=rel))
        path = Path(rel).parent
        for directory in reversed([path, *path.parents]):
            key = directory.as_posix()
            if key != '.' and key not in dirs:
                dirs[key] = ET.SubElement(dirs.get(directory.parent.as_posix(), root), 'dir', {'targ_name': directory.name})
    tree.write(gp4, encoding='utf-8', xml_declaration=True)
    commands.append(checked([tool, 'pkg_build', gp4.name, out], out, 'build-integrated-package', cwd=stage))
    pkg = out / (content + '.pkg')
    commands.append(checked([tool, 'pkg_validate', pkg], out, 'validate-full-package'))
    assert not re.search(r'\[(FAIL|ERROR|BAD)\]', Path(commands[-1]['log']['path']).read_text())
    extract = out / 'extracted'
    commands.append(checked([tool, 'pkg_extract', pkg, extract], out, 'extract-package'))
    sfo = v.parse_sfo(sfo_file)
    _, entries = v.package_metadata(pkg, content, sfo, (stage / 'sce_sys/icon0.png').read_bytes())
    verified = []
    for rel in targets:
        p = extract / 'uroot' / rel
        if rel == 'sce_sys/param.sfo':
            data = p.read_bytes() if p.is_file() else entries[0x1000]
            actual = v.parse_sfo(data)
            assert all(actual.get(k) == value for k, value in sfo.items()) and set(actual) - set(sfo) <= {'PUBTOOLINFO', 'PUBTOOLVER'}
            size = len(data)
            sha = hashlib.sha256(data).hexdigest()
        elif p.is_file():
            row = bind(p)
            size = row['bytes']
            sha = row['sha256']
            assert sha == bind(stage / rel)['sha256'], rel
        else:
            assert rel == 'sce_sys/icon0.png' and entries[0x1200] == (stage / rel).read_bytes()
            size = len(entries[0x1200])
            sha = hashlib.sha256(entries[0x1200]).hexdigest()
        verified.append(dict(target=rel, bytes=size, sha256=sha))
    digests = {r['target']: r['sha256'] for r in verified}
    changes = [r['target'] for r in old['payloads'] if digests[r['target']] != r['sha256']]
    assert set(changes) == {'eboot.bin', 'game-c2.bin', 'runtime/ps4-real-minecraft-launch.jar', 'sce_sys/param.sfo',
                            'alilauncher-build.json', 'c1-payload-manifest.json'}, changes
    removed = {r['target'] for r in old['payloads']} - set(digests)
    assert not removed, removed
    added = sorted(set(digests) - {r['target'] for r in old['payloads']})
    assert all(a in ('game25.bin', doc) or a.startswith(('game25/', 'sources/mega263/')) for a in added), added
    assert {'game25.bin', 'game25/boot.jar', 'game25/versions.ini', 'game25/ready.ini'} <= set(added)
    for target in [r['target'] for r in old['payloads']]:
        if target == 'game263.bin' or target.startswith(('game263/', 'jre25/')):
            assert target not in changes, target
    # The 15 Java 17 inputs: the 2.53 ones with the new launcher jar.
    inputs = [dict(r) for r in front253['inputs']]
    assert len(inputs) == 15
    for row in inputs:
        if row['path'].endswith('/ps4-real-minecraft-launch.jar'):
            row.update(bytes=front['jar']['bytes'], sha256=front['jar']['sha256'])
        assert digests[row['path'][6:]] == row['sha256'], row['path']
    # The 16 package rows compiled into game25.bin, against the extracted package.
    ident = (Path(game25['outputDirectory']) / 'java25_identity.h').read_text(encoding='utf8')
    rows = re.findall(r'^\{"(/app0/[^"]+)",(\d+)ULL,"([0-9a-f]{64})"\},$', ident, re.M)
    assert len(rows) == 16
    for path, size, sha in rows:
        assert digests[path[6:]] == sha and (extract / 'uroot' / path[6:]).stat().st_size == int(size), path
    # The unchanged 26.3 70-input contract and the client/JDK dependency gate.
    commands.append(checked([sys.executable, HERE / 'verify_contract.py', '--stage', extract / 'uroot'], out, 'verify-70-input-game-contract'))
    commands.append(checked([sys.executable, HERE / 'verify_menu_deps.py', extract / 'uroot'], out, 'verify-client-jdk-dependencies'))
    report('alilauncher-dev263-package-v1.json', dict(appVersion='2.63', titleId=old['titleId'], sourceCommit=source, buildId=build_id,
        gameBuildId=game263['buildId'], game25BuildId=game25['buildId'], game25Versions=VERSIONS, outputDirectory=str(out),
        package=bind(pkg), keystone=old['keystone'], images=images, commands=commands, payloads=verified,
        changedInheritedPayloads=changes, addedPayloads=added, all15Java17PreflightMatchesExtractedPackage=True,
        all16Game25PackageRowsMatchExtractedPackage=True, all70Java25PreflightMatchesExtractedPackage=True,
        physicalPS4Tested=False, privateOnly=True))


if __name__ == '__main__':
    main()
