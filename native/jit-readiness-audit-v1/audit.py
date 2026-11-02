"""Record actual current compiler flags/source families; no JIT execution claim."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];SOURCE=ROOT/'.deps/openjdk17-bsd'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/jit-readiness-static-audit-v1.json';assert not target.exists()
    vm_path=ROOT/'artifacts/hotspot-audio-format-vm-v1.json';vm=json.loads(vm_path.read_text());session_path=ROOT/'artifacts/gpu-java-window-build-1.41.json';session=json.loads(session_path.read_text())
    assert binding(vm['hotspotArchive']['path'])==vm['hotspotArchive']==session['activeJvmArchive']
    unit_flags={u['member']:{a for a in u['command'] if a.startswith('-D')} for u in vm['units']}
    zero=[name for name,flags in unit_flags.items() if '-DZERO' in flags]
    compiler_units=[name for name,flags in unit_flags.items() if any(a in flags for a in ('-DCOMPILER1','-DCOMPILER1=1','-DCOMPILER2','-DCOMPILER2=1'))]
    zero_sources=[u['source'] for u in vm['units'] if '/cpu/zero/' in u['source']['path'].replace('\\','/') or '/os_cpu/bsd_zero/' in u['source']['path'].replace('\\','/')]
    x86_sources=[u['source'] for u in vm['units'] if '/cpu/x86/' in u['source']['path'].replace('\\','/') or '/os_cpu/bsd_x86/' in u['source']['path'].replace('\\','/')]
    assert zero and zero_sources and not compiler_units and not x86_sources
    source=SOURCE/'src/hotspot/cpu/zero/vm_version_zero.cpp';data=source.read_bytes().replace(b'\r\n',b'\n')
    expected=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'rev-parse',PIN+':'+source.relative_to(SOURCE).as_posix()],text=True).strip()
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==expected
    lines=source.read_text().splitlines();matches=[dict(line=i+1,text=line.strip()) for i,line in enumerate(lines) if 'UNSUPPORTED_OPTION(UseCompiler)' in line];assert len(matches)==1
    result=dict(schema=1,status='current_zero_build_flags_and_pinned_source_audited_no_jit',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        candidateSession=binding(session_path),vmBuild=binding(vm_path),hotspotArchive=vm['hotspotArchive'],sourceCommit=PIN,
        totalVmMembers=vm['selected'],recordedCompilationUnits=len(vm['units']),zeroFlagCompilationUnits=len(zero),compiler1Or2FlagUnits=compiler_units,
        zeroCpuOsSources=zero_sources,x86CpuOsSources=x86_sources,upstreamZeroCompilerPolicy=binding(source),upstreamUseCompilerPolicy=matches,
        jitEnabled=False,jitJavaMethodExecutionVerified=False,currentRuntime='OpenJDK17 HotSpot Zero interpreter',targetCpu='x86-64 PS4',
        inputs=[binding(__file__),binding(vm_path),binding(session_path),vm['hotspotArchive'],binding(source)],
        scope='Read-only compilation metadata, current archive hash and pinned upstream policy. No new compiler backend, executable-memory operation, timing benchmark or console JIT result. A source family containing x86-64 is not evidence it is compiled for this runtime.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target),zeroUnits=len(zero),zeroCpuOsUnits=len(zero_sources))))

if __name__=='__main__':main()
