"""Use the bounded collector with strict measured C1/code-cache validation."""
from pathlib import Path
from evidence import compiled_method_verified
text=Path(__file__).with_name('collect.py').read_text(encoding='utf-8')
start=text.index(' compiled=bool(');end=text.index('\n result=',start)
text=text[:start]+' compiled=compiled_method_verified(cache,actual,timing)'+text[end:]
exec(compile(text,str(__file__),'exec'))
