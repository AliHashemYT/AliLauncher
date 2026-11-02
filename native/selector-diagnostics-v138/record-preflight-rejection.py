"""Preserve the metadata-only outdated call-list rejection; never a PS4 result."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    p=ROOT/'artifacts/selector-stage-preflight-rejection-v138.json';assert not p.exists()
    old=ROOT/'native/gpu/window-delivery-v138/stb_gates_xml_v2.py';new=ROOT/'native/gpu/window-delivery-v138/stb_gates_selector_v3.py'
    before=old.read_text();after=new.read_text();assert after.replace("'ps4java_gpu_java_xml','ps4java_gpu_java_selector','DestroyJavaVM'","'ps4java_gpu_java_xml','DestroyJavaVM'").replace('Compiled Minecraft/NIO/XML/selector session path not established','Compiled Minecraft/NIO/XML session path not established')==before
    report=dict(schema=1,status='metadata_preflight_rejected_outdated_expected_call_list',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        reason='Compiled Minecraft/NIO/XML session path not established',packageReport=binding(ROOT/'artifacts/gpu-java-package-1.38.json'),
        oldPreflight=binding(ROOT/'native/selector-diagnostics-v138/preflight-metadata.py'),oldStage=binding(ROOT/'native/gpu/window-delivery-v138/stage-xml-v3.py'),
        oldGate=binding(old),correctedGate=binding(new),correctedStage=binding(ROOT/'native/gpu/window-delivery-v138/stage-selector-v4.py'),
        source=binding(__file__),binaryRebuilt=False,packageChanged=False,fullRecordedClosureVerified=False,consoleTested=False,nativePlay=False,
        scope='Actual local metadata-only preflight failed on its inherited8-session expected list, while the compiled9-session proof correctly includes the selector. Separate new gate/stage revisions accept the exact intended list; original failed sources and package remain immutable. Fresh full staging required.')
    p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=str(p))))
if __name__=='__main__':main()
