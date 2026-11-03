"""AliLauncher by AliHashemYT. Build correlation plus referenced parent recovery."""
import runpy,subprocess,sys
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/collect.py'
text=source.read_text(encoding='utf8').replace('dev235','dev240').replace('minecraft263-game-build-v1.json','minecraft263-game-build-v240.json').replace('minecraft263-game-console','minecraft263-game240-console')
exec(compile(text,str(source)+'-derived240','exec'))
if __name__=='__main__':subprocess.run([sys.executable,Path(__file__).with_name('collect_parents.py'),'minecraft263-game240-console-collection-v1.json'],check=True)
