"""Package the separately strict-linked native Zink/EGL 1.09 candidate.

Reuse bound, read-only structural/packaging algorithms from GPU1.07. The new
ELF and public archives are never patched or rebuilt by this script.
"""
import ast
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
BASE = ROOT/'native/gpu/v107/package.py'
spec = importlib.util.spec_from_file_location('gpu_v107_package_algorithms', BASE)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.VERSION = '1.09'  # isolated module namespace; the frozen file stays unchanged
VERSION = '1.09'
PROBE = 'native-egl-core32-v109'
require, binding = base.require, base.binding


def adapted_make_package():
    """Retain crypto/GP4/payload algorithms, replacing only candidate metadata."""
    text = BASE.read_text(encoding='utf-8')
    tree = ast.parse(text)
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'PackageBuild')
    method = next(n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == 'make_package')
    body = ast.get_source_segment(text, method)
    # Class method extraction keeps indentation on subsequent lines.
    lines = body.splitlines()
    body = lines[0]+'\n'+'\n'.join(line[4:] if line.startswith('    ') else line for line in lines[1:])+'\n'
    changes = {
        "'probe': 'experimental native offscreen GPU draw/readback with durable call trace and measured worker stack'":
        "'probe': PROBE, 'faultRecordAppVersion': '1.07', 'eglArchiveSetSha256': self.link['eglArchiveSetSha256'], 'nativePlatform': 'EGL_PLATFORM_ORBIS_MESA', 'pbufferSize': [640,360], 'framebufferSize': [640,360], 'openGLConformanceEstablished': False, 'javaIntegrated': False",
        "'traceHeaderSchema': 2, 'returnedRecordStatus': 'gpu_worker_returned'":
        "'traceHeaderSchema': 1, 'returnedRecordStatus': 'native_egl_worker_returned'",
        "'v107-N-trace.jsonl'": "'v109-N-trace.jsonl'",
        "'v107-N-summary.json'": "'v109-N-summary.json'",
        "'v107-N-fault.json'": "'v109-N-fault.json'",
        "'v107-N-driver.log'": "'v109-N-driver.log'",
        "self.inputs[str(Path(__file__).resolve())]": "self.inputs[str(HERE/'package.py')]",
        "'Outside package in gpu-prototype-package.json'": "'Outside package in gpu-egl-package-1.09.json'",
        "'Outside package in gpu-prototype-package.json to avoid a cyclic receipt'":
        "'Outside package in gpu-egl-package-1.09.json to avoid a cyclic receipt'",
        "'native_gpu_experimental_package_structurally_validated'":
        "'native_egl_experimental_package_structurally_validated'",
    }
    for old, new in changes.items():
        require(body.count(old) == 1, 'Changed bound packaging adaptation anchor: '+old)
        body = body.replace(old, new)
    context = dict(vars(base), HERE=HERE, PROBE=PROBE)
    exec(compile(body, str(HERE/'package.py')+'::make_package', 'exec'), context)
    return context['make_package']


