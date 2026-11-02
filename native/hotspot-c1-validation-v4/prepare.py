from pathlib import Path
HERE=Path(__file__).parent;SOURCE=HERE.parent/'hotspot-c1-validation-v3'
for name in ['C1Validation.java','session.cpp','status.cpp']:
 target=HERE/name;assert not target.exists();text=(SOURCE/name).read_text(encoding='utf-8')
 if name=='status.cpp':text=text.replace('#include "oops/method.hpp"','#include "oops/method.inline.hpp"')
 target.write_text(text,encoding='utf-8',newline='\n')
