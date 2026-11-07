"""AliLauncher by AliHashemYT. Fetch only exact pinned redistributable inputs."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2]
LOCK=Path(__file__).with_name('runtime-artifacts.lock.json')

def xz_jar():
    row=json.loads(LOCK.read_text())['decoder']
    dest=ROOT/'.deps/runtime-installer251/xz-1.12.jar';dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():
        # Windows HTTPS uses its system certificate store. Never disable trust
        # validation to compensate for a Python certificate-store difference.
        quote=lambda v:"'"+str(v).replace("'","''")+"'"
        temporary=dest.with_suffix('.part')
        if temporary.exists():raise RuntimeError('Incomplete decoder fetch; inspect '+str(temporary))
        command='$ProgressPreference="SilentlyContinue"; Invoke-WebRequest -Uri '+quote(row['url'])+' -OutFile '+quote(temporary)
        subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',command],check=True,capture_output=True)
        if temporary.stat().st_size!=row['bytes'] or hashlib.sha256(temporary.read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('XZ decoder integrity mismatch; rejected')
        temporary.rename(dest)
    assert dest.stat().st_size==row['bytes'] and hashlib.sha256(dest.read_bytes()).hexdigest()==row['sha256']
    return dest

if __name__=='__main__':print(xz_jar())
