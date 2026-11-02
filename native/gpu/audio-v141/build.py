"""Binding helper for1.41 linked-binary checks. Compiler: native/audio-format-diagnostics-v141/build-session-v2.py."""
from pathlib import Path
import hashlib
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
