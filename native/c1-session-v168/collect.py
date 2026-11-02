"""Bounded 1.68 collector; the final-v8 suite requirements are unchanged."""
from pathlib import Path
from evidence import evaluate_bundle,strict_json_loads
_prior=Path(__file__).resolve().parents[1]/'c1-session-v167/collect.py'
_text=_prior.read_text(encoding='utf-8')
_import='from evidence import evaluate_bundle,strict_json_loads\n';assert _text.count(_import)==1
_text=_text.replace(_import,'').replace('1.67','1.68').replace('v167','v168')
assert 'c1-standalone-delivery-1.68-v1.json' in _text
exec(compile(_text,str(__file__),'exec'))
