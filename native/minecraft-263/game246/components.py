"""AliLauncher by AliHashemYT. Callable JNI inventory and checked net OnLoad."""
import json,shutil,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
HELPER='JNI_OnLoad_dynamic_net'
def main():
    source=ROOT/'artifacts/minecraft263-network-components-v245.json';old=json.loads(source.read_text(encoding='utf8'))
    for row in [old['archive'],*[r['source'] for r in old['units']],*[r['object'] for r in old['units']]]:assert bind(row['path'])==row
    names=old['symbols'];assert names.count(HELPER)==1 and 'JNI_OnLoad_net' in names
    filtered=[n for n in names if n!=HELPER];assert len(filtered)==64
    test=json.loads((ROOT/'artifacts/minecraft263-onload-host-v246.json').read_text(encoding='utf8'))
    assert test['oldVersionMismatchReproduced'] and test['successAndFailureCasesPreserved']
    adapter=HERE/'game246/net_onload_adapter.h';assert bind(adapter)==test['correctedAdapter']
    out=output('minecraft263-net246');commands=[];units=list(old['units'])
    index=next(i for i,u in enumerate(units) if Path(u['source']['path']).name=='net_util.c');unit=units[index]
    text=Path(unit['source']['path']).read_text(encoding='utf8');prefix,tail=text.split('#undef JNI_OnLoad_net\n',1)
    assert 'jint v=ali245_upstream_net_onload(vm,r)' in tail
    native=out/'net_util.c';native.write_text(prefix+'#undef JNI_OnLoad_net\n'+adapter.read_text(encoding='utf8'),encoding='utf8')
    obj=out/'net_util.o';cmd=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==unit['object']['path']))
    cmd[cmd.index('-c')+1]=str(native);cmd[cmd.index('-o')+1]=str(obj)
    r=run(cmd,out,'compile-checked-genuine-net-initializer',120);commands.append(r);assert not r['exitCode'],r['log']['path']
    units[index]=dict(unit,source=bind(native),object=bind(obj),baseline245Source=unit['source'],baseline245Object=unit['object'])
    archive=out/'libjava25-network246.a';shutil.copyfile(old['archive']['path'],archive)
    r=run([LLVM/'llvm-ar.exe','r',archive,obj],out,'replace-only-net-initializer-in-network-archive',120);commands.append(r);assert not r['exitCode'],r['log']['path']
    report('minecraft263-network-components-v246.json',dict(old,directory=str(out),archive=bind(archive),units=units,commands=commands,symbols=filtered,allExportedSymbolsIncludingInternalHelper=names,excludedStaticBuildHelpers=[HELPER],baseline245=bind(source),baseline245Archive=old['archive'],onloadAdapter=bind(adapter),initializerHostProof=bind(ROOT/'artifacts/minecraft263-onload-host-v246.json'),onlyNetUtilObjectReplaced=True,status='callable_registry_and_real_initializer_version_result_corrected',physicalPs4Tested=False))
if __name__=='__main__':main()
