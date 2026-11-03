"""AliLauncher by AliHashemYT. Execute the actual upstream OnLoad body."""
import importlib.util,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-onload246');commands=[]
    old=json.loads((ROOT/'artifacts/minecraft263-network-components-v245.json').read_text(encoding='utf8'))
    unit=next(u for u in old['units'] if Path(u['source']['path']).name=='net_util.c')
    for r in [unit['source'],unit['upstream']]:assert bind(r['path'])==r
    spec=importlib.util.spec_from_file_location('extract246',ROOT/'native/openjdk/prepare-source.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    upstream=Path(unit['upstream']['path']).read_text(encoding='utf8')
    body=helper.extract_function(upstream,'DEF_JNI_OnLoad(JavaVM *vm, void *reserved)')
    assert body in Path(unit['source']['path']).read_text(encoding='utf8')
    (out/'upstream_onload_body.h').write_text(upstream.split('*/',1)[0]+'*/\nJNIEXPORT jint JNICALL\n'+body+'\n',encoding='utf8')
    tail=Path(unit['source']['path']).read_text(encoding='utf8').split('#undef JNI_OnLoad_net\n',1)[1]
    assert tail.count('JNIEXPORT jint JNICALL JNI_OnLoad_net')==1
    (out/'old_adapter.h').write_text(tail.replace('JNI_OnLoad_net(','ali245_checked_net_onload('),encoding='utf8')
    exe=out/'onload246.exe'
    command=[LLVM/'clang.exe','-std=gnu11','-O2','-static','-DSTATIC_BUILD=1','-DLIBRARY_NAME=net','-I',out,'-I',HERE/'game246','-I',JDK.parent/'include','-I',JDK.parent/'include/win32','-I',SOURCE/'src/java.base/share/native/libjava','-I',SOURCE/'src/java.base/unix/native/libjava','-I',SOURCE/'src/java.base/share/native/include',HERE/'game246/onload_reference.c','-o',exe]
    r=run(command,out,'compile-genuine-OnLoad-body-with-controlled-JNI-platform-boundaries');commands.append(r);assert not r['exitCode'],r['log']['path']
    r=run([exe],out,'execute-original-and-corrected-network-initializers');commands.append(r);assert not r['exitCode'],r['log']['path']
    text=Path(r['log']['path']).read_text();checks=int(re.search(r'checks=(\d+)',text)[1])
    report('minecraft263-onload-host-v246.json',dict(schema=1,status='actual_upstream_body_and_adapters_passed_PC_not_PS4_networking',commands=commands,checks=checks,upstream=unit['upstream'],upstreamMacroHeader=bind(SOURCE/'src/java.base/share/native/libjava/jni_util.h'),originalAdapter=unit['source'],correctedAdapter=bind(HERE/'game246/net_onload_adapter.h'),oldVersionMismatchReproduced=True,realUpstreamBodyExecuted=True,platformAndJniBoundariesInjected=True,successAndFailureCasesPreserved=True,physicalPs4Tested=False,realSocketOrTlsExecuted=False))
if __name__=='__main__':main()
