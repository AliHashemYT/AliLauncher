#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.
Private incremental build on verified2.31 archives; NOT a public/clean-clone build.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,subprocess,uuid,os,shutil
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(path):
    p=Path(path).resolve()
    with p.open('rb')as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--checks',type=Path,required=True);p.add_argument('--playable-rollback-receipt',type=Path,required=True);p.add_argument('--private-personal',action='store_true',help='Explicit personal console test only; not authorized for redistribution');a=p.parse_args()
    if not a.private_personal:raise ValueError('Explicit --private-personal selection is required')
    branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
    assert branch=='dev/private-2.34','Keep private recovery separate from stable and Java25 branches'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip(),'Commit validated source before building the candidate'
    subprocess.run(['git','ls-files','--error-unmatch','native/dev-v234/auth/AccountSession.java','native/dev-v234/core/account.cpp','native/dev-v234/private-personal.ini'],cwd=ROOT,capture_output=True,check=True)
    from private_config import validate_capsule
    validate_capsule((HERE/'private-personal.ini').read_text(encoding='utf8'))
    checks=json.loads(a.checks.read_text(encoding='utf8'));assert checks['status']=='pc_source_checks_passed' and checks['completeBridgeBuiltFromSource'] and checks['privatePersonalChecksPassed']
    bridge=a.checks.parent/'bridge/ps4-real-minecraft-launch.jar';assert {k:bind(bridge)[k]for k in ['bytes','sha256']}==checks['dependencyBridge']
    baseline=ROOT/'artifacts/alilauncher-build-2.31.json';base=json.loads(baseline.read_text(encoding='utf8'))
    package_receipt=ROOT/'artifacts/alilauncher-package-2.31.json';package=json.loads(package_receipt.read_text(encoding='utf8'))
    playable=json.loads(a.playable_rollback_receipt.read_text(encoding='utf8'));assert playable['appVersion']=='2.33'
    assert bind(playable['package']['path'])==playable['package'],'Preserve the working2.33 rollback'
    assert all(bind(r['path'])==r for r in base['sourceTree']),'Frozen source changed'
    assert bind(package['package']['path'])==package['package'],'Rollback package changed'
    bridge_inputs=json.loads((a.checks.parent/'bridge/bridge-build.json').read_text(encoding='utf8'))
    for relative,row in bridge_inputs['sources'].items():
        assert {k:bind(ROOT/relative)[k]for k in ['bytes','sha256']}==row,'Bridge source changed after checks'
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    rollback=out/'rollback';rollback.mkdir();rollback_file=rollback/'AliLauncher-2.31-rollback.pkg';shutil.copyfile(package['package']['path'],rollback_file)
    assert bind(rollback_file)['sha256']==package['package']['sha256']
    identity='alilauncher-dev234-'+uuid.uuid4().hex[:16];(out/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+identity+'"\n',encoding='utf8',newline='\n')
    env=dict(os.environ);commands=[];replacements={};objects=dict(base['objects']);sources=[]
    def run(c,label):
        c=list(map(str,c));actual=c
        if '-pie'in c:
            rsp=out/'link.rsp';rsp.write_text('\n'.join('"'+s.replace('\\','/').replace('"','\\"')+'"'for s in c[1:]),encoding='utf8');actual=[c[0],'@'+str(rsp)]
        r=subprocess.run(actual,cwd=out,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=600)
        log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8');commands.append({'command':c,'exitCode':r.returncode,'log':bind(log)})
        print(label,r.returncode,flush=True)
        if r.returncode:raise RuntimeError(str(log))
    # Validate every retained file used in the actual link, not just named summaries.
    link=list(next(c['command']for c in base['commands']if '-pie'in c['command']));providers=[]
    for value in link:
        if value.endswith(('.o','.a')):
            providers.append(bind(value))
    audit=json.loads((ROOT/'release/baseline-2.31-audit.json').read_text(encoding='utf8'))
    direct=[Path(s)for s in link if s.endswith('.o')]
    archives=sorted(set(s for command in base['commands']for s in command['command']if s.endswith('.a')))
    for path,row in [*zip(direct,audit['directLinkedObjects']),*zip(map(Path,archives),audit['staticArchives'])]:
        assert all(bind(path)[k]==row[k]for k in ['bytes','sha256']),'Retained2.31 provider changed: '+path.name
    for command in base['commands']:
        c=list(command['command'])
        if '-c'not in c:continue
        source=Path(c[c.index('-c')+1])
        if not source.is_relative_to(ROOT/'native/launcher-v231'):continue
        if source.name=='account.cpp':source=HERE/'core/account.cpp'
        if source.name=='platform_session.cpp':source=HERE/'auth/platform_session.cpp'
        dest=out/('frontend-'+source.stem+'.o');old=c[c.index('-o')+1]
        c=[s for s in c if s!='-H'];c[1:1]=['-I',str(out),'-I',str(HERE/'auth')]
        c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest)
        run(c,'compile-'+source.stem);replacements[old]=str(dest);sources.append(bind(source))
        for key,row in list(objects.items()):
            if row['path']==old:objects[key]=bind(dest)
    # Preserve session body; generate hashes for the actual new bridge and all14 other inputs.
    session=base['gamePreflightContract'];assert bind(session['sessionSource']['path'])==session['sessionSource']
    shutil.copyfile(session['sessionSource']['path'],out/'session.cpp');shutil.copyfile(session['profile']['path'],out/'launch_profile.h')
    inputs=[]
    for row in session['inputs']:
        path=Path(package['outputDirectory'])/'package'/row['path'].removeprefix('/app0/')
        if row['path'].endswith('/ps4-real-minecraft-launch.jar'):path=bridge
        actual=bind(path)
        if path!=bridge:assert {k:actual[k]for k in ['bytes','sha256']}=={k:row[k]for k in ['bytes','sha256']}
        inputs.append({'path':row['path'],'bytes':actual['bytes'],'sha256':actual['sha256']})
    spec=importlib.util.spec_from_file_location('contract',ROOT/'scripts/alpha-input-contract.py');contract=importlib.util.module_from_spec(spec);spec.loader.exec_module(contract)
    (out/'minecraft_inputs.h').write_text(contract.render(inputs),encoding='utf8',newline='\n')
    c=list(next(c['command']for c in base['commands']if '-c'in c['command'] and Path(c['command'][c['command'].index('-c')+1]).name=='session.cpp'))
    c[1:1]=['-I',str(out),'-I',str(HERE/'auth')];old=base['objects']['session']['path'];c[c.index('-c')+1]=str(out/'session.cpp');c[c.index('-o')+1]=str(out/'session.o');run(c,'compile-current-preflight');replacements[old]=str(out/'session.o');objects['session']=bind(out/'session.o')
    for old,new in replacements.items():assert link.count(old)==1;link[link.index(old)]=new
    elf=out/'alilauncher-dev234.elf';link[link.index('-o')+1]=str(elf);link=[s for s in link if not s.startswith('--Map=')];link+=['--Map='+str(out/'link.map')];run(link,'link-dev234')
    assert inputs[13]['sha256'].encode()in elf.read_bytes();assert session['inputs'][13]['sha256'].encode()not in elf.read_bytes()
    result={'schema':1,'version':'2.34','buildId':identity,'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'sourceBranch':branch,'trackedSourceCleanAtBuild':True,
        'baseline':bind(baseline),'baselinePackage':bind(package_receipt),'rollback':bind(rollback_file),'executable':bind(elf),'observerJar':bind(bridge),
        'objects':objects,'commands':commands,'sources':sources+[bind(HERE/'auth/platform_session.h'),bind(HERE/'auth/session_slot.h')],'retainedLinkProviders':providers,'preflightInputs':inputs,'preflightHeader':bind(out/'minecraft_inputs.h'),
        'playable233Rollback':playable['package'],'playableRollbackReceipt':bind(a.playable_rollback_receipt),
        'configurationInputs':{name:bind(ROOT/name)for name in ['config/account-alilauncher-development.ini','config/auth-registration-policy.json','native/dev-v234/private-personal.ini']},
        'gameSessionBodyUnchanged':True,'dnsPolicyUnchanged':True,'accountDataPathsUnchanged':True,'oneJvmPerProcessUnchanged':True,
        'privatePersonalAuthentication':True,'privatePersonalMemoryOnly':False,'clientScopedEncryptedStorage':True,'prismPermissionVerified':False,'distributionPermitted':False,'privateDevelopmentOnly':True,'independentlyReproducible':False,'publicRedistributionReady':False,'physicalPs4Tested':False,'checks':bind(a.checks)}
    (out/'build.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n');print('BUILD_RECEIPT',out/'build.json')
if __name__=='__main__':main()
