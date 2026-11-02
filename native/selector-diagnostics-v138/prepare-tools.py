"""Scaffold separate1.38 tools; completed historical sources remain immutable."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
FIELDS="'selectorRuntimeBuild','selectorProbeBuild','selectorWakeupReference','selectorSessionReference','selectorSessionSource','selectorSessionObject','selectorPayloads','selectorExpectedChecks','selectorPreviousSession','selectorPatch'"
def edit(p,a,b,count=1):
    text=p.read_text();assert text.count(a)==count,(str(p),a,text.count(a));p.write_text(text.replace(a,b))
def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        src=ROOT/('native/gpu/'+name+'-v137');dst=ROOT/('native/gpu/'+name+'-v138');assert not dst.exists();dst.mkdir()
        for p in src.iterdir():
            if p.is_file():
                if p.suffix in ('.py','.md'):(dst/p.name).write_text(p.read_text().replace('1.37','1.38').replace('v137','v138'))
                else:shutil.copyfile(p,dst/p.name)
    folder=ROOT/'native/gpu/window-delivery-v138'
    for p in (folder/'package.py',folder/'stage-xml-v3.py',ROOT/'native/gpu/stb-runtime-v138/test-session-link-v3.py'):
        text=p.read_text().replace('4378','4398').replace('8756','8796');p.write_text(text)
    edit(folder/'package.py',"actual['baselineBindingsPreserved']==4371","actual['baselineBindingsPreserved']==4378")
    edit(ROOT/'native/gpu/stb-runtime-v138/test-session-link-v3.py',"runtime['baselineBindingsPreserved'] == 4371","runtime['baselineBindingsPreserved'] == 4378")
    for p in (folder/'package.py',folder/'record.py'):
        edit(p,"'inetPreviousSession','inetPatch'","'inetPreviousSession','inetPatch',"+FIELDS)
    edit(folder/'package.py',"('native/inet-address-v1'","('native/nio-selector-v1','native/nio-selector-probe-v2','native/selector-diagnostics-v138','native/inet-address-v1'")
    edit(ROOT/'native/gpu/audio-v138/build.py','native/inet-diagnostics-v138/build-session.py','native/selector-diagnostics-v138/build-session.py')
    edit(folder/'package.py',"        files.update(self.session['xmlPayloads'])","        files.update(self.session['xmlPayloads'])\n        require(set(self.session['selectorPayloads'])=={'runtime/ps4-selector-runtime-probe.jar'} and not set(files)&set(self.session['selectorPayloads']),'Selector payload overlap/count')\n        files.update(self.session['selectorPayloads'])")
    stage=folder/'stage-xml-v3.py'
    edit(stage,"    runtime_targets.update(report['xmlPayloads'])","    runtime_targets.update(report['xmlPayloads'])\n    require(set(report['selectorPayloads'])=={'runtime/ps4-selector-runtime-probe.jar'} and not runtime_targets&set(report['selectorPayloads']),'Selector payload set/overlap')\n    runtime_targets.update(report['selectorPayloads'])")
    edit(stage,'len(runtime_targets)==52','len(runtime_targets)==53')
    edit(stage,'Exact fifty-two Java runtime payloads required','Exact fifty-three Java runtime payloads required')
    gates=folder/'stb_gates_xml_v2.py'
    edit(gates,"linked['actualJniMappingsVerified']==4378 and linked['actualJniPointerRelocationsVerified']==8756","linked['actualJniMappingsVerified']==4398 and linked['actualJniPointerRelocationsVerified']==8796")
    edit(gates,"inet=json.loads(Path(session['inetRuntimeBuild']['path']).read_text())","inet=json.loads(Path(session['selectorRuntimeBuild']['path']).read_text())")
    edit(gates,"actual['staticBindings']==4378","actual['staticBindings']==4398")
    edit(gates,'native/inet-diagnostics-v138/delivery-gate.py','native/selector-diagnostics-v138/delivery-gate.py')
    edit(ROOT/'native/gpu/stb-runtime-v138/test-session-link-v3.py',"'ps4java_gpu_java_nio_filesystem', 'ps4java_gpu_java_xml']","'ps4java_gpu_java_nio_filesystem', 'ps4java_gpu_java_xml', 'ps4java_gpu_java_selector']")
    record=folder/'record.py'
    edit(record,"    validate_xml_success(row,operations)","    validate_xml_success(row,operations)\n    validate_selector_success(row,operations)")
    edit(record,"    xml = value.pop('javaXml', None)","    selector = value.pop('javaSelector', None)\n    xml = value.pop('javaXml', None)")
    edit(record,"    result['javaXml'] = management_summary(xml)","    result['javaXml'] = management_summary(xml)\n    result['javaSelector'] = management_summary(selector)")
    edit(record,"    old.pop('javaManagement',None)","    old.pop('javaSelector',None)\n    old.pop('javaManagement',None)")
    with record.open('a') as f:f.write('''

def validate_selector_success(row,operations):
    value=management_summary(row['javaSelector'])
    require(value['code']==0 and value['result']==40 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','BSD selector did not complete')
    names=['Java XML local frame end','Java selector local frame begin','Java selector invoke','Java selector returned','Java selector local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate selector stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'Selector execution order')
''')
    text=record.read_text();anchor="if __name__ == '__main__':\n    raise SystemExit(main())";assert text.count(anchor)==1
    record.write_text(text.replace(anchor,'')+'\n'+anchor+'\n')
    link=ROOT/'native/selector-link-checks-v138';link.mkdir()
    text=(ROOT/'native/inet-link-checks-v137/test-verifier-link.py').read_text().replace('1.37','1.38').replace('v137','v138').replace("session['staticBindings']==4378","session['staticBindings']==4398")
    (link/'test-verifier-link.py').write_text(text)
    print('Created isolated1.38 tools; selector gate and schema cases still required.')
if __name__=='__main__':main()

