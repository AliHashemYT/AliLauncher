#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Fail closed before an alpha tag/release. Evidence must belong to the SAME package,
source and dependency lock. Host checks cannot satisfy physical-console gates.
"""
from pathlib import Path
import argparse, hashlib, json, re, subprocess, sys

REQUIRED={
 'clean_clone_runtime_build':'pc-clean-clone',
 'redistribution_and_corresponding_source':'license-review',
 'registration_permission_and_minecraft_access':'authorization-review',
 'fresh_launch_branding_navigation':'physical-ps4-fresh',
 'new_account_login_entitlement':'physical-ps4-fresh',
 'refresh_cold_restart_signout_revocation':'physical-ps4-fresh',
 'official_download_resume_repair':'physical-ps4-fresh',
 'vanilla_189_world_controls_audio_save_reload':'physical-ps4-fresh',
 'vanilla_1201_world_controls_audio_save_reload':'physical-ps4-fresh',
 'fabric_optimized_isolation':'physical-ps4-fresh',
 'profiles_restart_persistence':'physical-ps4-fresh',
 'save_quit_return_launcher':'physical-ps4-fresh',
 'offline_corruption_auth_failure_recovery':'physical-ps4-fresh',
 'upgrade_preserves_existing_user_data':'physical-ps4-upgrade',
}

def sha(path):
    with path.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

def validate(candidate,base):
    errors=[]
    if candidate.get('schema')!=1:errors.append('Unsupported candidate schema')
    commit=candidate.get('sourceCommit','');package=candidate.get('package',{});lock=candidate.get('dependencyLockSha256','')
    if not re.fullmatch('[0-9a-f]{40}',commit):errors.append('Exact source commit required')
    if not re.fullmatch('[0-9a-f]{64}',package.get('sha256','')) or not isinstance(package.get('bytes'),int) or package['bytes']<=0:errors.append('Exact PKG checksum/size required')
    if not re.fullmatch('[0-9a-f]{64}',lock):errors.append('Exact dependency-lock checksum required')
    fresh=candidate.get('freshConsole',{})
    if not all(fresh.get(k) is True for k in ['separatePhysicalTesterConsole','noPriorAliLauncherData','noReusedGameCache','testerOwnLegitimateAccount']):errors.append('Fresh tester hardware/account/cache conditions not established')
    if fresh.get('firmware')!='11.00' or fresh.get('model')!='base-ps4':errors.append('Target console/firmware not verified')
    tests=candidate.get('tests',{})
    for name,scope in REQUIRED.items():
        row=tests.get(name,{})
        if row.get('result')!='passed' or row.get('scope')!=scope:errors.append(name+': requires '+scope+' pass');continue
        if row.get('sourceCommit')!=commit or row.get('packageSha256')!=package.get('sha256') or row.get('dependencyLockSha256')!=lock:
            errors.append(name+': evidence belongs to another candidate');continue
        evidence=row.get('evidence',{})
        path=evidence.get('path','')
        if not isinstance(path,str) or not path or Path(path).is_absolute() or '\\' in path or ':' in path or any(p in ['..','.',''] for p in path.split('/')):
            errors.append(name+': safe relative evidence file required');continue
        file=base/path
        if any(p.is_symlink() for p in [file,*file.parents]) or not file.is_file() or sha(file)!=evidence.get('sha256'):errors.append(name+': evidence missing or checksum differs')
    return errors

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--pkg',type=Path);p.add_argument('--lock',type=Path,default=Path(__file__).resolve().parents[1]/'release/dependencies.lock.json')
    p.add_argument('--source-root',type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args()
    candidate=json.loads(a.candidate.read_text(encoding='utf8'));errors=validate(candidate,a.candidate.parent.resolve())
    if a.pkg is None:errors.append('Actual candidate PKG required for release validation')
    if a.pkg and (a.pkg.is_symlink() or not a.pkg.is_file() or sha(a.pkg)!=candidate.get('package',{}).get('sha256') or a.pkg.stat().st_size!=candidate.get('package',{}).get('bytes')):errors.append('Candidate PKG does not match')
    if a.lock and (a.lock.is_symlink() or not a.lock.is_file() or sha(a.lock)!=candidate.get('dependencyLockSha256')):errors.append('Dependency lock does not match')
    try:
        head=subprocess.run(['git','rev-parse','HEAD'],cwd=a.source_root,check=True,capture_output=True,text=True).stdout.strip()
        dirty=subprocess.run(['git','status','--porcelain'],cwd=a.source_root,check=True,capture_output=True,text=True).stdout
        if head!=candidate.get('sourceCommit') or dirty:errors.append('Source checkout must be clean and match the exact candidate commit')
    except (OSError,subprocess.SubprocessError):errors.append('Source commit could not be verified')
    print(json.dumps({'releaseAllowed':not errors,'blockers':errors,'note':'Evidence binding does not independently attest the truth of a physical test; reviewer approval remains required.'},indent=2))
    return 2 if errors else 0
if __name__=='__main__':sys.exit(main())
