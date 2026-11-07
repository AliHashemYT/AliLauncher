"""AliLauncher by AliHashemYT: preserve upstream JCE policy, never bypass TLS.

Adds the actual pinned OpenJDK25 configuration omitted from the sparse image.
No security classes, provider settings or trust managers are patched.
"""
from pathlib import Path
import hashlib, shutil

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'.deps/openjdk25-freebsd'
RELATIVE=('README.txt','limited/default_local.policy','limited/default_US_export.policy',
          'limited/exempt_local.policy','unlimited/default_local.policy','unlimited/default_US_export.policy')

def digest(p):
    p=Path(p)
    with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def install(image):
    origin=SOURCE/'src/java.base/share/conf/security/policy'
    target=Path(image)/'conf/security/policy';rows=[]
    for name in RELATIVE:
        src=origin/name;dest=target/name
        if not src.is_file() or src.is_symlink():raise ValueError('Missing pinned upstream JCE policy: '+name)
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and digest(dest)!=digest(src):raise ValueError('Conflicting policy file; existing image preserved')
        if not dest.exists():shutil.copyfile(src,dest)
        assert dest.read_bytes()==src.read_bytes()
        rows.append(dict(relative='conf/security/policy/'+name,source=str(src),path=str(dest),bytes=dest.stat().st_size,sha256=digest(dest)))
    return rows
