"""Copy Mesa license texts and deduplicated upstream notices for native packaging."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parents[1]
LEGAL = re.compile(r'copyright|SPDX-License-Identifier|permission is hereby|'
                   r'redistribution and use|licensed under|public domain', re.I)
BLOCKS = re.compile(r'/\*[\s\S]*?\*/|"""[\s\S]*?"""|\x27\x27\x27[\s\S]*?\x27\x27\x27')
NATIVE_SUFFIXES = {'.c', '.cc', '.cpp', '.cxx', '.h', '.hh', '.hpp', '.hxx', '.inc', '.s', '.asm'}
REFERENCE_SUFFIXES = {'.py', '.mako', '.xml', '.l', '.ll', '.y', '.yy', '.glsl'}


def sha256(path):
    result = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def text(data):
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        # Some upstream comments use single-byte copyright/name characters.
        return data.decode('latin-1')


def notice_blocks(value):
    found = [match.group(0) for match in BLOCKS.finditer(value) if LEGAL.search(match.group(0))]
    lines = []
    for line in value.splitlines(keepends=True) + ['']:
        if re.match(r'^\s*(//|#)', line):
            lines.append(line)
        else:
            block = ''.join(lines)
            if LEGAL.search(block):
                found.append(block)
            lines = []
    return found


def compile_database(override):
    if override:
        return override.resolve()
    build = ROOT / 'build/mesa-ps4'
    evidence_path = build / 'build-evidence.json'
    evidence = json.loads(evidence_path.read_text(encoding='utf-8-sig')) if evidence_path.exists() else {}
    cross = build / 'orbis.ini'
    cross_hash = sha256(cross) if cross.exists() else None
    directory = evidence.get('buildDirectory')
    if directory and (not cross_hash or evidence.get('crossFileSha256') == cross_hash):
        candidate = Path(directory) / 'compile_commands.json'
    elif cross_hash:
        candidate = build / ('target-' + cross_hash[:12]) / 'compile_commands.json'
    else:
        raise RuntimeError('No current Mesa build directory; provide --compile-commands')
    if not candidate.is_file():
        raise RuntimeError(f'Current compile database does not exist: {candidate}')
    return candidate.resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compile-commands', type=Path)
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/mesa-license-notices.txt')
    args = parser.parse_args()
    lock = json.loads((ROOT / 'native/mesa/source.lock.json').read_text(encoding='utf-8-sig'))
    version = lock['version']
    archive = ROOT / '.deps/downloads' / f'mesa-{version}.tar.xz'
    archive_hash = sha256(archive)
    if archive_hash != lock['sha256']:
        raise RuntimeError('Mesa archive SHA-256 differs from the pinned source lock')
    database = compile_database(args.compile_commands)
    commands = json.loads(database.read_text(encoding='utf-8-sig'))
    source = (ROOT / '.deps/mesa-source' / f'mesa-{version}').resolve()
    target_sources, generated, host_sources = set(), {}, set()
    for entry in commands:
        path = (Path(entry['directory']) / entry['file']).resolve()
        command = entry.get('command', ' '.join(entry.get('arguments', [])))
        target = '--target=x86_64-pc-freebsd12-elf' in command
        try:
            relative = path.relative_to(source).as_posix()
        except ValueError:
            if target and path.is_file() and path.is_relative_to(database.parent):
                generated[path] = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name
            continue
        (target_sources if target else host_sources).add(relative)
    if not target_sources:
        raise RuntimeError('Compile database contains no Orbis source translation units')

    notices = {}
    licenses = []
    covered = set()
    scopes = {'target compilation': 0, 'supplemental native source/header': 1,
              'host/generator/upstream reference': 2}

    def add(block, name, scope):
        # Preserve the upstream text; only identical text blocks deduplicate.
        key = hashlib.sha256(block.encode('utf-8')).hexdigest()
        record = notices.setdefault(key, {'text': block, 'sources': {}})
        record['sources'][name] = scope

    prefix = f'mesa-{version}/'
    with tarfile.open(archive, 'r|xz') as upstream:
        for member in upstream:
            if not member.isfile() or not member.name.startswith(prefix):
                continue
            relative = member.name[len(prefix):]
            path = Path(relative)
            license_file = (relative.startswith('licenses/') or relative == 'docs/license.rst'
                            or path.name.upper().startswith(('COPYING', 'LICENSE', 'NOTICE')))
            if license_file:
                licenses.append((relative, text(upstream.extractfile(member).read())))
                continue
            if not relative.startswith(('src/', 'include/')):
                continue
            native = path.suffix.lower() in NATIVE_SUFFIXES
            reference = path.suffix.lower() in REFERENCE_SUFFIXES
            if not native and not reference and relative not in target_sources:
                continue
            data = upstream.extractfile(member).read() if relative in target_sources else upstream.extractfile(member).read(32768)
            blocks = notice_blocks(text(data))
            if relative in target_sources:
                scope = 'target compilation'
                if blocks:
                    covered.add(relative)
            elif native and relative not in host_sources:
                scope = 'supplemental native source/header'
            else:
                scope = 'host/generator/upstream reference'
            for block in blocks:
                add(block, relative, scope)
    for path, name in sorted(generated.items()):
        for block in notice_blocks(text(path.read_bytes())):
            add(block, 'generated: ' + name, 'target compilation')

    header = (
        f'Mesa {version} upstream license texts and source notices\n'
        f'Source: {lock["url"]}\nArchive SHA-256: {archive_hash}\n'
        f'Compile database: {database.relative_to(ROOT).as_posix() if database.is_relative_to(ROOT) else database.name}\n'
        f'Compile database SHA-256: {sha256(database)}\n'
        f'Orbis source translation units: {len(target_sources)}; with extracted notice blocks: {len(covered)}\n'
        f'Deduplicated notice blocks: {len(notices)}\n\n'
        'License texts and comment blocks below are copied from the verified upstream archive,\n'
        'except generated target-source headers copied from the identified build directory.\n'
        'Supplemental source/header notices are included conservatively. Host/generator and\n'
        'other upstream reference notices do not assert those components are in the PKG.\n'
        'The complete upstream licenses directory is reproduced without selecting license terms.\n\n')
    output = [header, '=== Complete upstream license/copyright documents ===\n\n']
    for name, value in sorted(licenses):
        output.extend([f'--- Upstream file: {name} ---\n', value, '\n\n'])
    for scope in scopes:
        output.append(f'=== Notice blocks: {scope} ===\n\n')
        for key, record in sorted(notices.items()):
            first_scope = min(record['sources'].values(), key=scopes.get)
            if first_scope != scope:
                continue
            output.append(f'--- Notice SHA-256: {key} ---\n')
            for name, source_scope in sorted(record['sources'].items()):
                output.append(f'Source [{source_scope}]: {name}\n')
            output.extend(['\n', record['text'], '\n\n'])
    output.append('=== Translation units without an extractable copyright/license comment ===\n')
    output.extend(name + '\n' for name in sorted(target_sources - covered))
    artifact = ''.join(output).encode('utf-8')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(artifact)
    print(json.dumps({'output': str(args.output.resolve()), 'bytes': len(artifact),
                      'sha256': hashlib.sha256(artifact).hexdigest(), 'licenseDocuments': len(licenses),
                      'noticeBlocks': len(notices), 'targetSourceUnits': len(target_sources),
                      'targetUnitsWithNoticeBlocks': len(covered), 'generatedSources': len(generated)}, indent=2))


if __name__ == '__main__':
    main()
