"""AliLauncher by AliHashemYT. Unique2.38 FTP, full readback and progress."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game237/deliver.py'
text=source.read_text(encoding='utf8').replace("replace('dev235','dev237').replace('2.35','2.37')","replace('dev235','dev238').replace('2.35','2.38')")
exec(compile(text,str(source)+'-derived238','exec'))