class PackageBuild(base.PackageBuild):
    make_package = adapted_make_package()

    def __init__(self):
        self.out = Path('D:/PS4-Java-Builds/gpu-egl-package-1.09')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
        self.out.mkdir(parents=True)
        self.stage = self.out/'package'
        self.stage.mkdir()
        self.inputs, self.commands = {}, []
        self.phase = 'bind-native-egl-inputs'
        self.report = {
            'schema':1, 'status':'native_egl_package_blocked', 'outputDirectory':str(self.out),
            'titleId':base.TITLE_ID, 'contentId':base.CONTENT_ID, 'title':base.TITLE, 'appVersion':VERSION,
            'probe':PROBE, 'openorbis':'0.5.4', 'targetFirmware':'11.00', 'experimentalSeparateApplication':True,
            'sourceElfRebuiltOrPatched':False, 'softwareFallbackAllowed':False,
            'consoleTested':False, 'gpuAccelerated':False, 'videoOutPresented':False,
            'openGL32Verified':False, 'openGLConformanceEstablished':False, 'javaIntegrated':False, 'nativePlay':False,
            'originalDriverArchivesPreserved':True, 'driverArchivesRebuiltOrPatched':False,
            'faultRecordAppVersion':'1.07',
            'scope':'Static packaging of a real native Zink/EGL core3.2 candidate with two textured/depth readbacks. Console EGL execution, presentation, Java integration, conformance and gameplay remain unverified.',
            'packagingAlgorithmSource':binding(BASE),
        }
        self.bind(__file__)
        self.bind(BASE)

    def prepare(self):
        original = ROOT/'artifacts/gpu-prototype-package.json'
        self.report['originalGpuPackageReport'] = self.bind(original, '8fbe67452f9e3827a057d52b339dfa9c5e31951362c731b47256b14174096996')
        self.original_package = json.loads(original.read_text(encoding='utf-8'))
        link, link_row = self.read_report('gpu-egl-link-1.09.json')
        verified, verified_row = self.read_report('gpu-trace-link-1.07.json')
        baseline, baseline_row = self.read_report('gpu-prototype-link.json')
        build, build_row = self.read_report('gpu-prototype-build.json')
        fetch, fetch_row = self.read_report('gpu-source-fetch.json')
        require(link['status'] == 'strict_linked_native_egl_core32_probe' and link['linkExitCode'] == 0,
                'Require strict-linked native EGL candidate')
        retention=link['nativeEntrypointRetention']
        require(retention['count']==len(retention['symbols'])==602 and retention['missingAfterLink']==[] and
                retention['archiveChanged'] is False and retention['duplicateDefinitionsSuppressed'] is False and
                'vk_common_GetPhysicalDeviceProperties2' in retention['symbols'], 'Missing native dispatch implementation retention')
        self.report['nativeEntrypointRetention']=retention
        require(link['probe'] == PROBE and link['appVersion'] == VERSION and
                link['faultRecordAppVersion'] == '1.07' and link['nativeDriverArchivesChanged'] is False and
                link['nativeGnmProviderReused'] is True and link['nativePlatform'] == 'EGL_PLATFORM_ORBIS_MESA' and
                link['pbufferSize'] == link['framebufferSize'] == [640,360] and
                link['requestedWorkerStackBytes'] == 8388608,
                'Native EGL identity/platform/geometry mismatch')
        require(all(link[k] is False for k in ('consoleTested','gpuAccelerated','openGL32Verified','videoOutPresented','javaIntegrated','nativePlay','softwareFallbackAllowed')),
                'Link report exceeds compile-only scope')
        require(build['gpuDriverBuilt'] is True and build['compileExitCode'] == 0 and
                fetch['status'] == 'fetched_pinned_public_sources' and fetch['sdkBinariesDownloaded'] is False,
                'Require pinned public native-driver build')
        require(build['sourceFetchReport'] == fetch_row and link['driverBuildReport'] == build_row and
                baseline['buildReport']['sha256'] == build_row['sha256'] and baseline['buildReport']['bytes'] == build_row['bytes'] and
                link['baselineLinkReport'] == baseline_row and
                link['verifiedGnmLinkReport'] == verified_row and link['driverArchive'] == build['driverArchive'],
                'Native EGL archive/report provenance mismatch')
        self.bind(baseline['buildReport']['path'],build_row['sha256'])
        for name in ('main.c','probe.c','probe.h','gl_api.h','build.py'):
            require(str((ROOT/'native/gpu/egl-v109'/name).resolve()) in self.inputs, 'New source not bound by strict link: '+name)
        archives = link['eglArchives']
        require(len(archives) == 4 and len({r['path'] for r in archives}) == 4,
                'Expected four distinct EGL/Gallium/glapi/Expat archives')
        archive_set = hashlib.sha256(''.join(r['sha256'] for r in archives).encode('ascii')).hexdigest()
        require(link['eglArchiveSetSha256'] == archive_set, 'EGL archive identity aggregate mismatch')
        self.report['eglArchives'] = [self.bind(r['path'],r['sha256']) for r in archives]
        self.report['eglArchiveSetSha256'] = archive_set
        identity = self.bind(link['identityHeader']['path'],link['identityHeader']['sha256'])
        header = Path(identity['path']).read_text(encoding='utf-8')
        for name, value in [('PS4JAVA_GPU_BUILD_ID',link['buildId']),('PS4JAVA_GPU_DRIVER_SHA',build['driverArchive']['sha256']),('PS4JAVA_EGL_ARCHIVE_SET_SHA',archive_set)]:
            require('#define '+name+' "'+value+'"' in header, 'Compiled EGL identity header mismatch')
        command = next(r['command'] for r in link['commands'] if '-pie' in r['command'] and '--no-undefined' in r['command'])
        require(all(command.count(r['path']) == 1 for r in link['probeObjects']+link['reusedObjects']) and
                len(link['probeObjects']) == 2 and len(link['reusedObjects']) == 4 and
                all(command.count(r['path']) == 1 for r in archives) and
                '--allow-multiple-definition' not in command and '--no-inhibit-exec' not in command,
                'Changed or permissive native link command')
        require(set(link['importAudit']['neededLibraries']) == set(base.LIBRARIES) and
                link['importAudit']['missingStrongProviders'] == [] and
                link['importAudit']['optionalWeakUndefined'] == ['sceKernelInternalMemoryGetAvailableSize'],
                'Unexpected native imports')
        self.link,self.verified,self.build,self.fetch = link,verified,build,fetch
        self.report.update(buildId=link['buildId'],driverArchive=self.bind(build['driverArchive']['path'],build['driverArchive']['sha256']),
            traceIdentityHeader=identity,requestedWorkerStackBytes=8388608,stackUsage=link['stackUsage'],
            gpuLinkReport=link_row,gpuBuildReport=build_row,gpuSourceFetchReport=fetch_row,
            originalGpuLinkReport=baseline_row,verifiedGnmLinkReport=verified_row)
        self.elf = Path(link['probeExecutable']['path'])
        self.report['sourceExecutable'] = self.bind(self.elf,link['probeExecutable']['sha256'])
        self.validator = self.private_validator()
        self.report['lifecycle'] = self.audit_lifecycle()
        self.report['originalImportAudit'] = link['importAudit']
        self.phase = 'convert-public-self'
        self.oelf,self.eboot = self.out/'gpu-egl.oelf',self.stage/'eboot.bin'
        auth_path = ROOT/'native/ps4/self-authinfo.hex'
        self.bind(auth_path)
        auth_text = auth_path.read_text(encoding='utf-8').strip()
        require(re.fullmatch(r'[0-9A-Fa-f]{272}',auth_text), 'Invalid public homebrew AUTHINFO')
        lock_path = ROOT/'native/ps4/dependencies.lock.json'
        self.bind(lock_path)
        self.auth = bytes.fromhex(auth_text)
        auth_lock = json.loads(lock_path.read_text())['selfAuthentication']
        require(hashlib.sha256(self.auth).hexdigest() == auth_lock['sha256'], 'Changed public AUTHINFO')
        self.report['selfAuthentication'] = auth_lock
        self.run([base.SDK/'bin/windows/create-fself.exe','-in',self.elf,'-out',self.oelf,'--eboot',self.eboot,
                  '--paid','0x3800000000000011','--authinfo',auth_text],'create-public-egl-fself')
        self.report.update(convertedOelf=self.bind(self.oelf),eboot=self.bind(self.eboot))
        self.report['oelfStructure'] = self.validator['validate_oelf'](self.oelf)
        self.report['tls'] = self.validator['validate_tls_layout'](self.elf,self.oelf)
        self.report['selfStructure'] = self.validator['validate_self'](self.eboot,self.oelf,True,self.auth)
        self.audit_converted_imports()

    def stage_notices_and_sources(self):
        # Reused objects keep their exact historical sources/identity. The new
        # application sources and compiled identity are staged separately.
        current = self.link
        self.link = self.verified
        try:
            base.PackageBuild.stage_notices_and_sources(self)
        finally:
            self.link = current
        self.report['mesaNoticeCoverage']['scope'] = (
            'Opening pinned source/header notice superset plus complete original Mesa source archive; '
            'the native RADV, EGL, Gallium and glapi archives are separately bound. '
            'The historical RADV-only notice receipt is retained as background.')
        for name in ('main.c','probe.c','probe.h','gl_api.h','build.py','README.md'):
            self.stage_copy(ROOT/'native/gpu/egl-v109'/name,'sources/egl-probe-1.09/'+name)
        self.stage_copy(__file__,'sources/egl-probe-1.09/package.py')
        self.stage_copy(self.link['identityHeader']['path'],'sources/egl-probe-1.09/identity.h',self.link['identityHeader']['sha256'])
        self.stage_copy(self.out/'gpu-egl-link-1.09.json','sources/provenance/gpu-egl-link-1.09.json')
        for index, item in enumerate(self.link['stackUsage']):
            self.stage_copy(item['file']['path'],'sources/egl-probe-1.09/stack-'+str(index)+'.su',item['file']['sha256'])
        mesa = self.sources['mesa-ps4']
        cached = mesa/'subprojects/packagecache'
        wrap = mesa/'subprojects/expat.wrap'
        values = dict(re.findall(r'^([a-z_]+)\s*=\s*(.+)$',wrap.read_text(),re.MULTILINE))
        expat_rows = []
        for filename, digest in [(values['source_filename'],values['source_hash']),(values['patch_filename'],values['patch_hash'])]:
            expat_rows.append(self.stage_copy(cached/filename,'sources/expat/'+filename,digest))
        for filename in ('COPYING','LICENSE.build','meson.build','meson_options.txt'):
            self.stage_copy(mesa/'subprojects/expat-2.5.0'/filename,'sources/expat/'+filename)
        self.stage_copy(wrap,'sources/expat/expat.wrap')
        self.stage_copy(mesa/'subprojects/expat-2.5.0/COPYING','notices/Expat-2.5.0-MIT.txt')
        self.report['expatSourceArchives'] = expat_rows
        self.stage_text('notices/EGL-probe-1.09.txt',
            'PS4 Java GPU Probe1.09 - native Orbis Zink/EGL candidate\n\n'
            'Included trace-probe-1.07 sources describe unchanged borrowed RADV/provider/fault objects, not the new application version. '
            'The fatal callback format intentionally retains appVersion1.07; buildId/runId match the1.09 application. '
            'New source and identity live in sources/egl-probe-1.09.\n\n'
            'This package requests real OpenGL3.2 core on a640x360 Orbis pbuffer and checks two textured/depth scenes. '
            'Compilation/packaging do not establish console EGL execution, full OpenGL conformance, presentation, Java GPU use, performance or gameplay. '
            'No software renderer is accepted.\n\n'
            'The unchanged Expat2.5.0 source archive, Meson wrap patch and MIT license are included. '
            'Historical driver-build recipe divergence remains explicit; no reproducible rebuild is claimed.\n')

    def finish_report(self):
        for row in self.inputs.values():
            require(binding(row['path']) == row,'Input changed during EGL packaging: '+row['path'])
        self.report.update(inputs=list(self.inputs.values()),commands=self.commands)
        data = json.dumps(self.report,indent=2)+'\n'
        (self.out/'package-report.json').write_text(data,encoding='utf-8')
        target = ROOT/'artifacts/gpu-egl-package-1.09.json'
        target.write_text(data,encoding='utf-8')
        print(json.dumps({'status':self.report['status'],'report':str(target),
            **({'error':self.report['blocker']['detail']} if 'blocker' in self.report else {})}))


def main():
    package = PackageBuild()
    try:
        package.prepare()
        package.make_package()
        package.finish_report()
        return 0
    except (OSError,ValueError,KeyError,struct.error,subprocess.TimeoutExpired) as error:
        package.report.update(status='native_egl_package_blocked',blocker={'phase':package.phase,'detail':str(error)})
        package.finish_report()
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
