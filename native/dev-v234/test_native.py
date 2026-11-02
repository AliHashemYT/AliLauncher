"""AliLauncher by AliHashemYT. Execute the actual account adapter on PC.

SaveData, atomic writes and volatile handoff providers are injected with counters.
MinGW lacks lstat: this regular-file fixture uses stat; it does not validate
Orbis no-follow filesystem behavior. This is never a live account/PS4 operation.
"""
from pathlib import Path
import argparse,subprocess,json,os,hashlib
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
def bind(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);state=out/'state';state.mkdir();commands=[]
    compiler=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe';exe=out/'private-native-reference.exe'
    env=dict(os.environ)
    for key in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS']:env.pop(key,None)
    for label,c in [('compile',[compiler,'-std=c++17','-O2','-static','-UNDEBUG','-Dlstat=stat','-DALILAUNCHER_PRIVATE_PERSONAL_HOST_REFERENCE=1','-I',HERE/'auth','-I',ROOT/'native/launcher-v231/core','-I',ROOT/'native/launcher-v231/auth',HERE/'core/account.cpp',HERE/'core/PrivateNativeReference.cpp','-o',exe]),
                    ('execute',[exe,state,HERE/'private-personal.ini'])]:
        r=subprocess.run(list(map(str,c)),env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=60)
        p=out/(label+'.log');p.write_text(r.stdout+r.stderr,encoding='utf8',newline='\n');commands.append(dict(label=label,exitCode=r.returncode,log=bind(p)))
        if r.returncode:raise RuntimeError(str(p)+' exit='+str(r.returncode))
        if label=='execute':assert 'PRIVATE_NATIVE_PC_PASS' in r.stdout
    (out/'result.json').write_text(json.dumps(dict(schema=1,status='PC_actual_native_account_adapter_isolation_passed',commands=commands,hostLstatUsesStatForRegularFileFixture=True,orbisNoFollowProven=False,physicalPs4=False,realAccountsRead=False),indent=2)+'\n',encoding='utf8',newline='\n')
    print('PRIVATE_NATIVE_PC_PASS actualAccountAdapter=true injectedSaveData=true noRealAccounts=true physicalPs4=false')
if __name__=='__main__':main()
