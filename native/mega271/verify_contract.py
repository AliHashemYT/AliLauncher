"""AliLauncher by AliHashemYT. 2.71: run the 2.62 70-input check of game263.bin against the 2.71 package, with
the 2.71 game263 receipt (it has the new Java image),
writing 2.71 receipts (the 2.62 ones stay as they are)."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'mega262/verify_contract.py'
text=source.read_text(encoding='utf8')
for a,b in (('minecraft263-extracted-contract262.json','minecraft263-extracted-contract271.json'),
            ('minecraft263-contract262-reference.json','minecraft263-contract271-reference.json'),('game-contract262','game-contract271'),
            ('artifacts/minecraft263-game262.json','artifacts/minecraft263-game271.json')):
    assert text.count(a)==1,a;text=text.replace(a,b)
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
