"""Fork the checked1.17 packaging/receipt workflow, with explicit Java window gates."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
assert not (ROOT/'artifacts/gpu-window-delivery-1.18.json').exists()
target=ROOT/'native/gpu/window-delivery-v118';target.mkdir(exist_ok=True)
def replace(text,old,new):
    assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)
for name in ('package.py','stage.py','record.py','README.md'):
    text=(ROOT/'native/gpu/window-delivery-v117'/name).read_text().replace('1.17','1.18').replace('v117','v118')
    # Only the private main/bootstrap/fault/JNI session changes. Real native GLFW
    # backend, native window, WSI observers and their PC proofs remain frozen117.
    text=text.replace('native/gpu/glfw-v118','native/gpu/glfw-v117').replace('gpu-glfw-v118-','gpu-glfw-v117-').replace('native/gpu/window-v118','native/gpu/window-v117')
    if name=='package.py':
        text=text.replace("session['staticBindings']==4050","session['staticBindings']==4054").replace('staticBindings=4050','staticBindings=4054').replace("'staticBindings':4050","'staticBindings':4054")
        text=replace(text,"require(session['preservedJvmArchive']==runtime['hotspotArchive'],'Frozen JVM archive changed')", "actual,actual_row=self.read_report('openjdk-zero-glfw-candidate.json')\n        require(actual['staticBindings']==4054 and session['actualGlfwRuntimeBuild']==actual_row and session['preservedJvmArchive']==actual['hotspotArchive'],'Actual GLFW JVM binding changed')")
        text=text.replace("command.count(runtime['hotspotArchive']['path'])==1","command.count(actual['hotspotArchive']['path'])==1")
        text=text.replace("table=Path(runtime['tableSource']['path']).read_text()","table=Path(actual['tableSource']['path']).read_text()")
        text=text.replace('len(jni_names)==len(set(jni_names))==4050','len(jni_names)==len(set(jni_names))==4054')
        text=text.replace("self.bind(runtime['tableSource']['path'],runtime['tableSource']['sha256'])","self.bind(actual['tableSource']['path'],actual['tableSource']['sha256'])")
        text=replace(text,"require(files['runtime/ps4-java-opengl-probe.jar']['bytes']==6409", "files.update({'runtime/lwjgl-orbis-glfw-3.3.1.jar':self.session['javaGlfwJar'],'runtime/ps4-java-gpu-window.jar':self.session['javaWindowJar']})\n        require(files['runtime/ps4-java-opengl-probe.jar']['bytes']==6409")
        text=text.replace("frozen=FROZEN/'package'/target","frozen=Path(expected['path']) if target in ('runtime/lwjgl-orbis-glfw-3.3.1.jar','runtime/ps4-java-gpu-window.jar') else FROZEN/'package'/target")
        text=text.replace("'runtimeFileCount':7","'runtimeFileCount':9").replace('actual4050-entry','actual4054-entry')
        text=replace(text,"self.stage_runtime()", "self.stage_runtime()\n        self.report.update(javaWindowCandidate=True,javaWindowExpectedResult=511,javaWindowExpectedFlips=5,actualGlfwRuntimeBuild=self.session['actualGlfwRuntimeBuild'])\n        for source in sorted((ROOT/'native/gpu/java-window-v118').iterdir()):\n            if source.is_file():self.stage_copy(source,'sources/java-window-1.18/'+source.name)")
        text=replace(text,"'javaSourceOverlayArchive':self.report['javaSourceOverlayArchive']", "'javaWindowCandidate':True,'javaWindowExpectedResult':511,'javaWindowExpectedFlips':5,'actualGlfwRuntimeBuild':self.session['actualGlfwRuntimeBuild'],\n            'javaSourceOverlayArchive':self.report['javaSourceOverlayArchive']")
        text=text.replace('the new native window test is separate from the Java offscreen session.', 'After the native baseline and Java offscreen session, genuine Java GLFW creates a second GPU window, draws four guarded shader patterns, waits for five actual flips and releases it. This new Java window candidate remains unverified until console evidence is retrieved.')
    if name=='stage.py':
        text=text.replace('==4050','==4054').replace("'staticBindings':4050","'staticBindings':4054")
        text=replace(text,"'runtime/lwjgl-opengl-3.3.1.jar','runtime/ps4-java-opengl-probe.jar'}", "'runtime/lwjgl-opengl-3.3.1.jar','runtime/ps4-java-opengl-probe.jar','runtime/lwjgl-orbis-glfw-3.3.1.jar','runtime/ps4-java-gpu-window.jar'}")
        text=text.replace('Exact seven Java runtime','Exact nine Java runtime')
        for name117 in ('gpu-window-video-reference','gpu-window-layout','gpu-video-service-reference'):
            text=text.replace(name117+'-1.18.json',name117+'-1.17.json')
        # Native fault signal code is identical apart from the bound version.
        text=text.replace('gpu-window-fault-reference-1.18.json','gpu-window-fault-reference-1.17.json')
        text=replace(text,'    return schema\n', '''    observer_path=ROOT/'artifacts/gpu-java-window-observer-reference-1.18.json'
    observer=read(observer_path)
    require(observer['status']=='passed_actual_java_window_observer_reference' and observer['checks']>=75 and observer['consoleTested'] is False and binding(ROOT/'native/gpu/java-window-v118/java_window.cpp') in observer['inputs'], 'Missing actual JNI window evidence guard reference')
    for row in [binding(observer_path),*observer['inputs']]:
        require(binding(row['path'])==row,'Changed JNI window observer reference')
        rows[Path(row['path']).resolve()]=row
    return schema
''')
        text=replace(text,'    expected.update(nativeGlfwWindowCandidate=True,initialWindowClearFlips=1,expectedVideoFlips=5)', '    expected.update(nativeGlfwWindowCandidate=True,initialWindowClearFlips=1,expectedVideoFlips=5,javaWindowCandidate=True,javaWindowExpectedResult=511,javaWindowExpectedFlips=5)')
    if name=='record.py':
        text=replace(text,"OPS=OPS|{'window-glfw-error','glfw-initial-window-flip-acknowledged'}", "OPS=OPS|{'window-glfw-error','glfw-initial-window-flip-acknowledged','java-glfw-window-invoke','java-glfw-window-phase','java-glfw-window-returned'}")
        text=replace(text,'    identity(row, expected)\n    require(type(row.get(\'workerJoined\'))', "    identity(row, expected)\n    java_window_summary(row)\n    require(type(row.get('workerJoined'))")
        # The frozen native schema must never receive the new extension.
        text=text.replace("old.pop('javaGpu', None)","old.pop('javaGpu', None)\n    old.pop('javaWindow', None)")
        # A second real window adds another five flips; first-window gates remain.
        text=replace(text,"for x in operations)==5 and\n                sum(x.get('operation')==name", "for x in operations)==10 and\n                sum(x.get('operation')==name")
        text=replace(text,"    native.validate_success(old, [r for r in operations if 'operation' in r])", "    native.validate_success(old, [r for r in operations if 'operation' in r])\n    validate_java_window_success(row,operations)")
        text=text.replace("javaGlfwWindowHandoffVerified=False", "javaGlfwWindowHandoffVerified=passed")
        text=text.replace("'javaGlfwWindowHandoffVerified':False", "'javaGlfwWindowHandoffVerified':passed")
        extra='''
JW_BOOLS={'registered','returned','localFramePushed','localFramePopped'}
JW_INTS={'code','phase','result','frames','submitted','acknowledged','opened','closed','handle','errors','lastPending'}
def java_window_summary(row):
    if not row.get('workerJoined'):
        require('javaWindow' not in row,'Unjoined Java window claim');return
    w=row.get('javaWindow');require(type(w) is dict and set(w)==JW_BOOLS|JW_INTS|{'pixels'},'Java window fields')
    for k in JW_BOOLS:require(type(w[k]) is bool,'Java window boolean '+k)
    for k in JW_INTS:require(native.number(w[k]),'Java window integer '+k)
    require(type(w['pixels']) is list and len(w['pixels'])==4 and all(type(f) is list and len(f)==16 and all(native.number(c,0,255) for c in f) for f in w['pixels']),'Java window pixel dimensions')
def java_window_verified(w):
    return (all(w[k] is True for k in JW_BOOLS) and w['code']==w['errors']==w['lastPending']==0 and w['phase']==6 and w['result']==511 and w['frames']==4 and w['submitted']==w['acknowledged']==5 and w['opened']==w['closed'] and w['opened'] in (1,2) and w['handle']==-1 and w['pixels']==[[c for p in frame for c in p] for frame in WINDOW_PATTERNS])
def validate_java_window_success(row,operations):
    java_window_summary(row);require(java_window_verified(row['javaWindow']),'Java GLFW window did not complete')
    starts=[i for i,x in enumerate(operations) if x.get('operation')=='java-glfw-window-invoke']
    ends=[i for i,x in enumerate(operations) if x.get('operation')=='java-glfw-window-returned']
    require(len(starts)==len(ends)==1 and starts[0]<ends[0] and operations[starts[0]]['code']==operations[ends[0]]['code']==0 and operations[ends[0]]['stage']==6,'Java GLFW lifecycle')
    start,end=starts[0],ends[0];region=operations[start:end+1]
    phases=[x for x in region if x.get('operation')=='java-glfw-window-phase']
    require([x['stage'] for x in phases]==list(range(7)) and all(x['code']==0 for x in phases),'Java GLFW phase sequence')
    require(sum(x.get('operation')=='java-glfw-window-phase' for x in operations)==7,'Java GLFW phase outside invocation')
    destroy=next(i for i,x in enumerate(operations) if x.get('javaStage')=='Zero DestroyJavaVM begin')
    native_end=next(i for i,x in enumerate(operations) if x.get('operation')=='window-probe-returned')
    require(native_end<start<end<destroy,'Java GLFW ownership order')
    for name in ('window-video-submit','window-video-acknowledged'):
        require(sum(x.get('operation')==name and x.get('code')==0 for x in region)==5,'Java GLFW five actual flips')
    require(sum(x.get('operation')=='window-video-open' and x.get('code',-1)>=0 for x in region)==row['javaWindow']['opened'] and sum(x.get('operation')=='window-video-close' and x.get('code')==0 for x in region)==row['javaWindow']['closed'],'Java GLFW real open/close')
    points=[next(i for i,x in enumerate(region) if x.get('operation')=='java-glfw-window-phase' and x.get('stage')==phase) for phase in range(1,6)]
    for a,b in zip(points,points[1:]):
        for name in ('after-sceGnmFlushGarlic','after-sceGnmSubmitCommandBuffers','window-video-submit','window-video-acknowledged'):
            require(any(x.get('operation')==name and x.get('code')==0 for x in region[a:b]),'Java GLFW frame native evidence '+name)

'''
        text=replace(text,'def summary(data, expected):',extra+'def summary(data, expected):')
    (target/name).write_text(text)
# ELF inspections still examine the same real dispatch/startup functions in the new ELF.
for name in ('test-startup-link.py','test-dispatch-link.py'):
    text=(ROOT/'native/gpu/window-v117'/name).read_text().replace('1.17','1.18')
    (HERE/name).write_text(text)
print('Prepared separate1.18 delivery workflow; no source or console evidence from1.17 changed.')
