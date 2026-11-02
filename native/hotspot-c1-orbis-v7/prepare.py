"""Extract real upstream stack/map-sync implementations with notices intact."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
source=ROOT/'build/openjdk-ps4/overlays/os_bsd_zero.cpp'
text=source.read_text(encoding='utf-8');notice=text[:text.index('#if !defined')]
start=text.index('static void current_stack_region(');end=text.index('/////////////////////////////////////////////////////////////////////////////',start)
body=text[start:end]
upstream=(ROOT/'.deps/openjdk17-bsd/src/hotspot/os/bsd/os_bsd.cpp').read_text(encoding='utf-8')
start=upstream.index('bool os::supports_map_sync()');end=upstream.index('\n}',start)+2
target=HERE/'stack-and-map.cpp';assert not target.exists()
target.write_text(notice+'\n#include "precompiled.hpp"\n#include "runtime/os.hpp"\n#include <pthread.h>\n#include <pthread_np.h>\n'+body+'\n'+upstream[start:end]+'\n',encoding='utf-8',newline='\n')
print(target)
