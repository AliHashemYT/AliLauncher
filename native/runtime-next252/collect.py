"""AliLauncher by AliHashemYT. Preserve251 USB plus new252 C2 run evidence."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'native/launcher-v251'))
source=ROOT/'native/launcher-v251/collect.py';text=source.read_text(encoding='utf8')
text=text.replace('alilauncher-dev251','alilauncher-dev252').replace('c2-251-','c2-252-')
# The exact251 frontend/USB bridge is retained in this isolated-runtime repair.
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
