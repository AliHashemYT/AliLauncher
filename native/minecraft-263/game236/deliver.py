"""AliLauncher by AliHashemYT. Unique2.36 FTP upload and complete readback."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/deliver.py'
text=source.read_text(encoding='utf8').replace('dev235','dev236').replace('2.35','2.36')
exec(compile(text,str(source)+'-derived236','exec'))
