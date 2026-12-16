"""AliLauncher by AliHashemYT. Use proven full-file FTP readback, no overwrite."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(ROOT/'native/launcher-v251'))
source=ROOT/'native/launcher-v251/deliver.py';text=source.read_text(encoding='utf8').replace('dev251','dev276').replace('2.51','2.76').replace('Mega-Dev-2.76.pkg','2.76.pkg').replace("'192.168.1.29'","'192.168.1.38'")
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
