"""AliLauncher by AliHashemYT. One FTP session; unique upload/full readback."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game237/deliver.py'
text=source.read_text(encoding='utf8').replace("replace('dev235','dev237').replace('2.35','2.37')","replace('dev235','dev245').replace('2.35','2.45')")
exec(compile(text,str(source)+'-derived245','exec'))
