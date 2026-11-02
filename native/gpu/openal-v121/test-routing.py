"""Run scoped wrappers and unchanged production adapter with supplied native returns."""
from datetime import datetime,timezone
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';SDK=ROOT/'.deps/openorbis-0.5.4/include'
def binding(path):
    path=Path(path).resolve();return dict(path=str(path),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--replace-candidate-report',action='store_true');options=parser.parse_args()
    out=Path('D:/PS4-Java-Builds/gpu-openal-semaphore-1.21')/datetime.now(timezone.utc).strftime('reference-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path):
        row=binding(path);inputs[row['path']]=row;return row
    def run(command,name):
        command=list(map(str,command));bind(command[0]);result=subprocess.run(command,env=env,capture_output=True,text=True,timeout=120)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr)
        commands.append(dict(command=command,exitCode=result.returncode,log=bind(log)));assert result.returncode==0,str(log)
        return result.stdout
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    mock=out/'pc-supplied-native';(mock/'orbis').mkdir(parents=True)
    kernel=SDK/'orbis/libkernel.h';bind(kernel);text=kernel.read_text()
    names=('sceKernelCreateSema','sceKernelDeleteSema','sceKernelSignalSema','sceKernelPollSema','sceKernelWaitSema','sceKernelGettimeofday')
    declarations=[]
    for name in names:
        matches=re.findall(r'^int32_t '+name+r'\([^;]+;',text,re.M);assert len(matches)==1;declarations.append(matches[0])
    errors=SDK/'orbis/_types/errors.h';bind(errors);(mock/'orbis/errors.h').write_bytes(errors.read_bytes());bind(mock/'orbis/errors.h')
    kernel_mock=mock/'orbis/libkernel.h'
    kernel_mock.write_text('#pragma once\n#include <stdint.h>\n#include <stddef.h>\n#include "errors.h"\ntypedef struct _OrbisKernelSema* OrbisKernelSema;\ntypedef struct { size_t sz; } OrbisKernelSemaOptParam;\ntypedef uint32_t OrbisKernelUseconds;\ntypedef struct { int64_t tv_sec, tv_usec; } OrbisKernelTimeval;\nextern "C" {\n'+'\n'.join(declarations)+'\n}\n');bind(kernel_mock)
    sem=SDK/'semaphore.h';bind(sem);match=re.search(r'typedef struct \{\s*volatile int __val\[[^\]]+\];\s*\} sem_t;',sem.read_text());assert match
    # The PC is LLP64. Keep target LP64 sem_t bytes for the real adapter storage.
    (mock/'semaphore.h').write_text('#pragma once\n#include <time.h>\n'+match.group(0).replace('sizeof(long)','8')+'\n');bind(mock/'semaphore.h')
    for path in (HERE/'openal_sem.h',HERE/'openal_trace.h',HERE/'routing_reference.cpp',HERE/'test-routing.py',ROOT/'native/openjdk/orbis_semaphore.cpp',ROOT/'native/openjdk/orbis_semaphore.h'):bind(path)
    build_path=ROOT/'artifacts/gpu-openal-semaphore-build-1.21.json';build=json.loads(build_path.read_text());bind(build_path);bind(build['audioOutArchive']['path'])
    exe=out/'routing-reference.exe'
    run([LLVM/'clang++.exe','-std=c++17','-O1','-Wall','-Wextra','-Werror','-I',mock,'-I',HERE,'-I',ROOT/'native/openjdk',ROOT/'native/openjdk/orbis_semaphore.cpp',HERE/'routing_reference.cpp','-o',exe],'compile');bind(exe)
    output=run([exe],'execute');assert 'PASS: 10 real-wrapper and production-adapter response cases; 30 callbacks; errno preserved' in output
    report=dict(schema=1,status='passed_scoped_openal_callback_and_error_reference',appVersion='1.21',outputDirectory=str(out),cases=10,callbackRecords=30,
        exactWrapperHeader=bind(HERE/'openal_sem.h'),realProductionAdapter=bind(ROOT/'native/openjdk/orbis_semaphore.cpp'),nativeBuild=bind(build_path),
        suppliedNativeResponses={'create':['0','ORBIS_KERNEL_ERROR_ENOSPC'],'signal':['0','ORBIS_KERNEL_ERROR_EINVAL'],'wait':['0','ORBIS_KERNEL_ERROR_EINTR'],'poll':['0','ORBIS_KERNEL_ERROR_EBUSY'],'delete':['0','ORBIS_KERNEL_ERROR_EIO']},
        errnoSideEffectInjected='trace callback deliberately sets errno=EDOM; actual native entry and wrapper result errno remain correct',
        targetSemAbiBytes=32,pcSemTypeAdjustment='SDK sem_t expression sizeof(long) replaced by literal 8 for LLP64 host',
        consoleTested=False,nativePlay=False,scope='Real scoped wrapper and unchanged native adapter run with supplied native callbacks; no firmware scheduling or OpenAL integration execution established.',commands=commands,inputs=list(inputs.values()))
    for row in inputs.values():assert binding(row['path'])==row
    target=ROOT/'artifacts/gpu-openal-semaphore-reference-1.21.json';assert not target.exists() or options.replace_candidate_report;target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),output=output.strip())))
if __name__=='__main__':main()
