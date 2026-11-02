"""Keep the prior failed macro-check attempt; copy compile flags before editing."""
from pathlib import Path
text=Path(__file__).with_name('build.py').read_text(encoding='utf-8')
old="  obj=out/name;cmd[1:1]="
new="  obj=out/name;cmd=list(cmd);cmd[1:1]="
assert text.count(old)==1;text=text.replace(old,new)
exec(compile(text,str(__file__),'exec'))
