"""Bounded collector for final 1.67/v8 evidence; never runs on import."""
from pathlib import Path
import importlib.util

_here=Path(__file__).parent
_spec=importlib.util.spec_from_file_location('c1_167_final_evidence',_here/'evidence-v2.py')
_module=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_module)
evaluate_bundle=_module.evaluate_bundle
strict_json_loads=_module.strict_json_loads
_text=(_here/'collect.py').read_text(encoding='utf-8')
_import='from evidence import evaluate_bundle,strict_json_loads\n'
assert _text.count(_import)==1
_text=_text.replace(_import,'')
assert _text.count('c1-standalone-delivery-1.67-v1.json')==1
_text=_text.replace('c1-standalone-delivery-1.67-v1.json','c1-standalone-delivery-1.67-v2.json')
assert _text.count("with_name('evidence.py')")==1
_text=_text.replace("with_name('evidence.py')","with_name('evidence-v2.py')")
exec(compile(_text,str(__file__),'exec'))
