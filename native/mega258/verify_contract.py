"""AliLauncher by AliHashemYT. Execute the production70-file native contract."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,shutil,subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime-next251"))
from build_c2_slice import ROOT,LLVM,bind

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',type=Path);args=parser.parse_args()
    gp=ROOT/'artifacts/minecraft263-game258.json';g=json.loads(gp.read_text(encoding='utf8'));assert len(g['preflight'])==70
    out=Path('G:/OrbisCraft-Builds/game-contract258')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    app=args.stage or out/'app';content=out/'content';content.mkdir();commands=[]
    for row in g['preflight']:
        target=row['target'];expected=row['file'];assert bind(expected['path'])==expected
        dest=app/target[6:]if target.startswith('/app0/')else content/target.removeprefix('/data/ps4java/port263/content/')
        if args.stage and target.startswith('/app0/'):assert bind(dest)['sha256']==expected['sha256'];continue
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(expected['path'],dest)
    exe=out/'contract.exe';source=Path(__file__).resolve().parents[1]/'runtime-next251/game_contract.cpp';header=Path(g['outputDirectory'])/'java25_identity.h'
    def run(c,label):
        c=list(map(str,c));p=subprocess.run(c,capture_output=True,text=True,timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
    run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',header.parent,'-I',ROOT/'native/minecraft-entry-probe-v2','-I',ROOT/'native/openjdk',source,'-o',exe],'compile-production-hash-contract')
    good=json.loads(run([exe,app,content],'execute-all70-inputs'));assert good==dict(failedIndexes=[],checks=70,failures=0,earlyImage=0,earlyJar=0)
    if not args.stage:
        policy=app/'jre25/conf/security/policy/unlimited/default_local.policy';original=policy.read_bytes();policy.write_bytes(b'corrupt fixture')
        bad=json.loads(run([exe,app,content],'reject-corrupt-JCE-policy'));assert bad['failures']==1 and bad['earlyImage']==bad['earlyJar']==0 and bad['failedIndexes'][0]>=61
        policy.write_bytes(original)
    receipt=ROOT/'artifacts'/('minecraft263-extracted-contract258.json'if args.stage else 'minecraft263-contract258-reference.json')
    receipt.write_text(json.dumps(dict(schema=1,status='actual_native_hash_checks_passed_on_host_not_PS4',checks=70,completeContract=good,corruptPolicyRejected=not args.stage,commands=commands,sources=[bind(p)for p in [source,header,Path(__file__)]],build=bind(gp),physicalPS4Tested=False),indent=2)+'\n',encoding='utf8');print(receipt)
if __name__=='__main__':main()
