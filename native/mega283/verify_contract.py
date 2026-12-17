"""AliLauncher by AliHashemYT. 2.83: run the 2.62 70-input check of game263.bin against the 2.83 package, with
the 2.81 game263 receipt (the same program),
writing 2.83 receipts (the 2.62 ones stay as they are)."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'mega262/verify_contract.py'
text=source.read_text(encoding='utf8')
for a,b in (('minecraft263-extracted-contract262.json','minecraft263-extracted-contract283.json'),
            ('minecraft263-contract262-reference.json','minecraft263-contract283-reference.json'),('G:/OrbisCraft-Builds/game-contract262','D:/PS4-Java-Builds/packages/game-contract283'),
            ('artifacts/minecraft263-game262.json','artifacts/minecraft263-game281.json')):
    assert text.count(a)==1,a;text=text.replace(a,b)
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
