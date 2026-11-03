"""AliLauncher — created and maintained by AliHashemYT.

Check the early native boot contract as well as the complete input table.
The early aliases use that table directly, avoiding independently stale pins.
"""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,HERE,LLVM,bind,run,output

TARGETS={'IMAGE':'/app0/jre25/lib/modules','JAR':'/app0/game263/boot.jar'}
ROW=re.compile(r'\{"([^"\n]+)",([0-9]+)ULL,"([0-9a-f]{64})"\},')

def advance_markers(text):
    # Replace only the escaped diagnostic JSON field, never dependency versions.
    return text.replace(r'\"appVersion\":\"0.25\"',r'\"appVersion\":\"0.26\"')

def unified_header(text,preflight):
    table='static const GameInput game_inputs[]={\n'+''.join('{"'+r['target']+'",'+str(r['file']['bytes'])+'ULL,"'+r['file']['sha256']+'"},\n' for r in preflight)+'};'
    text,count=re.subn(r'static const GameInput game_inputs\[\]=\{.*?\};',lambda _:table,text,flags=re.S);assert count==1
    rows=list(ROW.finditer(text))
    assert len(rows)==61
    for name,target in TARGETS.items():
        indexes=[i for i,r in enumerate(rows) if r[1]==target];assert len(indexes)==1
        for field,member in [('BYTES','bytes'),('SHA','sha')]:
            pattern=r'^#define ALI25_'+name+'_'+field+r' .+$'
            text,count=re.subn(pattern,'#define ALI25_'+name+'_'+field+' (game_inputs['+str(indexes[0])+'].'+member+')',text,flags=re.M)
            assert count==1
    return text

def verify(header,game):
    text=Path(header).read_text(encoding='utf8');rows=list(ROW.finditer(text));assert len(rows)==len(game['preflight'])==61
    for actual,expected in zip(rows,game['preflight']):
        assert (actual[1],int(actual[2]),actual[3])==(expected['target'],expected['file']['bytes'],expected['file']['sha256'])
        assert bind(expected['file']['path'])==expected['file']
    for name,target in TARGETS.items():
        index=next(i for i,r in enumerate(rows) if r[1]==target)
        for field,member in [('BYTES','bytes'),('SHA','sha')]:
            assert re.search(r'^#define ALI25_'+name+'_'+field+r' \(game_inputs\['+str(index)+r'\]\.'+member+r'\)$',text,re.M),'Early native contract is independent/stale: '+name+'_'+field
    return dict(all61InputsMatched=True,earlyImageAndBootAliasesUseSameInputTable=True)

def compile_reference(header,out):
    exe=out/'compiled-early-and-table-contract.exe'
    command=[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',Path(header).parent,'-I',ROOT/'native/minecraft-entry-probe-v2','-I',ROOT/'native/openjdk',HERE/'game245/contract_reference.cpp','-o',exe]
    result=run(command,out,'compile-real-native-file-hash-and-generated-contract',120)
    assert not result['exitCode'],result['log']['path']
    return exe,result

def execute(exe,stage,content,out,label,expectedFailures=0):
    result=run([exe,stage,content],out,label,180);assert not result['exitCode'],result['log']['path']
    data=json.loads(Path(result['log']['path']).read_text())
    assert data['tableChecks']==61 and data['tableFailures']==expectedFailures
    return data,result

def package_check(game,stage):
    out=output('minecraft263-game245-extracted-contract')
    verified=verify(Path(game['outputDirectory'])/'java25_identity.h',game)
    exe,compiled=compile_reference(Path(game['outputDirectory'])/'java25_identity.h',out)
    content=Path('G:/OrbisCraft-Builds/minecraft263-content')
    result,executed=execute(exe,stage,content,out,'execute-early-and-all61-checks-on-extracted-package')
    assert result['earlyImageCode']==result['earlyJarCode']==0
    return dict(**verified,earlyChecksExecutedOnExtractedPackage=True,result=result,commands=[compiled,executed],physicalPs4Tested=False)
