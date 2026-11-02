"""Scaffold new1.40 tools while preserving the completed1.39 implementation."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
FIELDS="'optionsRuntimeBuild','optionsProbeBuild','optionsSessionReference','optionsSessionSource','optionsSessionObject','optionsPayloads','optionsExpectedChecks','optionsPreviousSession','optionsPatch'"
def edit(p,a,b,count=1):
 text=p.read_text();assert text.count(a)==count,(str(p),a,text.count(a));p.write_text(text.replace(a,b))
def main():
 for name in ('window-delivery','audio','elf-fast','stb-runtime'):
  src=ROOT/('native/gpu/'+name+'-v139');dst=ROOT/('native/gpu/'+name+'-v140');assert not dst.exists();dst.mkdir()
  for p in src.iterdir():
   if p.is_file():
    if p.suffix in ('.py','.md'):(dst/p.name).write_text(p.read_text().replace('1.39','1.40').replace('v139','v140'))
    else:shutil.copyfile(p,dst/p.name)
 folder=ROOT/'native/gpu/window-delivery-v140'
 (folder/'stage-tcp-v5.py').rename(folder/'stage-options-v6.py')
 (folder/'stb_gates_tcp_v4.py').rename(folder/'stb_gates_options_v5.py')
 for p in (folder/'package.py',folder/'stage-options-v6.py',folder/'stb_gates_options_v5.py',ROOT/'native/gpu/stb-runtime-v140/test-session-link-v3.py'):
  p.write_text(p.read_text().replace('4415','4417').replace('8830','8834'))
 edit(folder/'package.py',"actual['baselineBindingsPreserved']==4398","actual['baselineBindingsPreserved']==4415")
 edit(ROOT/'native/gpu/stb-runtime-v140/test-session-link-v3.py',"runtime['baselineBindingsPreserved'] == 4398","runtime['baselineBindingsPreserved'] == 4415")
 for p in (folder/'package.py',folder/'record.py'):edit(p,"'tcpPreviousSession','tcpPatch'","'tcpPreviousSession','tcpPatch',"+FIELDS)
 edit(folder/'package.py',"('native/nio-tcp-v1'","('native/nio-socket-options-v1','native/nio-options-probe-v1','native/options-diagnostics-v140','native/nio-tcp-v1'")
 edit(ROOT/'native/gpu/audio-v140/build.py','native/tcp-diagnostics-v140/build-session.py','native/options-diagnostics-v140/build-session.py')
 edit(folder/'package.py',"        files.update(self.session['tcpPayloads'])","        files.update(self.session['tcpPayloads'])\n        require(set(self.session['optionsPayloads'])=={'runtime/ps4-options-runtime-probe.jar'} and not set(files)&set(self.session['optionsPayloads']),'Option payload overlap/count')\n        files.update(self.session['optionsPayloads'])")
 edit(folder/'package.py',"Target TCP remains unverified until a separate hardware receipt passes.","The preserved TCP fixture passed separately in1.39. This revision adds41 option/validation/cleanup assertions on unconnected IPv4 sockets. Target options remain unverified until a separate hardware receipt passes.")
 stage=folder/'stage-options-v6.py'
 edit(stage,"    runtime_targets.update(report['tcpPayloads'])","    runtime_targets.update(report['tcpPayloads'])\n    require(set(report['optionsPayloads'])=={'runtime/ps4-options-runtime-probe.jar'} and not runtime_targets&set(report['optionsPayloads']),'Option payload set/overlap')\n    runtime_targets.update(report['optionsPayloads'])")
 edit(stage,'len(runtime_targets)==54','len(runtime_targets)==55')
 edit(stage,'Exact fifty-four Java runtime payloads required','Exact fifty-five Java runtime payloads required')
 edit(stage,'stb_gates_tcp_v4.py','stb_gates_options_v5.py')
 gates=folder/'stb_gates_options_v5.py';edit(gates,"session['tcpRuntimeBuild']","session['optionsRuntimeBuild']")
 edit(gates,'native/tcp-diagnostics-v140/delivery-gate.py','native/options-diagnostics-v140/delivery-gate.py')
 edit(gates,"'ps4java_gpu_java_tcp','DestroyJavaVM'","'ps4java_gpu_java_tcp','ps4java_gpu_java_options','DestroyJavaVM'")
 edit(ROOT/'native/gpu/stb-runtime-v140/test-session-link-v3.py',"'ps4java_gpu_java_selector', 'ps4java_gpu_java_tcp']","'ps4java_gpu_java_selector', 'ps4java_gpu_java_tcp', 'ps4java_gpu_java_options']")
 for p in (folder/'freeze_inputs.py',folder/'test-freeze.py'):p.write_text(p.read_text().replace('1.38','1.39'))
 record=folder/'record.py'
 edit(record,"    validate_tcp_success(row,operations)","    validate_tcp_success(row,operations)\n    validate_options_success(row,operations)")
 edit(record,"    tcp = value.pop('javaTcp', None)","    options = value.pop('javaOptions', None)\n    tcp = value.pop('javaTcp', None)")
 edit(record,"    result['javaTcp'] = management_summary(tcp)","    result['javaTcp'] = management_summary(tcp)\n    result['javaOptions'] = management_summary(options)")
 edit(record,"    old.pop('javaTcp',None)","    old.pop('javaOptions',None)\n    old.pop('javaTcp',None)")
 text=record.read_text();anchor="if __name__ == '__main__':\n    raise SystemExit(main())";assert text.count(anchor)==1
 extra="""
