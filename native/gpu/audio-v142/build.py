"""Binding helper for1.42 linked-binary checks. Compiler: native/zipfs-diagnostics-v142/build-session.py."""
from pathlib import Path
import hashlib
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
