"""AliLauncher by AliHashemYT. 2.66: run the unchanged 2.62 70-input game263 contract against the 2.66 package,
writing 2.66 receipts (the 2.62 ones stay as they are)."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'mega262/verify_contract.py'
text=source.read_text(encoding='utf8')
for a,b in (('minecraft263-extracted-contract262.json','minecraft263-extracted-contract266.json'),
            ('minecraft263-contract262-reference.json','minecraft263-contract266-reference.json'),('game-contract262','game-contract266')):
    assert text.count(a)==1,a;text=text.replace(a,b)
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