def validate_options_success(row,operations):
    value=management_summary(row['javaOptions'])
    require(value['code']==0 and value['result']==41 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','Socket options did not complete')
    names=['Java TCP local frame end','Java OPTIONS local frame begin','Java OPTIONS invoke','Java OPTIONS returned','Java OPTIONS local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate option stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'Option execution order')

"""
 record.write_text(text.replace(anchor,'')+extra+anchor+'\n')
 schema=folder/'schema-reference.py';text=schema.read_text()
 anchor="    inputs=[r.binding(p) for p in [__file__,HERE/'record.py',prior,raw,target_errno,xml_path,selector_path,tcp_path]]+[old['validator'],*old['inputs']]";assert text.count(anchor)==1
 extra="""
    options_path=ROOT/'artifacts/nio-options-java-session-reference-v2.json';options=json.loads(options_path.read_text());ov=options['cases'][0]['result']['javaOptions']
    assert options['expectedChecks']==41 and ov['code']==0 and ov['result']==41
    option_start=checks
    option_events=[dict(javaStage=n) for n in ['Java TCP local frame end','Java OPTIONS local frame begin','Java OPTIONS invoke','Java OPTIONS returned','Java OPTIONS local frame end','Zero DestroyJavaVM begin']]
    for key in ov:
        reject(lambda key=key:r.validate_options_success({'javaOptions':{k:v for k,v in ov.items() if k!=key}},option_events))
    for key in ('code','result'):
        for bad in (False,None,'41',2**31,-1):reject(lambda key=key,bad=bad:r.validate_options_success({'javaOptions':{**ov,key:bad}},option_events))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for bad in (False,None,1,'true'):reject(lambda key=key,bad=bad:r.validate_options_success({'javaOptions':{**ov,key:bad}},option_events))
    for bad in ('java.lang.UnsatisfiedLinkError',None,'secret marker',128*'x'):
        reject(lambda bad=bad:r.validate_options_success({'javaOptions':{**ov,'exceptionType':bad}},option_events))
    for i in range(len(option_events)):
        reject(lambda i=i:r.validate_options_success({'javaOptions':ov},option_events[:i]+option_events[i+1:]))
        reject(lambda i=i:r.validate_options_success({'javaOptions':ov},option_events[:i]+[option_events[i]]+option_events[i:]))
    reject(lambda:r.validate_options_success({'javaOptions':ov},list(reversed(option_events))))
    option_negative=checks-option_start
"""
 text=text.replace(anchor,extra+anchor.replace('tcp_path]','tcp_path,options_path]')).replace('selector_negative-tcp_negative','selector_negative-tcp_negative-option_negative').replace('tcpNegativeChecks=tcp_negative)','tcpNegativeChecks=tcp_negative,optionNegativeChecks=option_negative)')
 schema.write_text(text)
 link=ROOT/'native/options-link-checks-v140';assert not link.exists();link.mkdir()
 text=(ROOT/'native/tcp-link-checks-v139/test-verifier-link.py').read_text().replace('1.39','1.40').replace('v139','v140').replace("session['staticBindings']==4415","session['staticBindings']==4417")
 (link/'test-verifier-link.py').write_text(text)
 print('Isolated1.40 tools created; exact option source gate still required.')
if __name__=='__main__':main()
