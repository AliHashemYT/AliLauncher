"""AliLauncher by AliHashemYT. 2.67: run the 2.62 client/JDK dependency gate against the 2.67 package, writing
2.67 receipts (the 2.62 ones stay as they are)."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'mega262/verify_menu_deps.py'
text=source.read_text(encoding='utf8')
assert text.count('menu-deps262')==2;text=text.replace('menu-deps262','menu-deps268')
exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
