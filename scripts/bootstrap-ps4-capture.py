"""Install the pinned FFmpeg build without silently adopting a newer asset."""
import hashlib
from pathlib import Path
import urllib.request
import zipfile

root = Path(__file__).resolve().parents[1]
name = 'ffmpeg-master-latest-win64-gpl-shared.zip'
expected = '827fa1f6bb504763bb2ee7a4f1975325c6ef1db06a72c7cd3742f15aa89b1915'
archive = root / '.deps/downloads' / name
archive.parent.mkdir(parents=True, exist_ok=True)
if not archive.exists():
    with urllib.request.urlopen('https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/' + name,
                                timeout=30) as response:
        archive.write_bytes(response.read())
if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
    raise ValueError('Pinned FFmpeg archive differs. Restore the verified cached archive; do not adopt latest silently.')
target = root / '.deps/ffmpeg-capture'
with zipfile.ZipFile(archive) as package:
    for member in package.infolist():
        path = (target / member.filename).resolve()
        if not path.is_relative_to(target.resolve()):
            raise ValueError('FFmpeg archive path escape')
    package.extractall(target)
print('Verified FFmpeg capture dependency installed')
