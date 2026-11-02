from pathlib import Path
HERE=Path(__file__).parent;SOURCE=HERE.parent/'hotspot-c1-validation-v1'
for name in ['C1Validation.java','session.cpp','status.cpp']:
 target=HERE/name;assert not target.exists();text=(SOURCE/name).read_text(encoding='utf-8')
 if name=='status.cpp':
  old='  nmethod* code=method->code();';assert text.count(old)==1
  text=text.replace(old,'  CompiledMethod* installed=method->code();\n  nmethod* code=installed && installed->is_nmethod() ? installed->as_nmethod() : nullptr;')
 target.write_text(text,encoding='utf-8',newline='\n')
