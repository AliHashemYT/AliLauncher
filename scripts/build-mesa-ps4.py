"""Configure the real Mesa softpipe/OSMesa cross build and retain exact diagnostics."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

root = Path(__file__).resolve().parents[1]
lock = json.loads((root / 'native/mesa/source.lock.json').read_text(encoding='utf-8'))
build = root / 'build/mesa-ps4'
build.mkdir(parents=True, exist_ok=True)
pending = {'schema':1, 'target':'ps4', 'mesaVersion':lock['version'], 'status':'building',
           'osmesaBuilt':False, 'probeLinked':False, 'consoleTested':False}
(build/'build-evidence.json').write_text(json.dumps(pending,indent=2),encoding='utf-8')
(root/'artifacts/mesa-native-build.json').write_text(json.dumps(pending,indent=2),encoding='utf-8')
downloads = root / '.deps/downloads'
downloads.mkdir(exist_ok=True)
archive = downloads / 'mesa-25.0.7.tar.xz'
if not archive.exists():
    subprocess.run(['pwsh', '-NoProfile', '-File', str(root / 'scripts/bootstrap-mesa-source.ps1')], check=True)
if hashlib.sha256(archive.read_bytes()).hexdigest() != lock['sha256']:
    raise RuntimeError('Mesa source hash mismatch')
source = root / '.deps/mesa-source/mesa-25.0.7'
if not (source / 'meson.build').exists():
    with tarfile.open(archive) as tar: tar.extractall(source.parent, filter='data')
patch_path = root / 'native/mesa/apply-orbis-patches.py'
patch_spec = importlib.util.spec_from_file_location('mesa_orbis_patches', patch_path)
patch_module = importlib.util.module_from_spec(patch_spec)
patch_spec.loader.exec_module(patch_module)
patches = patch_module.apply(source, archive, build / 'patch-evidence.json')
tools = build / 'tools'
python = tools / 'Scripts/python.exe'
if not python.exists(): subprocess.run([sys.executable, '-m', 'venv', str(tools)], check=True)
subprocess.run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check', '-q', *lock['hostPythonPackages']], check=True)
# Mesa explicitly looks for python3; keep it in the same project-local venv.
python3 = tools / 'Scripts/python3.exe'
if not python3.exists() or python3.read_bytes() != python.read_bytes():
    shutil.copyfile(python, python3)
flexzip = build / 'win_flex_bison-2.5.25.zip'
if not flexzip.exists(): urllib.request.urlretrieve(lock['winflexbison']['url'], flexzip)
if hashlib.sha256(flexzip.read_bytes()).hexdigest() != lock['winflexbison']['sha256']:
    raise RuntimeError('Generator archive hash mismatch')
flex = build / 'winflexbison'
if not (flex / 'win_flex.exe').exists():
    with zipfile.ZipFile(flexzip) as z: z.extractall(flex)
sdk = root / '.deps/openorbis-0.5.4'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def quoted(path): return str(path).replace('\\', '/')
common = ['--target=x86_64-pc-freebsd12-elf', '-D__ORBIS__=1', '-isysroot', quoted(sdk), '-isystem', quoted(sdk / 'include'), '-I'+quoted(root/'native/mesa'), '-fPIC', '-fno-stack-protector']
link = ['-fuse-ld=lld', '-nostdlib', '-Wl,-pie', '-Wl,--script=' + quoted(sdk / 'link.x'), '-Wl,--script=' + quoted(root / 'native/ps4/crt-arrays.ld'), quoted(sdk / 'lib/crt1.o'), '-L' + quoted(sdk / 'lib'), '-lc', '-lkernel', '-lc++', '-lm']
cross = build / 'orbis.ini'
cross_text = ('[binaries]\nc = '+repr([quoted(llvm / 'clang.exe'), '--target=x86_64-pc-freebsd12-elf'])+ '\ncpp = '+repr([quoted(llvm / 'clang++.exe'), '--target=x86_64-pc-freebsd12-elf'])+
                 '\nar = '+repr(quoted(llvm / 'llvm-ar.exe'))+'\nstrip = '+repr(quoted(llvm / 'llvm-strip.exe'))+
                 '\n[host_machine]\nsystem = \'freebsd\'\ncpu_family = \'x86_64\'\ncpu = \'x86_64\'\nendian = \'little\'\n'+
                 '[properties]\nneeds_exe_wrapper = true\n'+
                 '[built-in options]\nc_args = '+repr(common)+'\ncpp_args = '+repr(common + ['-nostdinc++','-isystem',quoted(sdk / 'include/c++/v1')])+
                 '\nc_link_args = '+repr(link)+'\ncpp_link_args = '+repr(link)+'\n')
if not cross.exists() or cross.read_text(encoding='utf-8') != cross_text:
    cross.write_text(cross_text, encoding='utf-8')
env = os.environ.copy()
env['PATH'] = str(tools / 'Scripts')+os.pathsep+str(flex)+os.pathsep+str(root / '.deps/ninja')+os.pathsep+str(llvm)+os.pathsep+env['PATH']
cross_digest = hashlib.sha256(cross.read_bytes()).hexdigest()[:12]
target = build / ('target-' + cross_digest)
command = [str(python), '-m', 'mesonbuild.mesonmain', 'setup', str(target), str(source), '--cross-file', str(cross),
           '-Dbuildtype=release','-Ddefault_library=static','-Dosmesa=true','-Dgallium-drivers=softpipe','-Dvulkan-drivers=',
           '-Dplatforms=','-Dllvm=disabled','-Ddraw-use-llvm=false','-Dglx=disabled','-Degl=disabled','-Dgbm=disabled',
           '-Dgles1=disabled','-Dgles2=disabled','-Dshared-glapi=disabled','-Dglvnd=disabled','-Dxmlconfig=disabled',
           '-Dexpat=disabled','-Dlibunwind=disabled','-Dzstd=disabled','-Dzlib=disabled','-Dshader-cache=disabled','-Dvalgrind=disabled']
# An existing build is reused; Ninja tracks changed Meson source files. Avoid
# forced reconfigure, which rewrites generator wrappers and rebuilds all headers.
result = subprocess.run(command, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
(build / 'configure.log').write_text(result.stdout + result.stderr, encoding='utf-8')
report = {'schema':1,'target':'ps4','mesaVersion':lock['version'],'sourceSha256':lock['sha256'],
          'configureExitCode':result.returncode,'configureLog':str(build / 'configure.log'),
          'crossFile':str(cross),'crossFileSha256':hashlib.sha256(cross.read_bytes()).hexdigest(),
          'buildDirectory':str(target),'patches':patches,
          'backend':'OSMesa/softpipe; no LLVM JIT','osmesaBuilt':False,'consoleTested':False}
if result.returncode == 0:
    compiled = subprocess.run([str(root / '.deps/ninja/ninja.exe'), '-C', str(target), '-j', '4'], env=env,
                              capture_output=True, text=True, encoding='utf-8', errors='replace')
    (build / 'compile.log').write_text(compiled.stdout + compiled.stderr, encoding='utf-8')
    report['compileExitCode'] = compiled.returncode
    report['compileLog'] = str(build / 'compile.log')
    osmesa_archive = target / 'src/gallium/targets/osmesa/libOSMesa.a'
    report['osmesaBuilt'] = compiled.returncode == 0 and osmesa_archive.exists()
    if report['osmesaBuilt']:
        if not osmesa_archive.read_bytes().startswith(b'!<arch>\n'):
            raise RuntimeError('OSMesa output must be a regular, self-contained archive')
        symbol_output = subprocess.run([str(llvm/'llvm-nm.exe'), '--defined-only', str(osmesa_archive)],
            check=True, capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
        required_symbols = ['OSMesaCreateContextAttribs','OSMesaMakeCurrent','softpipe_create_screen','_mesa_glsl_compile_shader']
        report['implementationSymbols'] = {name: any(line.endswith(' '+name) for line in symbol_output.splitlines()) for name in required_symbols}
        if not all(report['implementationSymbols'].values()):
            raise RuntimeError('Required upstream Mesa implementation symbol missing')
        archives = sorted(target.rglob('*.a'))
        report['staticArchives'] = [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size} for p in archives]
        report['consumerIncludes'] = [str(source / 'include'), str(root / 'native/mesa')]
        report['openGL32Capability'] = 'unverified: compiled code has not run on PS4'
        compiler_common = ['--target=x86_64-pc-freebsd12-elf', '-D__ORBIS__=1', '-O2', '-fPIC', '-fno-stack-protector',
            '-DHAVE_STRUCT_TIMESPEC=1',
            '-isysroot', str(sdk), '-isystem', str(sdk/'include'), '-I', str(source/'include'),
            '-I', str(source/'src'), '-I', str(root/'native/mesa'), '-I', str(root/'native/ps4')]
        compile_sources = [('probe.cpp', root/'native/mesa/probe.cpp'),
                           ('probe_host.cpp', root/'native/mesa/probe_host.cpp'),
                           ('runtime_host.cpp', root/'native/ps4/runtime_host.cpp')]
        for name, path in compile_sources:
            subprocess.run([str(llvm/'clang++.exe'), *compiler_common, '-std=c++17', '-fno-exceptions',
                '-fno-rtti', '-nostdinc++', '-isystem', str(sdk/'include/c++/v1'),
                '-c', str(path), '-o', str(build/(name+'.o'))], check=True)
        adapter_object = build/'runtime_adapter.o'
        subprocess.run([str(llvm/'clang.exe'), *compiler_common, '-std=c11', '-c',
            str(root/'native/mesa/runtime_adapter.c'), '-o', str(adapter_object)], check=True)
        executable = build/'probe-link.elf'
        mesa_linker = build/'mesa-link.x'
        subprocess.run([str(python), str(root/'scripts/prepare-mesa-link.py'), '--sdk-script', str(sdk/'link.x'),
                        '--output', str(mesa_linker)], check=True)
        report['tlsLinkerScript'] = str(mesa_linker)
        report['tlsLinkerScriptSha256'] = hashlib.sha256(mesa_linker.read_bytes()).hexdigest()
        linked = subprocess.run([str(llvm/'ld.lld.exe'), '-m', 'elf_x86_64', '-pie', '--script', str(mesa_linker),
            '--script', str(root/'native/ps4/crt-arrays.ld'), '--gc-sections', '--eh-frame-hdr', '-o', str(executable),
            str(sdk/'lib/crt1.o'), str(build/'probe.cpp.o'), str(build/'probe_host.cpp.o'), str(adapter_object),
            str(build/'runtime_host.cpp.o'), str(osmesa_archive), '-L'+str(sdk/'lib'), '-lc', '-lkernel', '-lc++', '-lm'],
            capture_output=True, text=True, encoding='utf-8', errors='replace')
        (build/'probe-link.log').write_text(linked.stdout+linked.stderr, encoding='utf-8')
        report['probeLinkExitCode'] = linked.returncode
        report['probeLinked'] = linked.returncode == 0
        if report['probeLinked']:
            elf_header = executable.read_bytes()[:64]
            if elf_header[:5] != b'\x7fELF\x02' or struct.unpack_from('<H', elf_header, 18)[0] != 62:
                raise RuntimeError('Linked Mesa probe must be x86-64 ELF64')
            report['probeExecutable'] = str(executable)
            report['probeExecutableSha256'] = hashlib.sha256(executable.read_bytes()).hexdigest()
            undefined = subprocess.run([str(llvm/'llvm-nm.exe'), '-u', str(executable)], check=True,
                capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
            tls_wrappers = [line.strip() for line in undefined.splitlines() if '_ZTH' in line and '_mesa_glapi_' in line]
            report['undefinedMesaTlsInitializers'] = tls_wrappers
            if tls_wrappers:
                raise RuntimeError('C-defined GL API TLS still has an undefined C++ initializer')
            self_env = env.copy()
            self_env['OO_PS4_TOOLCHAIN'] = str(sdk)
            auth = (root/'native/ps4/self-authinfo.hex').read_text(encoding='utf-8').strip()
            self_result = subprocess.run([str(sdk/'bin/windows/create-fself.exe'), '-in', str(executable),
                '-out', str(build/'probe-link.oelf'), '--eboot', str(build/'probe-link-eboot.bin'),
                '--paid', '0x3800000000000011', '--authinfo', auth], env=self_env, capture_output=True,
                text=True, encoding='utf-8', errors='replace')
            (build/'probe-self.log').write_text(self_result.stdout+self_result.stderr, encoding='utf-8')
            report['probeSelfExitCode'] = self_result.returncode
            report['probeSelfBuilt'] = self_result.returncode == 0 and (build/'probe-link-eboot.bin').exists()
            report['probeSelfNote'] = 'Build verification only; no console PKG or gameplay result'
        manifest = {'schema': 1, 'mesaVersion': lock['version'], 'sourceSha256': lock['sha256'],
            'libraries': [str(osmesa_archive)], 'linkGroupRequired': False,
            'objects': [str(build/'probe.cpp.o'), str(adapter_object)],
            'requiredRuntimeObject': 'native/ps4/runtime_host.cpp must also be linked',
            'systemLibraries': ['c','kernel','c++','m'],
            'includes': report['consumerIncludes'],
            'sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in [osmesa_archive, build/'probe.cpp.o', adapter_object]},
            'sourceFiles': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'native/mesa/probe.cpp', root/'native/mesa/probe.h', root/'native/mesa/runtime_adapter.c', root/'native/mesa/runtime_adapter.h', root/'native/ps4/runtime_host.cpp']},
            'probeLinked': report['probeLinked'], 'consoleTested': False, 'openGL32Capability': 'unverified'}
        (build/'archive-link-group.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
report['status'] = 'cross_compiled_static_archives' if report['osmesaBuilt'] else 'blocked'
if report.get('probeLinked'): report['status'] = 'cross_compiled_and_linked_probe'
(build / 'build-evidence.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
(root / 'artifacts/mesa-native-build.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
if result.returncode: print((result.stdout + result.stderr)[-4000:])
raise SystemExit(0 if report.get('probeLinked') and report.get('probeSelfBuilt') else 1)
