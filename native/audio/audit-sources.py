"""Record pinned public audio references; importing an implementation is separate."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
OPENAL = 'b2c48f7718ef3fcf67921a8b6534c4914e328970'  # Upstream1.25.2
LIBORBIS = 'd0b11bdbd1a5ddab02cf534d145208561407847e'


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    out = Path('D:/PS4-Java-Builds/audio-public-references')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    files = []
    for repository, commit, names in (
            ('kcat/openal-soft', OPENAL, ('README.md', 'COPYING', 'CMakeLists.txt', 'alc/backends/base.h', 'include/AL/alext.h')),
            ('orbisdev/liborbis', LIBORBIS, ('README.md', 'liborbisAudio/include/orbisAudio.h', 'liborbisAudio/source/orbisAudio.c'))):
        for name in names:
            url = 'https://raw.githubusercontent.com/'+repository+'/'+commit+'/'+name
            request = urllib.request.Request(url, headers={'User-Agent': 'PS4-Java-public-source-audit'})
            data = urllib.request.urlopen(request, timeout=20).read()
            target = out/(repository.split('/')[-1]+'-'+name.replace('/', '_'))
            target.write_bytes(data)
            files.append({**binding(target), 'repository': repository, 'commit': commit, 'relativePath': name, 'url': url})
    sdk = ROOT/'.deps/openorbis-0.5.4'
    sdk_files = [binding(sdk/name) for name in ('include/orbis/AudioOut.h', 'include/orbis/_types/audio_out.h',
        'include/orbis/Sysmodule.h', 'include/orbis/_types/sysmodule.h', 'include/orbis/_types/errors.h',
        'samples/audio-wav/audio-wav/main.cpp', 'samples/audio-wav/Makefile', 'LICENSE')]
    tree_request = urllib.request.Request('https://api.github.com/repos/orbisdev/liborbis/git/trees/'+LIBORBIS,
                                         headers={'User-Agent': 'PS4-Java-public-source-audit'})
    root_entries = [row['path'] for row in json.load(urllib.request.urlopen(tree_request, timeout=20))['tree']]
    if any(name.lower().startswith(('license', 'copying')) for name in root_entries):
        raise ValueError('A root license now exists: review it before publishing this audit')
    cmake = next(Path(row['path']).read_text() for row in files if row['repository']=='kcat/openal-soft' and row['relativePath']=='CMakeLists.txt')
    standard_lines = [line.strip() for line in cmake.splitlines() if 'CXX_STANDARD' in line or 'cxx_std_' in line]
    report = {'schema': 1, 'status': 'pinned_public_audio_sources_reviewed', 'files': files, 'openorbisVersion': '0.5.4',
              'openorbisFiles': sdk_files, 'inputs': [binding(__file__), *sdk_files, *[{ 'path': row['path'], 'sha256': row['sha256']} for row in files]],
              'openalSoft': {'repository': 'https://github.com/kcat/openal-soft', 'version': '1.25.2', 'commit': OPENAL,
                            'license': 'COPYING: GNU Library General Public License version2; README: LGPL',
                            'cppStandardDeclarations': standard_lines, 'codeImportedOrLinked': False, 'orbisBackendVerified': False},
              'liborbis': {'repository': 'https://github.com/orbisdev/liborbis', 'commit': LIBORBIS,
                          'reviewedRootEntries': root_entries,
                          'credit': 'Antonio Jose Ramos Marquez (bigboss/psxdev) and liborbis contributors',
                          'licenseStatus': 'No repository-root LICENSE located during review; reviewed audio source/header have attribution without a grant. Reference only; do not copy implementation without resolving license.',
                          'codeImportedOrLinked': False},
              'consoleTested': False, 'audioOutPcmSubmitted': False, 'javaOpenALVerified': False, 'nativePlay': False,
              'scope': 'Pinned public source and license/API research only. OpenOrbis typed imports are used by an original PCM adapter; '
                       'OpenAL Soft/liborbis implementations are not imported, built or linked by this research artifact. '
                       'No proprietary SDK, firmware extraction or console execution.'}
    target = ROOT/'artifacts/audio-source-reference.json'
    target.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'openalVersion': '1.25.2', 'cpp': standard_lines, 'report': str(target)}))


if __name__ == '__main__':
    main()
