"""AliLauncher by AliHashemYT. Use proven full-file FTP readback, no overwrite."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(ROOT/'native/launcher-v251'))
source=ROOT/'native/launcher-v251/deliver.py';text=source.read_text(encoding='utf8').replace('dev251','dev266').replace('2.51','2.66').replace('Mega-Dev-2.66.pkg','2.66.pkg')
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
