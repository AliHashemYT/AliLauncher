"""Scaffold isolated1.37 tools; preserve all completed1.36 sources."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
def edit(p,a,b,count=1):
    s=p.read_text();assert s.count(a)==count,(str(p),a,s.count(a));p.write_text(s.replace(a,b))
def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        src=ROOT/('native/gpu/'+name+'-v136');dst=ROOT/('native/gpu/'+name+'-v137');assert not dst.exists();dst.mkdir()
        for p in src.iterdir():
            if p.is_file():
                if p.suffix in ('.py','.md'):(dst/p.name).write_text(p.read_text().replace('1.36','1.37').replace('v136','v137'))
                else:shutil.copyfile(p,dst/p.name)
    folder=ROOT/'native/gpu/window-delivery-v137'
    for p in [folder/'package.py',folder/'stage-xml-v3.py',ROOT/'native/gpu/stb-runtime-v137/test-session-link-v3.py']:
        s=p.read_text().replace('4371','4378').replace('8742','8756');p.write_text(s)
    edit(folder/'package.py',"actual['baselineBindingsPreserved']==4347","actual['baselineBindingsPreserved']==4371")
    edit(ROOT/'native/gpu/stb-runtime-v137/test-session-link-v3.py',"runtime['baselineBindingsPreserved'] == 4347","runtime['baselineBindingsPreserved'] == 4371")
    fields="'inetRuntimeBuild','inetPreviousSession','inetPatch'"
    for p in (folder/'package.py',folder/'record.py'):
        edit(p,"'xmlPreviousSession','xmlPatch'","'xmlPreviousSession','xmlPatch',"+fields)
    edit(folder/'package.py',"('native/xml-image-v1'","('native/inet-address-v1','native/inet-diagnostics-v137','native/xml-image-v1'")
    edit(ROOT/'native/gpu/audio-v137/build.py','native/xml-diagnostics-v137/build-session.py','native/inet-diagnostics-v137/build-session.py')
    stage=folder/'stage-xml-v3.py'
    edit(stage,"'libSceKeyboard.prx','libSceMouse.prx'}","'libSceKeyboard.prx','libSceMouse.prx','libSceNet.prx'}")
    edit(stage,"len(imports['libraries'])==10","len(imports['libraries'])==11")
    gates=folder/'stb_gates_xml_v2.py'
    edit(gates,"linked['actualJniMappingsVerified']==4371 and linked['actualJniPointerRelocationsVerified']==8742","linked['actualJniMappingsVerified']==4378 and linked['actualJniPointerRelocationsVerified']==8756")
    edit(gates,"actual['tableSource']==new_io['tableSource'] and actual['tableObject']==new_io['tableObject']","actual['tableSource']==inet['tableSource'] and actual['tableObject']==inet['tableObject']")
    edit(gates,"    actual=json.loads(Path(session['actualGlfwRuntimeBuild']['path']).read_text())","    inet=json.loads(Path(session['inetRuntimeBuild']['path']).read_text())\n    actual=json.loads(Path(session['actualGlfwRuntimeBuild']['path']).read_text())")
    edit(gates,"actual['staticBindings']==4371","actual['staticBindings']==4378")
    edit(gates,"link.count(new_io['tableObject']['path'])==1","link.count(inet['tableObject']['path'])==1 and new_io['tableObject']['path'] not in link")
    edit(gates,'native/xml-diagnostics-v137/delivery-gate.py','native/inet-diagnostics-v137/delivery-gate.py')
    link=ROOT/'native/inet-link-checks-v137';link.mkdir()
    s=(ROOT/'native/xml-link-checks-v136/test-verifier-link.py').read_text().replace('1.36','1.37').replace('v136','v137').replace("session['staticBindings']==4371","session['staticBindings']==4378")
    (link/'test-verifier-link.py').write_text(s)
    print('Isolated1.37 tools created; gate still required before delivery.')
if __name__=='__main__':main()
