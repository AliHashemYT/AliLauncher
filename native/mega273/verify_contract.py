"""AliLauncher by AliHashemYT. 2.73: run the 2.62 70-input check of game263.bin against the 2.73 package, with
the 2.72 game263 receipt (that program did not change),
writing 2.73 receipts (the 2.62 ones stay as they are)."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'mega262/verify_contract.py'
text=source.read_text(encoding='utf8')
for a,b in (('minecraft263-extracted-contract262.json','minecraft263-extracted-contract273.json'),
            ('minecraft263-contract262-reference.json','minecraft263-contract273-reference.json'),('game-contract262','game-contract273'),
            ('artifacts/minecraft263-game262.json','artifacts/minecraft263-game272.json')):
    assert text.count(a)==1,a;text=text.replace(a,b)
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
