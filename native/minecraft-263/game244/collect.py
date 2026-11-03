"""AliLauncher by AliHashemYT. Read-only build-matched evidence collection."""
import subprocess,sys
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/collect.py'
text=source.read_text(encoding='utf8').replace('dev235','dev244').replace('minecraft263-game-build-v1.json','minecraft263-game-build-v244.json').replace('minecraft263-game-console','minecraft263-game244-console')
exec(compile(text,str(source)+'-derived243','exec'))
if __name__=='__main__':
    subprocess.run([sys.executable,Path(__file__).resolve().parents[1]/'game240/collect_parents.py','minecraft263-game244-console-collection-v1.json'],check=True)
    subprocess.run([sys.executable,Path(__file__).resolve().parents[1]/'game241/collect_native_abort.py','243'],check=True)
