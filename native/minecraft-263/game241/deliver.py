"""AliLauncher by AliHashemYT. Unique FTP transfer and complete readback."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game237/deliver.py'
text=source.read_text(encoding='utf8').replace("replace('dev235','dev237').replace('2.35','2.37')","replace('dev235','dev241').replace('2.35','2.41')")
exec(compile(text,str(source)+'-derived241','exec'))
