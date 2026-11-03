"""AliLauncher by AliHashemYT. Unique FTP upload and complete SHA256 readback."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game237/deliver.py'
text=source.read_text(encoding='utf8').replace("replace('dev235','dev237').replace('2.35','2.37')","replace('dev235','dev240').replace('2.35','2.40')")
exec(compile(text,str(source)+'-derived240','exec'))
