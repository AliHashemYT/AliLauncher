"""Use unchanged final-v8 semantic/lifecycle rules for the new 1.68 identity."""
from pathlib import Path
import ast
_prior=Path(__file__).resolve().parents[1]/'c1-session-v167'
_text=(_prior/'evidence.py').read_text(encoding='utf-8').replace("'1.67'","'1.68'")
_wrapper=ast.parse((_prior/'evidence-v2.py').read_text(encoding='utf-8'))
_extra=next(ast.literal_eval(n.value) for n in _wrapper.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_extra' for t in n.targets))
_marker='    compiled=header_ok and not errors\n';assert _text.count(_marker)==1
exec(compile(_text.replace(_marker,_extra+_marker),str(_prior/'evidence.py'),'exec'))
