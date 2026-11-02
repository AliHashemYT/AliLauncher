"""Actual public-ABI WSI guard with supplied mapped ranges and typed failures."""
import json
from pathlib import Path
HERE=Path(__file__).parent
source=(HERE/'test-dispatch.py').read_text()
source=source.replace("('dispatch_trace.c','dispatch_reference.c','test-dispatch.py')","('wsi_guard.c','wsi_guard_reference.c','wsi_layout.h','test-wsi-guard.py','test-dispatch.py')")
source=source.replace("HERE/'dispatch_trace.c'","HERE/'wsi_guard.c'").replace("HERE/'dispatch_reference.c'","HERE/'wsi_guard_reference.c'")
source=source.replace('gpu-window-dispatch-reference-1.15','gpu-window-wsi-guard-reference-1.15')
source=source.replace('dispatch-reference.exe','wsi-guard-reference.exe')
source=source.replace('Actual observer C source forwarding arguments, output pointers and successful/failing supplied return values unchanged. No console rendering or presentation proof.','Actual read-only guard C source with the target-derived public Mesa layout. Null/unmapped/overflow/non-executable callbacks, query failure and damaged output canaries are rejected. PC ranges are supplied; no actual console memory or rendering proof.')
exec(compile(source,str(HERE/'test-wsi-guard.py')+'::shared-reference-driver','exec'))
