"""AliLauncher by AliHashemYT. Read-only build-matched evidence collection."""
import subprocess,sys
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/collect.py'
text=source.read_text(encoding='utf8').replace('dev235','dev245').replace('minecraft263-game-build-v1.json','minecraft263-game-build-v245.json').replace('minecraft263-game-console','minecraft263-game245-console')
# Process-time run counters wrap; scan bounded trace files, then fetch only
# the ancillary files whose header actually matches this build.
assert text.count('reverse=True)[:8]')==1
text=text.replace('reverse=True)[:8]','reverse=True)')
exec(compile(text,str(source)+'-derived245','exec'))
if __name__=='__main__':
    subprocess.run([sys.executable,Path(__file__).resolve().parents[1]/'game240/collect_parents.py','minecraft263-game245-console-collection-v1.json'],check=True)
    subprocess.run([sys.executable,Path(__file__).resolve().parents[1]/'game241/collect_native_abort.py','245'],check=True)
