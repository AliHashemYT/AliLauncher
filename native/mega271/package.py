"""AliLauncher by AliHashemYT. Assemble 2.71 from the delivered 2.69 payload.

Changes: all four programs (start screen, every-version list, new Java 17 and 26.x routes), game25/boot.jar,
game25/fabric/, the launcher service jar, Mojang's version list and RECOMMENDED-SETUPS.md. New: the rules for new 26.x
versions, runtime/generic17/ and the small 1.20.1 mod set. The rest is byte-identical to 2.69. See docs/alilauncher-mega271.md.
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
    assert not subprocess.check_output(['git', 'status', '--porcelain', '--', str(HERE)], text=True).strip(), 'commit native/mega271 first'
    source = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    old = load('alilauncher-dev270-package-v1.json')
    game25 = load('game25-271.json')
    fabric = load('fabric26-270.json')
    front = load('frontend271.json')
    c2 = load('game-c2-271.json')
    tests = load('ui271-test.json')
    assert tests['front'] == bind(ROOT / 'artifacts/frontend271.json'), 'run front/test_ui.py on this frontend'
    services = load('services271-test.json')
    assert services['jar'] == front['jar'], 'run front/test_services.py on this jar'
    # Both Java 17 binaries carry the same launcher objects, so the same jar pin.
    assert set(front['replacements'].values()) <= set(c2['replacements'].values())
    assert set(front['added']) <= set(c2['link']['command'])
    game263 = load('minecraft263-game271.json')
    generic, smooth, manifest270, contract = (load(n) for n in ('generic17-271.json', 'smooth1201-270.json', 'manifest270.json', 'game25-contract271.json'))
    assert game25['contract'] == bind(ROOT / 'artifacts/game25-contract271.json') or game25['contract'].get('contractId') == contract['contractId'], game25['contract']
    # Offer only versions game25.bin was link-checked and scope-scanned for; same list as 2.64.
    assert VERSIONS == game25['versions'] == old['game25Versions'], (VERSIONS, game25['versions'])
    for row in [game25['executable'], game25['bootJar'], old['package'], front['executable'], c2['executable'], front['jar'], game263['executable']]:
        assert bind(row['path']) == row, row['path']
    for row in game25['sources'].values():
        assert bind(row['path']) == row, row['path']
    out = output('alilauncher-mega271-package')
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
    game_modules = prior['additionalNativeImages']['game263']['oelf']['needed_modules']
    # eboot.bin and game-c2.bin: the 2.71 frontend objects; converted exactly as the 2.63 package did.
    modules = prior['structure']['needed_modules']
    images_front = {}
    for target, row in [('eboot.bin', front['executable']), ('game-c2.bin', c2['executable'])]:
        celf = Path(row['path'])
        cdest = stage / target
        cdest.chmod(0o666)
        coelf = out / (target + '.oelf')
        commands.append(checked([SDK / 'bin/windows/create-fself.exe', '-in', celf, '-out', coelf, '--eboot', cdest, '--paid',
                                 '0x3800000000000011', '--authinfo', auth], out, 'convert-' + target))
        images_front[target] = dict(lifecycle=v.validate_lifecycle(celf), tls=v.validate_tls_layout(celf, coelf),
                                    converted=v.validate_self(cdest, coelf, True, bytes.fromhex(auth)), imports=v25.validate_oelf(coelf, set(modules)))
    # The launcher jar with the service fixes; session.o in both binaries pins it.
    jar = stage / 'runtime/ps4-real-minecraft-launch.jar'
    assert bind(jar)['sha256'] == load('frontend270.json')['jar']['sha256']
    jar.chmod(0o666)
    shutil.copyfile(front['jar']['path'], jar)
    assert all(front['jar']['sha256'].encode() in Path(r['path']).read_bytes() for r in (front['executable'], c2['executable']))
    elf = Path(game25['executable']['path'])
    dest = stage / 'game25.bin'
    dest.chmod(0o666)
    oelf = out / 'game25.bin.oelf'
    commands.append(checked([SDK / 'bin/windows/create-fself.exe', '-in', elf, '-out', oelf, '--eboot', dest, '--paid',
                             '0x3800000000000011', '--authinfo', auth], out, 'convert-game25.bin'))
    images = {**images_front, 'game25.bin': dict(lifecycle=v.validate_lifecycle(elf), tls=v.validate_tls_layout(elf, oelf),
                                 converted=v.validate_self(dest, oelf, True, bytes.fromhex(auth)), imports=v25.validate_oelf(oelf, set(game_modules)))}
    # /app0/game25/fabric: exactly the files FabricPins names (build_fabric.py receipt), nothing else.
    fdir = stage / 'game25/fabric'
    # Files of 2.68 that 2.71 replaced or dropped leave the folder first.
    shutil.rmtree(fdir)
    for rel, sha in fabric['files'].items():
        src = Path(fabric['stage']) / rel
        assert bind(src)['sha256'] == sha, rel
        (fdir / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, fdir / rel)
    pins = (HERE / 'game25/FabricPins.java').read_text(encoding='utf8')
    assert all(f'{{"{rel}", "{sha}"' in pins for rel, sha in fabric['files'].items()) and set(re.findall(r'\{"((?:lib|mods)/[^"]+)"', pins)) - {'mods/alilauncher-controller-1.0.0.jar'} == set(fabric['files'])  # 1.0.0: the 2.69 link, only known so it can be replaced
    # New data folders: the generic Java 17 route, the small 1.20.1 mod set, the rules for new versions and Mojang's list.
    extra = {rel: Path(row['path']) for rel, row in generic['files'].items()}
    extra.update({smooth['packagePath'] + '/' + rel: Path(smooth['stage']) / rel for rel in smooth['files']})
    extra.update({'game25/' + n: Path(row['path']) for n, row in contract['files'].items()})
    scripting = load('scripting271.json')
    extra[scripting['packagePath']] = Path(scripting['jar']['path'])
    extra[manifest270['packagePath']] = Path(manifest270['manifest']['path'])
    known = {**{rel: row['sha256'] for rel, row in generic['files'].items()}, **{smooth['packagePath'] + '/' + rel: s for rel, s in smooth['files'].items()},
             **{'game25/' + n: row['sha256'] for n, row in contract['files'].items()}, manifest270['packagePath']: manifest270['manifest']['sha256'], scripting['packagePath']: scripting['jar']['sha256']}
    for rel, src in extra.items():
        dest = stage / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            dest.chmod(0o666)
        shutil.copyfile(src, dest)
        assert bind(dest)['sha256'] == known[rel], rel
    # The 26.3 program with the start screen.
    # The Java 25 image both programs were built for.
    desktop = load('desktop271.json')
    for rel, row in (('jre25/lib/modules', desktop['image']), ('jre25/release', desktop['release'])):
        assert bind(row['path']) == row
        (stage / rel).chmod(0o666)
        shutil.copyfile(row['path'], stage / rel)
    elf263, dest263, oelf263 = Path(game263['executable']['path']), stage / 'game263.bin', out / 'game263.bin.oelf'
    dest263.chmod(0o666)
    commands.append(checked([SDK / 'bin/windows/create-fself.exe', '-in', elf263, '-out', oelf263, '--eboot', dest263, '--paid',
                             '0x3800000000000011', '--authinfo', auth], out, 'convert-game263.bin'))
    images['game263.bin'] = dict(lifecycle=v.validate_lifecycle(elf263), tls=v.validate_tls_layout(elf263, oelf263),
                                 converted=v.validate_self(dest263, oelf263, True, bytes.fromhex(auth)), imports=v25.validate_oelf(oelf263, set(game_modules)))
    boot = stage / 'game25/boot.jar'
    boot.chmod(0o666)
    shutil.copyfile(game25['bootJar']['path'], boot)
    (stage / 'RECOMMENDED-SETUPS.md').chmod(0o666)
    shutil.copyfile(HERE / 'RECOMMENDED-SETUPS.md', stage / 'RECOMMENDED-SETUPS.md')
    meta = stage / 'alilauncher-build.json'
    metadata = json.loads(meta.read_text())
    build_id = 'alilauncher-2.71-' + game25['executable']['sha256'][:16]
    metadata.update(version='2.71', privateOnly=False, frontendVersion='2.71', fabric26Default=True, fabric26Files=fabric['files'], buildId=build_id, game25BuildId=game25['buildId'],
                    game25Versions=VERSIONS, sourceCommit=source, physicalPS4Tested=False)
    meta.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf8')
    shutil.copytree(HERE, stage / 'sources/mega271', ignore=shutil.ignore_patterns('__pycache__'))
    doc = 'alilauncher-mega271.md'
    shutil.copyfile(ROOT / 'docs' / doc, stage / doc)
    tool = SDK / 'bin/windows/PkgTool.Core.exe'
    sfo_file = stage / 'sce_sys/param.sfo'
    sfo_file.chmod(0o666)
    for key in ['APP_VER', 'VERSION']:
        commands.append(checked([tool, 'sfo_setentry', sfo_file, key, '--type', 'Utf8', '--maxsize', '8', '--value', '2.71'], out, 'sfo-' + key))
    manifest = stage / 'c1-payload-manifest.json'
    payload = {p.relative_to(stage).as_posix(): dict(bytes=p.stat().st_size, sha256=bind(p)['sha256'])
               for p in sorted(stage.rglob('*')) if p.is_file() and p != manifest and p.suffix != '.gp4'}
    manifest.write_text(json.dumps(dict(schema=1, buildId=build_id, version='2.71', payloads=payload), indent=2) + '\n')
    targets = sorted([*payload, manifest.name])
    content = 'IV0000-PSJV00004_00-ORBISCRAFT000000'
    for g in stage.glob('dev2*.gp4'):
        g.unlink()
    gp4 = stage / 'dev271.gp4'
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
    changes = [r['target'] for r in old['payloads'] if r['target'] in digests and digests[r['target']] != r['sha256']]
    fabric_old = {r['target'] for r in old['payloads'] if r['target'].startswith('game25/fabric/')}
    assert set(changes) - fabric_old - {a for a in changes if a in extra} == {'game25.bin', 'game263.bin', 'jre25/lib/modules', 'jre25/release', 'game25/boot.jar', 'eboot.bin', 'game-c2.bin', 'runtime/ps4-real-minecraft-launch.jar', 'RECOMMENDED-SETUPS.md', 'sce_sys/param.sfo',
                            'alilauncher-build.json', 'c1-payload-manifest.json'}, changes
    removed = {r['target'] for r in old['payloads']} - set(digests)
    assert removed == {p for p in fabric_old if p[len('game25/fabric/'):] not in fabric['files']}, removed
    added = sorted(set(digests) - {r['target'] for r in old['payloads']})
    assert all(a == doc or a.startswith('sources/mega271/') or a in extra or a[len('game25/fabric/'):] in fabric['files'] for a in added), added
    assert {t[len('game25/fabric/'):] for t in digests if t.startswith('game25/fabric/')} == set(fabric['files'])
    # The 15 package rows compiled into eboot.bin and game-c2.bin (session.o), against the extracted package.
    ident = (Path(front['outputDirectory']) / 'session/minecraft_inputs.h').read_text(encoding='utf8')
    rows = re.findall(r'^\{"(/app0/[^"]+)",(\d+)ULL,"([0-9a-f]{64})"\},$', ident, re.M)
    assert len(rows) == 15
    for path, size, sha in rows:
        assert digests[path[6:]] == sha and (extract / 'uroot' / path[6:]).stat().st_size == int(size), path
    # The 16 package rows compiled into game25.bin, against the extracted package (boot.jar is the new one).
    ident = (Path(game25['outputDirectory']) / 'java25_identity.h').read_text(encoding='utf8')
    rows = re.findall(r'^\{"(/app0/[^"]+)",(\d+)ULL,"([0-9a-f]{64})"\},$', ident, re.M)
    assert len(rows) == 16
    for path, size, sha in rows:
        assert digests[path[6:]] == sha and (extract / 'uroot' / path[6:]).stat().st_size == int(size), path
    assert digests['game25/boot.jar'] == game25['bootJar']['sha256']
    # The unchanged 26.3 70-input contract and the client/JDK dependency gate.
    commands.append(checked([sys.executable, HERE / 'verify_contract.py', '--stage', extract / 'uroot'], out, 'verify-70-input-game-contract'))
    commands.append(checked([sys.executable, HERE / 'verify_menu_deps.py', extract / 'uroot'], out, 'verify-client-jdk-dependencies'))
    report('alilauncher-dev271-package-v1.json', dict(appVersion='2.71', fabricReceipt='fabric26-270.json', frontendReceipt='frontend271.json', c2Receipt='game-c2-271.json', titleId=old['titleId'], sourceCommit=source, buildId=build_id,
        gameBuildId=game263['buildId'], game25BuildId=game25['buildId'], game25Versions=VERSIONS, outputDirectory=str(out),
        package=bind(pkg), keystone=old['keystone'], images=images, commands=commands, payloads=verified,
        changedInheritedPayloads=changes, addedPayloads=added, all15Java17PreflightMatchesExtractedPackage=True,
        all16Game25PackageRowsMatchExtractedPackage=True, all70Java25PreflightMatchesExtractedPackage=True,
        physicalPS4Tested=False, privateOnly=False))


if __name__ == '__main__':
    main()
