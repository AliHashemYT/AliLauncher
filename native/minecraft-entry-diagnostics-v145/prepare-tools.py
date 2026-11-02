"""Create new1.45 tools by exact version changes; leave all completed tools intact."""
from pathlib import Path
import ast, hashlib, json
ROOT=Path(__file__).resolve().parents[2]
OLD=ROOT/'native/gpu/window-delivery-v144';NEW=ROOT/'native/gpu/window-delivery-v145'
FIELDS=('entryProbeReference','entrySessionReference','entrySessionSource','entrySessionObject','entryPayloads','entryClient','entryClientTarget','entryExpectedChecks','entryHeapMiB','entryPreviousSession','entryPatch')

def put(path,text):
    if path.exists():
        assert path.read_text()==text,str(path)
        return
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)

def identity(text):return text.replace('1.44','1.45').replace('v144','v145')
def once(text,old,new):assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)

def main():
    # These files contain version-qualified parsers and binary checks, not target code.
    for folder in ('native/gpu/audio-v144','native/gpu/elf-fast-v144'):
        for path in (ROOT/folder).glob('*.py'):
            put(ROOT/folder.replace('v144','v145')/path.name,identity(path.read_text()))
    package=identity((OLD/'package-v2.py').read_text()).replace('package-v2.py','package.py').replace('gpu-java-package-1.45-v2','gpu-java-package-1.45')
    node=next(n for n in ast.parse(package).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MINECRAFT_FIELDS' for t in n.targets))
    old=ast.get_source_segment(package,node);package=once(package,old,old+'+ '+repr(FIELDS))
    package=once(package,"        files.update(self.session['zipfsPayloads'])","        files.update(self.session['zipfsPayloads'])\n        require(set(self.session['entryPayloads'])=={'runtime/ps4-minecraft-entry-probe.jar'} and not set(files)&set(self.session['entryPayloads']),'Entry payload overlap')\n        files.update(self.session['entryPayloads'])")
    package=once(package,"'runtimeFileCount':52","'runtimeFileCount':58")
    package=once(package,"for folder in ('native/nio-realpath-v1'","for folder in ('native/minecraft-entry-probe-v1','native/minecraft-entry-diagnostics-v145','native/nio-realpath-v1'")
    put(NEW/'package.py',package)
    # Identity replacements must never corrupt source commit/hash literals.
    digests=lambda s:sorted({n.value for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(n.value) in (40,64) and all(c in '0123456789abcdef' for c in n.value)})
    assert digests(package)==digests((OLD/'package-v2.py').read_text())
    stage=identity((OLD/'stage-realpath-v2.py').read_text()).replace('package-v2.py','package.py').replace('gpu-java-package-1.45-v2.json','gpu-java-package-1.45.json').replace('schema-reference-1.45-v2.json','schema-reference-1.45.json').replace('stb_gates_realpath_v2.py','entry_gates.py')
    stage=once(stage,"    runtime_targets.update(report['zipfsPayloads'])","    runtime_targets.update(report['zipfsPayloads'])\n    require(set(report['entryPayloads'])=={'runtime/ps4-minecraft-entry-probe.jar'} and not runtime_targets&set(report['entryPayloads']),'Entry payload set/overlap')\n    runtime_targets.update(report['entryPayloads'])")
    stage=once(stage,'len(runtime_targets)==57','len(runtime_targets)==58')
    stage=stage.replace('fifty-seven Java runtime','fifty-eight Java runtime')
    put(NEW/'stage.py',stage)
    put(NEW/'freeze_inputs.py',identity((OLD/'freeze_inputs.py').read_text()))
    put(NEW/'test-freeze.py',identity((OLD/'test-freeze.py').read_text()))
    record=identity((OLD/'record.py').read_text())
    record=once(record,"    zipfs = value.pop('javaZipfs', None)","    entry = value.pop('javaMinecraftEntry', None)\n    zipfs = value.pop('javaZipfs', None)")
    record=once(record,"    result['javaZipfs'] = management_summary(zipfs)","    result['javaZipfs'] = management_summary(zipfs)\n    result['javaMinecraftEntry'] = management_summary(entry)")
    record=once(record,'    validate_zipfs_success(row,operations)','    validate_zipfs_success(row,operations)\n    validate_entry_success(row,operations)')
    # Bind the extra metadata as well as all historical metadata in delivery().
    anchor="'realpathRuntimeBuild','realpathPreviousSession','realpathPatch','managementImageBuild'"
    record=once(record,anchor,"'realpathRuntimeBuild','realpathPreviousSession','realpathPatch',"+','.join(repr(k) for k in FIELDS)+",'managementImageBuild'")
    anchor="if __name__ == '__main__':"
    extra='''
def validate_entry_success(row,operations):
    value=management_summary(row['javaMinecraftEntry'])
    require(value['code']==0 and value['result']==8 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','Minecraft entry/rejection probe did not complete')
    names=['Java ZIPFS local frame end','Java MINECRAFT ENTRY local frame begin','Java MINECRAFT ENTRY invoke','Java MINECRAFT ENTRY returned','Java MINECRAFT ENTRY local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,x in enumerate(operations) if x.get('javaStage')==name]
        require(len(found)==1,'Missing/repeated Minecraft entry stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Minecraft entry stages reordered')
'''
    record=once(record,anchor,extra+'\n'+anchor);put(NEW/'record.py',record)
    schema=identity((OLD/'schema-reference-v2.py').read_text()).replace('schema-reference-1.45-v2.json','schema-reference-1.45.json')
    anchor='    inputs=[r.binding(p) for p in [__file__'
    assert schema.count(anchor)==1
    block='''    entry_path=ROOT/'artifacts/minecraft-entry-session-reference-v1.json';entry=json.loads(entry_path.read_text());ev=entry['cases'][0]['result']['javaMinecraftEntry']
    entry_events=[dict(javaStage=n) for n in ['Java ZIPFS local frame end','Java MINECRAFT ENTRY local frame begin','Java MINECRAFT ENTRY invoke','Java MINECRAFT ENTRY returned','Java MINECRAFT ENTRY local frame end','Zero DestroyJavaVM begin']]
    r.validate_entry_success({'javaMinecraftEntry':ev},entry_events)
    entry_start=checks
    for key in ev:
        reject(lambda key=key:r.validate_entry_success({'javaMinecraftEntry':{k:v for k,v in ev.items() if k!=key}},entry_events))
    for key in ('code','result'):
        for bad in (False,None,'8',2**31,-1):reject(lambda key=key,bad=bad:r.validate_entry_success({'javaMinecraftEntry':{**ev,key:bad}},entry_events))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for bad in (False,None,1,'true'):reject(lambda key=key,bad=bad:r.validate_entry_success({'javaMinecraftEntry':{**ev,key:bad}},entry_events))
    for bad in ('java.lang.UnsatisfiedLinkError',None,'secret marker',128*'x'):
        reject(lambda bad=bad:r.validate_entry_success({'javaMinecraftEntry':{**ev,'exceptionType':bad}},entry_events))
    for i in range(len(entry_events)):
        reject(lambda i=i:r.validate_entry_success({'javaMinecraftEntry':ev},entry_events[:i]+entry_events[i+1:]))
        reject(lambda i=i:r.validate_entry_success({'javaMinecraftEntry':ev},entry_events[:i]+[entry_events[i]]+entry_events[i:]))
    reject(lambda:r.validate_entry_success({'javaMinecraftEntry':ev},list(reversed(entry_events))))
    entry_negative=checks-entry_start
'''
    schema=schema.replace(anchor,block+anchor)
    schema=once(schema,'xml_path,selector_path,tcp_path,options_path,audio_format_path,zipfs_path]]','xml_path,selector_path,tcp_path,options_path,audio_format_path,zipfs_path,entry_path]]')
    schema=once(schema,'zipfsNegativeChecks=zipfs_negative)','zipfsNegativeChecks=zipfs_negative,entryNegativeChecks=entry_negative)')
    put(NEW/'schema-reference.py',schema)
    compiled=identity((ROOT/'native/gpu/stb-runtime-v144/test-session-link-v4.py').read_text()).replace('package-v2.py','package.py').replace('reference-1.45-v4','reference-1.45')
    compiled=once(compiled,"'ps4java_gpu_java_audio_format','ps4java_gpu_java_zipfs']","'ps4java_gpu_java_audio_format','ps4java_gpu_java_zipfs','ps4java_gpu_java_minecraft_entry']")
    put(ROOT/'native/gpu/stb-runtime-v145/test-session-link.py',compiled)
    proof=dict(schema=1,status='created_new_entry_probe_tools_with_unchanged_digest_literals',previousPackage=str(OLD/'package-v2.py'),selectedPackage=str(NEW/'package.py'),digestLiteralSetUnchanged=True,digestLiterals=digests(package),sourceCommit='4393b4c31a406bdf46aea1c092c1828846a5b962')
    target=ROOT/'artifacts/minecraft-entry-recipe-preflight-v145.json';assert not target.exists();target.write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(dict(status=proof['status'])))
if __name__=='__main__':main()
