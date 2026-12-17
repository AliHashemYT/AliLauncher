"""AliLauncher by AliHashemYT. Assemble 2.83 from the 2.82 payload.

The release build. Changes: the launcher, the Java 17 program and the launcher jar, for a PS4 that never had AliLauncher. The number of the Microsoft
app is only in launcher/account-default.ini now, the one file the sign-in reads. Both 26.x programs are those of 2.81. See docs/alilauncher-mega283.md.
"""
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, SDK, bind, report, run

VERSIONS = ['26.4']
ACCOUNT = 'launcher/account-default.ini'
PAPERS = {'README.md': 'ALILAUNCHER-README.md', 'CREDITS.md': 'ALILAUNCHER-CREDITS.md', 'THIRD_PARTY_NOTICES.md': 'ALILAUNCHER-THIRD_PARTY_NOTICES.md'}


def output(name):
    """On D:, G: has no room for another package."""
    path = Path('D:/PS4-Java-Builds/packages') / name / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    path.mkdir(parents=True)
    return path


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


def put(stage, target, row):
    dest = stage / target
    assert dest.is_file() and bind(row['path']) == row, target
    dest.chmod(0o666)
    shutil.copyfile(row['path'], dest)


def main():
    assert subprocess.check_output(['git', 'branch', '--show-current'], text=True).strip() == 'experimental/java25'
    assert not subprocess.check_output(['git', 'status', '--porcelain', '--', str(HERE)], text=True).strip(), 'commit native/mega283 first'
    source = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    old = load('alilauncher-dev282-package-v1.json')
    game25, game263, front, c2 = (load(n) for n in ('game25-281.json', 'minecraft263-game281.json', 'frontend283.json', 'game-c2-283.json'))
    desktop = load('desktop277.json')
    # Both Java 17 binaries carry the same launcher objects, so the same jar pin.
    shared = {b for a, b in front['replacements'].items() if 'libvulkan' not in a}
    assert shared <= set(c2['replacements'].values()) and shared <= set(c2['link']['command'])
    assert set(front['added']) <= set(c2['link']['command'])
    # Offer only versions game25.bin was link-checked and scope-scanned for; same list as 2.64.
    assert VERSIONS == game25['versions'] == old['game25Versions'], (VERSIONS, game25['versions'])
    for row in [game25['executable'], game25['bootJar'], old['package'], front['executable'], c2['executable'], front['jar'], game263['executable']]:
        assert bind(row['path']) == row, row['path']
    for row in game25['sources'].values():
        assert bind(row['path']) == row, row['path']
    out = output('alilauncher-mega283-package')
    print(out, flush=True)
    stage = out / 'package'
    shutil.copytree(Path(old['outputDirectory']) / 'package', stage)
    for row in old['payloads']:
        if row['target'] != 'sce_sys/param.sfo':
            assert bind(stage / row['target'])['sha256'] == row['sha256'], row['target']
    app = re.search(rb'(?im)^\s*publicClientId\s*=\s*([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\s*$', (stage / ACCOUNT).read_bytes()); assert app, 'no app number in ' + ACCOUNT
    app = app[1]; number = re.compile(b'(?i)' + re.escape(app) + b'|' + app.replace(b'-', b''))  # never printed
    papers = {}
    for name, target in PAPERS.items():
        (stage / target).chmod(0o666); shutil.copyfile(ROOT / name, stage / target); papers[target] = bind(stage / target)['sha256']
    cleaned = []
    for p in sorted(stage.rglob('*')):
        if p.is_file() and p != stage / ACCOUNT and p.suffix in ('.py', '.json', '.md', '.txt', '.java', '.cpp', '.c', '.h', '.inc', '.ini', '.properties'):
            data = p.read_bytes(); new = number.sub(lambda m: re.sub(rb'[0-9a-fA-F]', b'0', m[0]), data); new = re.sub(b'(?i)' + re.escape(Path.home().name.encode()), b'user', new) if p.suffix in ('.py', '.json', '.md', '.txt') else new
            if new != data: p.chmod(0o666); p.write_bytes(new); cleaned.append(p.relative_to(stage).as_posix())
    print('private words removed from', len(cleaned), 'files', flush=True)
    v = validator('launcher-v231')
    v25 = validator('minecraft-263')
    prior = load('alilauncher-dev251-package-v1.json')
    auth = prior['commands'][0]['command'][-1]
    commands = []
    game_modules = prior['additionalNativeImages']['game263']['oelf']['needed_modules']
    # eboot.bin and game-c2.bin, converted exactly as the 2.63 package did.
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
    put(stage, 'runtime/ps4-real-minecraft-launch.jar', front['jar'])
    assert all(front['jar']['sha256'].encode() in Path(r['path']).read_bytes() for r in (front['executable'], c2['executable']))
    images = dict(images_front)
    for target, row in (('game25.bin', game25), ('game263.bin', game263)):
        elf = Path(row['executable']['path'])
        dest = stage / target
        dest.chmod(0o666)
        oelf = out / (target + '.oelf')
        commands.append(checked([SDK / 'bin/windows/create-fself.exe', '-in', elf, '-out', oelf, '--eboot', dest, '--paid',
                                 '0x3800000000000011', '--authinfo', auth], out, 'convert-' + target))
        images[target] = dict(lifecycle=v.validate_lifecycle(elf), tls=v.validate_tls_layout(elf, oelf),
                              converted=v.validate_self(dest, oelf, True, bytes.fromhex(auth)), imports=v25.validate_oelf(oelf, set(game_modules)))
    put(stage, 'game25/boot.jar', game25['bootJar'])
    for n, row in game25['contract']['files'].items():
        put(stage, 'game25/' + n, row)
    put(stage, 'jre25/lib/modules', desktop['image'])
    put(stage, 'jre25/release', desktop['release'])
    for n in desktop['side']:
        if n != 'lib/modules':
            assert bind(stage / 'jre25' / n)['sha256'] == bind(Path(desktop['outputDirectory']) / 'image' / n)['sha256'] or n == 'release', n
    meta = stage / 'alilauncher-build.json'
    metadata = json.loads(meta.read_text())
    build_id = 'alilauncher-2.83-' + front['executable']['sha256'][:16]
    metadata.update(version='2.83', privateOnly=False, frontendVersion='2.83', buildId=build_id, game25BuildId=game25['buildId'],
                    game25Versions=VERSIONS, sourceCommit=source, physicalPS4Tested=False)
    meta.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf8')
    shutil.copytree(HERE, stage / 'sources/mega283', ignore=shutil.ignore_patterns('__pycache__'))
    doc = 'alilauncher-mega283.md'
    shutil.copyfile(ROOT / 'docs' / doc, stage / doc)
    tool = SDK / 'bin/windows/PkgTool.Core.exe'
    sfo_file = stage / 'sce_sys/param.sfo'
    sfo_file.chmod(0o666)
    for key in ['APP_VER', 'VERSION']:
        commands.append(checked([tool, 'sfo_setentry', sfo_file, key, '--type', 'Utf8', '--maxsize', '8', '--value', '2.83'], out, 'sfo-' + key))
    manifest = stage / 'c1-payload-manifest.json'
    payload = {p.relative_to(stage).as_posix(): dict(bytes=p.stat().st_size, sha256=bind(p)['sha256'])
               for p in sorted(stage.rglob('*')) if p.is_file() and p != manifest and p.suffix != '.gp4'}
    manifest.write_text(json.dumps(dict(schema=1, buildId=build_id, version='2.83', payloads=payload), indent=2) + '\n')
    targets = sorted([*payload, manifest.name])
    content = 'IV0000-PSJV00004_00-ORBISCRAFT000000'
    for g in stage.glob('dev2*.gp4'):
        g.unlink()
    gp4 = stage / 'dev283.gp4'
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
    needed = {'runtime/ps4-real-minecraft-launch.jar', 'eboot.bin', 'game-c2.bin', 'sce_sys/param.sfo', 'alilauncher-build.json', 'c1-payload-manifest.json'}
    assert needed <= set(changes) <= needed | set(papers) | set(cleaned), changes
    assert not {r['target'] for r in old['payloads']} - set(digests)
    with_app = [rel for rel in targets if (extract / 'uroot' / rel).is_file() and number.search((extract / 'uroot' / rel).read_bytes())]; assert with_app == [ACCOUNT], with_app
    private = re.compile(b'(?i)' + b'|'.join(re.escape(w.encode()) for w in [Path.home().name, *(ROOT / 'artifacts/private-words.txt').read_text().split()]) + rb'|ghp_[A-Za-z0-9]{30}|github_pat_[A-Za-z0-9]{20}|-----BEGIN [A-Z ]*PRIVATE KEY-----\s+[A-Za-z0-9+/]{40}')
    assert not (found := [rel for rel in targets if (extract / 'uroot' / rel).is_file() and private.search((extract / 'uroot' / rel).read_bytes())]), found
    added = sorted(set(digests) - {r['target'] for r in old['payloads']})
    assert all(a == doc or a.startswith('sources/mega283/') for a in added), added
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
    report('alilauncher-dev283-package-v1.json', dict(appVersion='2.83', frontendReceipt='frontend283.json', c2Receipt='game-c2-283.json', titleId=old['titleId'], sourceCommit=source, buildId=build_id,
        gameBuildId=game263['buildId'], game25BuildId=game25['buildId'], game25Versions=VERSIONS, outputDirectory=str(out),
        package=bind(pkg), keystone=old['keystone'], images=images, commands=commands, payloads=verified,
        changedInheritedPayloads=changes, addedPayloads=added, all15Java17PreflightMatchesExtractedPackage=True,
        all16Game25PackageRowsMatchExtractedPackage=True, all70Java25PreflightMatchesExtractedPackage=True,
        physicalPS4Tested=False, privateOnly=False))


if __name__ == '__main__':
    main()
