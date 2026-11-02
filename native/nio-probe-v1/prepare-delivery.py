"""Create isolated1.34 packaging/receiver tools; never edit completed revisions."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
FIELDS="'nioRuntimeBuild','nioJavaReference','nioSessionReference','nioSessionSource','nioSessionObject','nioPayloads','nioProbeJar','nioExpectedMask','nioExpectedCounts'"
def edit(path,old,new,count=1):
    text=path.read_text()
    if old not in text and new in text:return
    assert text.count(old)==count,(str(path),old,text.count(old))
    path.write_text(text.replace(old,new),encoding='utf-8')
def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        src=ROOT/('native/gpu/'+name+'-v133');dst=ROOT/('native/gpu/'+name+'-v134')
        if dst.exists():continue
        dst.mkdir()
        for p in src.iterdir():
            if p.is_file():
                target=dst/p.name
                if p.suffix in ('.py','.md'):target.write_text(p.read_text().replace('1.33','1.34').replace('v133','v134'),encoding='utf-8')
                else:shutil.copyfile(p,target)
    here=ROOT/'native/gpu/window-delivery-v134'
    for name in ('freeze_inputs.py','test-freeze.py'):edit(here/name,'1.32','1.33',3)
    edit(ROOT/'native/gpu/audio-v134/build.py','native/tzdb-integration-v134/build-session.py','native/nio-probe-v1/build-session.py')
    p=here/'package.py'
    edit(p,"'timezonePropertyOverrideAdded')","'timezonePropertyOverrideAdded',"+FIELDS+")")
    text=p.read_text().replace('==4347','==4371').replace('staticBindings=4347','staticBindings=4371').replace("'staticBindings':4347","'staticBindings':4371")
    text=text.replace("actual['baselineBindingsPreserved']==4273","actual['baselineBindingsPreserved']==4347")
    text=text.replace("'runtimeFileCount':47","'runtimeFileCount':51").replace('actual4347-entry','actual4371-entry')
    text=text.replace("('native/tzdb-v1'","('native/nio-fs-v1','native/nio-stream-v1','native/nio-probe-v1','native/runtime-data-audit-v1','native/tzdb-v1'")
    p.write_text(text,encoding='utf-8')
    anchor="        files.update(self.session['timezonePayloads'])"
    edit(p,anchor,anchor+"\n        require(len(self.session['nioPayloads'])==4 and not set(files)&set(self.session['nioPayloads']),'NIO payload overlap/count')\n        files.update(self.session['nioPayloads'])")
    p=here/'stage.py'
    anchor="    runtime_targets.update(report['timezonePayloads'])"
    edit(p,anchor,anchor+"\n    require(len(report['nioPayloads'])==4 and not runtime_targets&set(report['nioPayloads']),'NIO runtime payload overlap/count')\n    runtime_targets.update(report['nioPayloads'])")
    text=p.read_text().replace('len(runtime_targets)==47','len(runtime_targets)==51').replace('Exact forty-seven','Exact fifty-one');p.write_text(text,encoding='utf-8')
    p=here/'record.py'
    edit(p,"'timezonePropertyOverrideAdded','managementImageBuild'","'timezonePropertyOverrideAdded',"+FIELDS+",'managementImageBuild'")
    edit(p,'    validate_support_success(row,operations)','    validate_support_success(row,operations)\n    validate_nio_success(row,operations)')
    edit(p,"    old.pop('minecraftSupport',None)","    old.pop('minecraftSupport',None)\n    old.pop('nioFilesystem',None)")
    edit(p,"    support = support_summary(value.pop('minecraftSupport', None))","    support = support_summary(value.pop('minecraftSupport', None))\n    nio = nio_summary(value.pop('nioFilesystem', None))")
    edit(p,"    result['minecraftSupport'] = support","    result['minecraftSupport'] = support\n    result['nioFilesystem'] = nio")
    edit(p,"'minecraftSupportVerified':passed","'nioFilesystemVerified':passed,'fixedVectorCryptoVerified':passed,'secureEntropyVerified':False,'minecraftSupportVerified':passed")
    text=p.read_text();anchor="if __name__ == '__main__':"
    extra='''def nio_summary(value):
    keys={'code','mask','directoryChecks','streamChecks','cryptoChecks','invoked','returned','localFramePushed','localFramePopped','exceptionType','failureTypes'}
    require(type(value) is dict and set(value)==keys,'NIO result fields')
    require(all(native.number(value[k]) for k in ('code','mask','directoryChecks','streamChecks','cryptoChecks')),'NIO integer types')
    require(all(type(value[k]) is bool for k in ('invoked','returned','localFramePushed','localFramePopped')),'NIO JNI boolean types')
    def typename(s):return type(s) is str and len(s)<128 and all(c.isascii() and (c.isalnum() or c in '.$_') for c in s)
    require(typename(value['exceptionType']),'NIO exception type')
    require(type(value['failureTypes']) is list and len(value['failureTypes'])==3 and all(typename(s) for s in value['failureTypes']),'NIO failure types')
    return value

def validate_nio_success(row,operations):
    value=nio_summary(row['nioFilesystem'])
    require(value['code']==0 and value['mask']==7 and (value['directoryChecks'],value['streamChecks'],value['cryptoChecks'])==(7,20,8) and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='' and value['failureTypes']==['','',''],'NIO filesystem/crypto did not complete')
    stages=['Java NIO filesystem local frame begin','Java NIO filesystem invoke','Java NIO filesystem returned','Java NIO filesystem local frame end']
    positions=[]
    for name in stages:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate NIO stage: '+name);positions.append(found[0])
    audio=[i for i,event in enumerate(operations) if event.get('operation')=='java-audio-returned']
    destroy=[i for i,event in enumerate(operations) if event.get('javaStage')=='Zero DestroyJavaVM begin']
    require(len(audio)==len(destroy)==1 and audio[0]<positions[0] and positions==sorted(positions) and positions[-1]<destroy[0],'NIO execution order')

'''
    if 'def nio_summary(' not in text:text=text.replace(anchor,extra+anchor);p.write_text(text,encoding='utf-8')
    p=here/'schema-reference.py'
    edit(p,"    v['minecraftSupport']=dict(code=0,result=63,checks=35,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*6)","    v['minecraftSupport']=dict(code=0,result=63,checks=35,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*6)\n    v['nioFilesystem']=dict(code=0,mask=7,directoryChecks=7,streamChecks=20,cryptoChecks=8,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*3)")
    p=here/'stb_gates.py';text=p.read_text()
    text=text.replace("report['runtimeLayout']['runtimeFileCount']==47","report['runtimeLayout']['runtimeFileCount']==51")
    text=text.replace("linked['actualJniMappingsVerified']==4347 and linked['actualJniPointerRelocationsVerified']==8694","linked['actualJniMappingsVerified']==4371 and linked['actualJniPointerRelocationsVerified']==8742")
    text=text.replace("actual['staticBindings']==4347 and actual['addedNioBindings']==names","actual['staticBindings']==4371 and actual['addedNioBindings']==names")
    text=text.replace("and not session['vmOrJavaProbeChanged'] and not session['timezonePropertyOverrideAdded']","and session['vmOrJavaProbeChanged'] and not session['timezonePropertyOverrideAdded']")
    start=text.index("    verify(session['sourcePatch']);patches=")
    end=text.index("    for index,legal in enumerate(timezone['legalFiles']):",start)
    text=text[:start]+'''    # The immutable1.33 receipt retains the exact timezone-only source diff.
    # This revision adds explicit NIO hooks; verify their separate strict gate.
    verify(session['baselineSession'])
    previous=json.loads(Path(session['baselineSession']['path']).read_text())
    require(previous['appVersion']=='1.33','NIO preservation baseline differs')
    for key in ('activeJvmArchive','runtimeImage','supportReference','supportSessionReference','supportSource','supportObject','supportProbeJar','supportPayloads','minecraftPayloads','minecraftSessionObject','timezoneData'):
        require(session[key]==previous[key],'NIO extension changed accepted VM/image/Java fixtures: '+key)
    import importlib.util
    path=ROOT/'native/nio-probe-v1/delivery-gate.py';verify(binding(path))
    spec=importlib.util.spec_from_file_location('nio134_delivery_gate',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(report,embedded,session,verify,require,payload_manifest)
'''+text[end:];p.write_text(text,encoding='utf-8')
    p=ROOT/'native/gpu/stb-runtime-v134/test-session-link-v2.py';text=p.read_text().replace('== 4347','== 4371').replace('4347 *','4371 *').replace(': 4347',': 4371').replace(': 8694',': 8742')
    text=text.replace("'ps4java_gpu_java_audio']","'ps4java_gpu_java_audio', 'ps4java_gpu_java_nio_filesystem']")
    p.write_text(text,encoding='utf-8')
    print('Created isolated GPU1.34 delivery tools; no package built or uploaded.')
if __name__=='__main__':main()
