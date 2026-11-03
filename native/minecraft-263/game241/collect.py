"""AliLauncher by AliHashemYT. Game logs, referenced parents and native aborts."""
import subprocess,sys
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/collect.py'
text=source.read_text(encoding='utf8').replace('dev235','dev241').replace('minecraft263-game-build-v1.json','minecraft263-game-build-v241.json').replace('minecraft263-game-console','minecraft263-game241-console')
exec(compile(text,str(source)+'-derived241','exec'))
if __name__=='__main__':
    subprocess.run([sys.executable,Path(__file__).resolve().parents[1]/'game240/collect_parents.py','minecraft263-game241-console-collection-v1.json'],check=True)
    subprocess.run([sys.executable,Path(__file__).with_name('collect_native_abort.py'),'241'],check=True)
