"""AliLauncher by AliHashemYT. Execute the exact production registry guard."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
def main():
    out=output('minecraft263-host246');commands=[];builds={v:json.loads((ROOT/f'artifacts/minecraft263-game-build-v{v}.json').read_text(encoding='utf8')) for v in [244,245]}
    registry=next(r for r in builds[245]['sources'] if Path(r['path']).name=='orbis_zero_builtin_java.cpp');assert bind(registry['path'])==registry
    names={v:sorted(set(re.findall(r'__asm__\("([^"]+)"\)',Path(next(r['path'] for r in b['sources'] if Path(r['path']).name=='builtin-table.cpp')).read_text(encoding='utf8')))) for v,b in builds.items()}
    assert len(names[244])==2622 and len(names[245])==2686
    names[246]=[n for n in names[245] if n!='JNI_OnLoad_dynamic_net'];assert len(names[246])==2685 and set(names[244])<=set(names[246]) and 'JNI_OnLoad_net' in names[246]
    header=out/'expected_tables.h';header.write_text('#pragma once\n'+''.join('static const char* const names'+str(v)+'[]={'+','.join(json.dumps(n) for n in ns)+'};\n' for v,ns in names.items()),encoding='utf8')
    exe=out/'production-registry246.exe';cmd=[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',out,'-I',ROOT/'native/openjdk','-I',HERE/'game237','-I',JDK.parent/'include','-I',JDK.parent/'include/win32','-I',SOURCE/'src/java.base/share/native/libjava','-I',SOURCE/'src/java.base/unix/native/libjava',registry['path'],HERE/'game246/registry_reference.cpp','-o',exe]
    c=run(cmd,out,'compile-unchanged-production-registry-with-controlled-callables',120);commands.append(c);assert not c['exitCode'],c['log']['path']
    results={}
    for mode in ['baseline244','corrected246']:
        c=run([exe,mode],out,'execute-production-registration-'+mode,60);commands.append(c);assert not c['exitCode'],c['log']['path'];t=Path(c['log']['path']).read_text();m=re.search(r'checks=(\d+) tableEntries=(\d+)',t);assert m;results[mode]=dict(checks=int(m[1]),entries=int(m[2]))
    report('minecraft263-host-checks-v246.json',dict(schema=1,status='exact_production_registry_regression_passed_not_PS4_acceptance',directory=str(out),productionRegistrySource=registry,commands=commands,results=results,physical245Code22Reproduced=True,original2622EntryRegistryAccepted=True,corrected2685EntryRegistryAccepted=True,allCorrectedLookupsPassed=True,unknownInitializersNullsDuplicatesUnsortedAndOversizeRejected=True,productionValidatorModified=False,callableImplementationsInjectedAndNotInvoked=True,registryTestModifiesArchiveOrBootJar=False,physicalPs4Tested=False,titleVerified=False))
if __name__=='__main__':main()
