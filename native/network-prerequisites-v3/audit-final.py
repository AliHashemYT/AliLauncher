"""Check actual1.50 imports and setup-call retention; no console execution."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as file:sha=hashlib.file_digest(file,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/network-setup-final-reference-v150.json';assert not target.exists()
    oldpath=ROOT/'artifacts/gpu-java-window-build-1.49.json';path=ROOT/'artifacts/gpu-java-window-build-1.50.json'
    old=json.loads(oldpath.read_text());new=json.loads(path.read_text());commands=[]
    def run(command):
        command=list(map(str,command));proc=subprocess.run(command,capture_output=True,text=True,errors='strict',timeout=60);assert proc.returncode==0,proc.stderr;commands.append(dict(command=command,exitCode=0));return proc.stdout
    imports=[]
    for data in (old,new):
        assert binding(data['executable']['path'])==data['executable']
        text=run([LLVM/'llvm-nm.exe','--undefined-only',data['executable']['path']]);imports.append(set(re.findall(r'^\s*[Uw]\s+(\S+)$',text,re.M)))
    added=sorted(imports[1]-imports[0]);assert added==[] and not imports[0]-imports[1]
    assert 'sceNetTerm' not in imports[1]
    symbols=run([LLVM/'llvm-nm.exe','--defined-only',new['executable']['path']]);names=['ps4java_gpu_java_network_prerequisites']
    names+=re.findall(r'^\S+\s+[TWt]\s+(\S*ps4java_net_(?:acquire|release)\S*)$',symbols,re.M)
    text=run([LLVM/'llvm-objdump.exe','--disassemble-symbols='+','.join(names),new['executable']['path']])
    counts={name:len(re.findall(r'\bcallq\s+[^\n]*<'+name+r'(?:@plt)?>',text)) for name in ('sceSysmoduleLoadModuleInternal','sceNetInit','sceNetPoolCreate','sceNetPoolDestroy')}
    assert all(count>=1 for count in counts.values()),counts
    assert new['activeJvmArchive']==old['activeJvmArchive'] and new['runtimeImage']==old['runtimeImage'] and new['staticBindings']==old['staticBindings']==4424
    assert new['networkPrerequisitePayloads']==old['networkPrerequisitePayloads']
    value=dict(schema=1,status='passed_actual_scenet_module_setup_call_retention',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
               previousSession=binding(oldpath),session=binding(path),sourceExecutable=new['executable'],newUndefinedImports=added,
               priorUndefinedImportsPreserved=True,selectedNativeSymbols=names,retainedSetupCallCounts=counts,
               oldVmImageAndJavaPayloadsPreserved=True,globalNetTermImported=False,staticBindings=4424,
               actualFirmwareSetupExecuted=False,crashCauseConfirmed=False,consoleTested=False,nativePlay=False,
               commands=commands,inputs=[binding(__file__),binding(oldpath),binding(path),old['executable'],new['executable'],binding(LLVM/'llvm-nm.exe'),binding(LLVM/'llvm-objdump.exe')],
               scope='Final ELF adds exactly the three public SDK setup/pool imports and retains their actual call sites. Source-patched host tests cover control flow; this is not a firmware-call, DNS, pool-destruction-status or crash-repair result.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target),newImports=added)))

if __name__=='__main__':main()
