"""AliLauncher by AliHashemYT. Execute upstream native-boundary policy on LLVM.

Adapts tool names only; does not rewrite the upstream policy or downgrade any
finding. Compile-verified policy entries do not mean physical PS4 success.
"""
from pathlib import Path
import contextlib,importlib.util,io,json,subprocess,sys
from build_c2_slice import ROOT,CYRENE,LLVM,bind

def verify(binary,out):
    source=CYRENE/'common/orbis-export/tools/audit_orbis_binaries.py';policy=source.with_name('orbis_native_policy.json')
    spec=importlib.util.spec_from_file_location('cyrene_boundary_audit',source);audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    def command(*args):
        name={'readelf':'llvm-readelf.exe','objdump':'llvm-objdump.exe'}[args[0]]
        return subprocess.run([str(LLVM/name),*map(str,args[1:])],check=True,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180).stdout
    audit.command=command;old=list(sys.argv);report=out/'upstream-boundary-audit.json';captured=io.StringIO()
    try:
        sys.argv=[str(source),'--policy',str(policy),'--output',str(report),str(binary)]
        with contextlib.redirect_stdout(captured):code=audit.main()
    finally:sys.argv=old
    log=out/'upstream-boundary-audit.log';log.write_text(captured.getvalue(),encoding='utf8')
    assert not code,'Upstream boundary audit failed; inspect '+str(log)
    result=json.loads(report.read_text())
    return dict(status='upstream_boundary_policy_passed_not_PS4',findings=len(result['findings']),policy=bind(policy),upstreamSource=bind(source),adapter=bind(__file__),report=bind(report))

if __name__=='__main__':
    p=ROOT/'artifacts/alilauncher-c2-prx251.json';r=json.loads(p.read_text());result=verify(Path(r['elf']['path']),Path(r['outputDirectory']));q=ROOT/'artifacts/alilauncher-c2-boundary251.json';q.write_text(json.dumps(result,indent=2)+'\n');print(q)
