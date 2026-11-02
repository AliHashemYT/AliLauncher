"""Rebuild the local Chiaki adapter using pinned sources and archive hashes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEPS = ROOT / '.deps'
OUT = ROOT / 'build/chiaki-session'
COMMIT = '0c4a45df0cae2af2ba2daef84e881850b07038a3'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not (3, 12) <= sys.version_info[:2] <= (3, 13):
        raise RuntimeError('Use Python 3.12 or 3.13 for the pinned protobuf toolchain')
    python_deps = DEPS / 'remote-python'
    if not (python_deps / 'grpc_tools').exists():
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--target', str(python_deps),
            'zstandard==0.25.0', 'grpcio-tools==1.76.0', 'grpcio==1.84.0',
            'protobuf==6.33.6', 'setuptools==84.0.0', 'typing_extensions==4.16.0'], check=True)
    sys.path.insert(0, str(python_deps))
    import zstandard
    rows = json.loads((ROOT / 'native/remote/dependencies.json').read_text())
    prefix = DEPS / 'chiaki-build-deps'
    for row in rows:
        archive = DEPS / 'downloads' / row['file']
        if not archive.exists():
            archive.parent.mkdir(parents=True, exist_ok=True)
            for mirror in ('https://mirrors.tuna.tsinghua.edu.cn/msys2/mingw/ucrt64/',
                           'https://mirror.umd.edu/msys2/mingw/ucrt64/'):
                try:
                    with urllib.request.urlopen(mirror + row['file'], timeout=20) as response:
                        archive.write_bytes(response.read())
                    break
                except OSError:
                    continue
            else:
                raise RuntimeError('Pinned dependency unavailable: ' + row['file'])
        if sha(archive) != row['sha256']:
            raise ValueError('Pinned archive hash mismatch: ' + row['file'])
        with archive.open('rb') as data, zstandard.ZstdDecompressor().stream_reader(data) as decoded, \
             tarfile.open(fileobj=decoded, mode='r|') as tar:
            for member in tar:
                if not member.isfile():
                    continue
                target = (prefix / member.name).resolve()
                if not target.is_relative_to(prefix.resolve()):
                    raise ValueError('Dependency archive path escape')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(tar.extractfile(member).read())
    source = DEPS / 'chiaki-ng-source'
    if not source.exists():
        subprocess.run(['git', 'clone', '--depth', '1', '--branch', 'v1.10.0', '--recursive',
            '--shallow-submodules', 'https://github.com/chiaki-ng/chiaki-ng.git', str(source)], check=True)
    git = ['git', '-c', 'safe.directory=' + str(source), '-C', str(source)]
    if subprocess.check_output([*git, 'rev-parse', 'HEAD'], text=True).strip() != COMMIT:
        raise ValueError('Chiaki source commit mismatch')
    if subprocess.check_output([*git, 'status', '--porcelain', '--untracked-files=no'], text=True).strip():
        raise ValueError('Pinned Chiaki source has tracked modifications')
    compiler = DEPS / 'llvm-mingw-20250709-ucrt-x86_64/bin'
    cmake = DEPS / 'cmake-3.31.8-windows-x86_64/bin/cmake.exe'
    env = {**os.environ, 'PYTHONPATH': str(python_deps), 'PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION': 'upb',
           'PKG_CONFIG_PATH': str(prefix / 'ucrt64/lib/pkgconfig'),
           'PATH': str(prefix / 'ucrt64/bin') + os.pathsep + str(compiler) + os.pathsep + os.environ['PATH']}
    protoc = OUT / 'protoc.cmd'
    protoc.write_text('@echo off\n"' + sys.executable + '" -m grpc_tools.protoc %*\n')
    configure = [str(cmake), '-S', str(ROOT / 'native/remote'), '-B', str(OUT), '-G', 'Ninja',
        '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_C_COMPILER=' + str(compiler / 'clang.exe'),
        '-DCMAKE_CXX_COMPILER=' + str(compiler / 'clang++.exe'),
        '-DCMAKE_MAKE_PROGRAM=' + str(DEPS / 'ninja/ninja.exe'), '-DCHIAKI_SOURCE=' + str(source),
        '-DCMAKE_PREFIX_PATH=' + str(prefix / 'ucrt64'),
        '-DPKG_CONFIG_EXECUTABLE=' + str(prefix / 'ucrt64/bin/pkg-config.exe'),
        '-DOPENSSL_ROOT_DIR=' + str(prefix / 'ucrt64'), '-DPROTOC=' + str(protoc),
        '-DPYTHON_EXECUTABLE=' + sys.executable, '-DPython_EXECUTABLE=' + sys.executable]
    with (OUT / 'configure.log').open('w') as log:
        subprocess.run(configure, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    with (OUT / 'build.log').open('w') as log:
        subprocess.run([str(cmake), '--build', str(OUT), '--target', 'ps4-remote', '-j', '4'],
                       env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    for dll in (prefix / 'ucrt64/bin').glob('*.dll'):
        shutil.copyfile(dll, OUT / dll.name)
    for name in ('libwinpthread-1.dll', 'libc++.dll', 'libunwind.dll'):
        if (compiler / name).exists():
            shutil.copyfile(compiler / name, OUT / name)
    shutil.copyfile(source / 'COPYING', OUT / 'CHIAKI-COPYING')
    report = {'schema': 1, 'status': 'compiled', 'sourceCommit': COMMIT,
        'binarySha256': sha(OUT / 'ps4-remote.exe'), 'consolePaired': False,
        'controllerInputVerified': False, 'credentialsStorage': 'Windows DPAPI for current user',
        'dependencies': rows, 'configure': configure,
        'sources': {str(p.relative_to(ROOT)): sha(p) for p in (ROOT / 'native/remote').glob('*') if p.is_file()}}
    (ROOT / 'artifacts/chiaki-session-build.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({'status': 'compiled', 'binarySha256': report['binarySha256']}))


if __name__ == '__main__':
    main()
