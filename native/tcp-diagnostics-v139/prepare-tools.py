"""Create isolated TCP1.39 delivery tools without editing accepted revisions."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
FIELDS="'tcpRuntimeBuild','tcpProbeBuild','tcpSessionReference','tcpSessionSource','tcpSessionObject','tcpPayloads','tcpExpectedChecks','tcpPreviousSession','tcpPatch'"

def edit(p,a,b,count=1):
    text=p.read_text();assert text.count(a)==count,(str(p),a,text.count(a));p.write_text(text.replace(a,b))

def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        src=ROOT/('native/gpu/'+name+'-v138');dst=ROOT/('native/gpu/'+name+'-v139');assert not dst.exists();dst.mkdir()
        for p in src.iterdir():
            if p.is_file():
                if p.suffix in ('.py','.md'):(dst/p.name).write_text(p.read_text().replace('1.38','1.39').replace('v138','v139'))
                else:shutil.copyfile(p,dst/p.name)
    folder=ROOT/'native/gpu/window-delivery-v139'
    (folder/'stage-selector-v4.py').rename(folder/'stage-tcp-v5.py')
    (folder/'stb_gates_selector_v3.py').rename(folder/'stb_gates_tcp_v4.py')
    for p in (folder/'package.py',folder/'stage-tcp-v5.py',folder/'stb_gates_tcp_v4.py',ROOT/'native/gpu/stb-runtime-v139/test-session-link-v3.py'):
        text=p.read_text().replace('4398','4415').replace('8796','8830');p.write_text(text)
    edit(folder/'package.py',"actual['baselineBindingsPreserved']==4378","actual['baselineBindingsPreserved']==4398")
    edit(ROOT/'native/gpu/stb-runtime-v139/test-session-link-v3.py',"runtime['baselineBindingsPreserved'] == 4378","runtime['baselineBindingsPreserved'] == 4398")
    for p in (folder/'package.py',folder/'record.py'):
        edit(p,"'selectorPreviousSession','selectorPatch'","'selectorPreviousSession','selectorPatch',"+FIELDS)
    edit(folder/'package.py',"('native/nio-selector-v1'","('native/nio-tcp-v1','native/nio-tcp-probe-v1','native/tcp-diagnostics-v139','native/nio-selector-v1'")
    edit(ROOT/'native/gpu/audio-v139/build.py','native/selector-diagnostics-v139/build-session.py','native/tcp-diagnostics-v139/build-session.py')
    edit(folder/'package.py',"        files.update(self.session['selectorPayloads'])","        files.update(self.session['selectorPayloads'])\n        require(set(self.session['tcpPayloads'])=={'runtime/ps4-tcp-runtime-probe.jar'} and not set(files)&set(self.session['tcpPayloads']),'TCP payload overlap/count')\n        files.update(self.session['tcpPayloads'])")
    edit(folder/'package.py',"network/TLS and gameplay remain unverified.","external networking/TLS and gameplay remain unverified. This revision adds a separate32-check IPv4 loopback SocketChannel fixture after the preserved40-check BSD selector fixture. It exercises connection/accept, addresses, data transfer, scatter/gather, EOF and cleanup. Target TCP remains unverified until a separate hardware receipt passes.")
    stage=folder/'stage-tcp-v5.py'
    edit(stage,"    runtime_targets.update(report['selectorPayloads'])","    runtime_targets.update(report['selectorPayloads'])\n    require(set(report['tcpPayloads'])=={'runtime/ps4-tcp-runtime-probe.jar'} and not runtime_targets&set(report['tcpPayloads']),'TCP payload set/overlap')\n    runtime_targets.update(report['tcpPayloads'])")
    edit(stage,'len(runtime_targets)==53','len(runtime_targets)==54')
    edit(stage,'Exact fifty-three Java runtime payloads required','Exact fifty-four Java runtime payloads required')
    edit(stage,'stb_gates_selector_v3.py','stb_gates_tcp_v4.py')
    gates=folder/'stb_gates_tcp_v4.py'
    edit(gates,"session['selectorRuntimeBuild']","session['tcpRuntimeBuild']")
    edit(gates,'native/selector-diagnostics-v139/delivery-gate.py','native/tcp-diagnostics-v139/delivery-gate.py')
    edit(gates,"'ps4java_gpu_java_selector','DestroyJavaVM'","'ps4java_gpu_java_selector','ps4java_gpu_java_tcp','DestroyJavaVM'")
    edit(ROOT/'native/gpu/stb-runtime-v139/test-session-link-v3.py',"'ps4java_gpu_java_xml', 'ps4java_gpu_java_selector']","'ps4java_gpu_java_xml', 'ps4java_gpu_java_selector', 'ps4java_gpu_java_tcp']")
    for p in (folder/'freeze_inputs.py',folder/'test-freeze.py'):
        text=p.read_text().replace('1.34','1.38');p.write_text(text)
    record=folder/'record.py'
    edit(record,"    validate_selector_success(row,operations)","    validate_selector_success(row,operations)\n    validate_tcp_success(row,operations)")
    edit(record,"    selector = value.pop('javaSelector', None)","    tcp = value.pop('javaTcp', None)\n    selector = value.pop('javaSelector', None)")
    edit(record,"    result['javaSelector'] = management_summary(selector)","    result['javaSelector'] = management_summary(selector)\n    result['javaTcp'] = management_summary(tcp)")
    edit(record,"    old.pop('javaSelector',None)","    old.pop('javaTcp',None)\n    old.pop('javaSelector',None)")
    text=record.read_text();anchor="if __name__ == '__main__':\n    raise SystemExit(main())";assert text.count(anchor)==1
    text=text.replace(anchor,'')+'''

def validate_tcp_success(row,operations):
    value=management_summary(row['javaTcp'])
    require(value['code']==0 and value['result']==32 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','TCP fixture did not complete')
    names=['Java selector local frame end','Java TCP local frame begin','Java TCP invoke','Java TCP returned','Java TCP local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate TCP stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'TCP execution order')

'''+anchor+'\n'
    record.write_text(text)
    schema=folder/'schema-reference.py'
    text=schema.read_text()
    anchor="    inputs=[r.binding(p) for p in [__file__,HERE/'record.py',prior,raw,target_errno,xml_path,selector_path]]+[old['validator'],*old['inputs']]"
    assert text.count(anchor)==1
    block='''
    tcp_path=ROOT/'artifacts/nio-tcp-java-session-reference-v1.json';tcp=json.loads(tcp_path.read_text());tv=tcp['cases'][0]['result']['javaTcp']
    assert tcp['expectedChecks']==32 and tv['code']==0 and tv['result']==32
    tcp_start=checks
    tcp_events=[dict(javaStage=n) for n in ['Java selector local frame end','Java TCP local frame begin','Java TCP invoke','Java TCP returned','Java TCP local frame end','Zero DestroyJavaVM begin']]
    for key in tv:
        reject(lambda key=key:r.validate_tcp_success({'javaTcp':{k:v for k,v in tv.items() if k!=key}},tcp_events))
    for key in ('code','result'):
        for bad in (False,None,'32',2**31,-1):reject(lambda key=key,bad=bad:r.validate_tcp_success({'javaTcp':{**tv,key:bad}},tcp_events))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for bad in (False,None,1,'true'):reject(lambda key=key,bad=bad:r.validate_tcp_success({'javaTcp':{**tv,key:bad}},tcp_events))
    for bad in ('java.lang.UnsatisfiedLinkError',None,'secret marker',128*'x'):
        reject(lambda bad=bad:r.validate_tcp_success({'javaTcp':{**tv,'exceptionType':bad}},tcp_events))
    for i in range(len(tcp_events)):
        reject(lambda i=i:r.validate_tcp_success({'javaTcp':tv},tcp_events[:i]+tcp_events[i+1:]))
        reject(lambda i=i:r.validate_tcp_success({'javaTcp':tv},tcp_events[:i]+[tcp_events[i]]+tcp_events[i:]))
    reject(lambda:r.validate_tcp_success({'javaTcp':tv},list(reversed(tcp_events))))
    tcp_negative=checks-tcp_start
'''
    text=text.replace(anchor,block+anchor.replace('xml_path,selector_path','xml_path,selector_path,tcp_path'))
    text=text.replace("report.update(selectorNegativeChecks=selector_negative)","report.update(selectorNegativeChecks=selector_negative,tcpNegativeChecks=tcp_negative)")
    # Keep the historical subtotal named audio distinct from the two new subsets.
    text=text.replace('javaAudioNegativeChecks=checks-management_checks-xml_negative','javaAudioNegativeChecks=checks-management_checks-xml_negative-selector_negative-tcp_negative')
    schema.write_text(text)
    link=ROOT/'native/tcp-link-checks-v139';assert not link.exists();link.mkdir()
    text=(ROOT/'native/selector-link-checks-v138/test-verifier-link.py').read_text().replace('1.38','1.39').replace('v138','v139').replace("session['staticBindings']==4398","session['staticBindings']==4415")
    (link/'test-verifier-link.py').write_text(text)
    print('Created isolated1.39 tools; actual TCP preservation gate required separately.')
if __name__=='__main__':main()
