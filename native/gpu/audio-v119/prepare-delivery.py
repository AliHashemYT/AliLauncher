"""Fork1.18 delivery without changing its frozen files or console proofs."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
assert not (ROOT/'artifacts/gpu-window-delivery-1.19.json').exists()
target=ROOT/'native/gpu/window-delivery-v119';target.mkdir(exist_ok=True)
def one(text,old,new):assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)
for name in ['package.py','stage.py','record.py']:
    text=(ROOT/'native/gpu/window-delivery-v118'/name).read_text().replace('1.18','1.19').replace('v118','v119')
    text=text.replace('native/gpu/java-window-v119','native/gpu/java-window-v118')
    if name=='package.py':
        text=text.replace('4054','4057')
        text=one(text,"actual,actual_row=self.read_report('openjdk-zero-glfw-candidate.json')", "actual_row=self.bind(session['actualAudioRuntimeBuild']['path'],session['actualAudioRuntimeBuild']['sha256']);actual=json.loads(Path(actual_row['path']).read_text())")
        text=one(text,"files.update({'runtime/lwjgl-orbis-glfw-3.3.1.jar':self.session['javaGlfwJar'],'runtime/ps4-java-gpu-window.jar':self.session['javaWindowJar']})", "files.update({'runtime/lwjgl-orbis-glfw-3.3.1.jar':self.session['javaGlfwJar'],'runtime/ps4-java-gpu-window.jar':self.session['javaWindowJar'],'runtime/lwjgl-orbis-openal-3.3.1.jar':self.session['javaAudioJar'],'runtime/ps4-java-audio-session.jar':self.session['javaAudioSessionJar']})")
        text=text.replace("target in ('runtime/lwjgl-orbis-glfw-3.3.1.jar','runtime/ps4-java-gpu-window.jar')", "target in ('runtime/lwjgl-orbis-glfw-3.3.1.jar','runtime/ps4-java-gpu-window.jar','runtime/lwjgl-orbis-openal-3.3.1.jar','runtime/ps4-java-audio-session.jar')")
        text=text.replace("'runtimeFileCount':9","'runtimeFileCount':11")
        anchor='        self.stage_runtime()'
        extra='''        lock_path=ROOT/'native/audio/openal-loopback/sources.lock.json';self.bind(lock_path);lock=json.loads(lock_path.read_text())
        public_source=self.stage_copy(lock['archive'],'sources/audio/openal-soft-'+lock['revision']+'.tar.gz',lock['sha256'])
        self.report['javaPublicSourceArchives'].append({'name':'openal-soft1.24.3','repository':lock['repository'],'revision':lock['revision'],'archive':public_source,'scope':'Complete pinned public source; exact backend patches and compiler inputs also preserved in the source overlay.'})
        self.report['pinnedSourceBundles']=list(self.report['javaPublicSourceArchives'])
        for name in ('COPYING','LICENSE-pffft'):
            self.stage_copy(Path(lock['source'])/name,'notices/audio/'+name)
        for folder in ('native/gpu/audio-v119','native/audio/v141','native/audio/openal-loopback/orbis-backend','native/lwjgl/openal'):
            for source in sorted((ROOT/folder).rglob('*')):
                if source.is_file() and '__pycache__' not in source.parts and source.suffix.lower() in TEXT_SUFFIXES:
                    self.stage_copy(source,'sources/audio/'+source.relative_to(ROOT).as_posix())
        self.report.update(javaAudioCandidate=True,javaAudioExpectedChecks=30,actualAudioRuntimeBuild=self.session['actualAudioRuntimeBuild'],audioOutArchive=self.session['audioOutArchive'],pcmObject=self.session['pcmObject'],compatArchive=self.session['compatArchive'],compatArchiveOriginal=self.session['compatArchiveOriginal'],compatOnlyChangedMember=self.session['compatOnlyChangedMember'])
        self.stage_runtime()'''
        text=one(text,anchor,extra)
        text=one(text,"'javaWindowCandidate':True,'javaWindowExpectedResult':511", "'javaAudioCandidate':True,'javaAudioExpectedChecks':30,'actualAudioRuntimeBuild':self.session['actualAudioRuntimeBuild'],\n            'javaWindowCandidate':True,'javaWindowExpectedResult':511")
    if name=='stage.py':
        text=text.replace('4054','4057')
        text=one(text,"'libSceSysmodule.prx','libScePad.prx','libSceUserService.prx'}", "'libSceSysmodule.prx','libScePad.prx','libSceUserService.prx','libSceAudioOut.prx'}")
        text=text.replace("len(imports['libraries'])==7","len(imports['libraries'])==8")
        text=one(text,"'runtime/lwjgl-orbis-glfw-3.3.1.jar','runtime/ps4-java-gpu-window.jar'}", "'runtime/lwjgl-orbis-glfw-3.3.1.jar','runtime/ps4-java-gpu-window.jar','runtime/lwjgl-orbis-openal-3.3.1.jar','runtime/ps4-java-audio-session.jar'}")
        text=text.replace('Exact nine Java runtime','Exact eleven Java runtime')
        text=one(text,"'zlib1.3.2','glfw3.4'}", "'zlib1.3.2','glfw3.4','openal-soft1.24.3'}")
        text=text.replace('gpu-java-window-observer-reference-1.19.json','gpu-java-window-observer-reference-1.18.json')
        text=one(text,'    return schema\n','''    for name in ('gpu-audio-observer-reference-1.19.json','gpu-audio-link-reference-1.19.json','openal-lwjgl-java-reference-1.19.json','openal-embedded-thread-destructor-reference.json'):
        p=ROOT/'artifacts'/name;data=read(p)
        require(data['consoleTested'] is False,'PC audio reference exceeds scope')
        if name.startswith('gpu-audio-observer'):require(data['status']=='passed_actual_audio_observer_reference' and len(data['cases'])==8,'Missing actual observer failure checks')
        if name.startswith('gpu-audio-link'):require(data['status']=='passed_actual_audio_mixer_pcm_interception' and data['sourceExecutable']==read(REPORT)['sourceExecutable'] and data['mixerOpenWriteCloseIntercepted'] and data['realPcmCallsPreserved'],'Missing actual OpenAL interception proof')
        if name.startswith('openal-lwjgl-java'):require(data['status']=='passed_real_java_lwjgl_openal_audioout_reference' and len(data['cases'])==3,'Missing actual Java OpenAL reference')
        if name.startswith('openal-embedded-thread'):require(data['status']=='passed_real_thread_destructor_reference' and data['samePrivateProductionSourceExecuted'],'Missing real destructor checks')
        for row in [binding(p),*data['inputs']]:
            require(binding(row['path'])==row,'Changed audio reference input')
            rows[Path(row['path']).resolve()]=row
    return schema
''')
        text=one(text,'javaWindowExpectedFlips=5)', 'javaWindowExpectedFlips=5,javaAudioCandidate=True,javaAudioExpectedChecks=30)')
    if name=='record.py':
        text=one(text,"'java-glfw-window-returned'}", "'java-glfw-window-returned','java-audio-invoke','java-audio-returned','java-audio-before-pcm-open','java-audio-pcm-open','java-audio-pcm-write','java-audio-pcm-close'}")
        text=one(text,'    java_window_summary(row)\n    require(type', '    java_audio_summary(row)\n    java_window_summary(row)\n    require(type')
        text=text.replace("old.pop('javaWindow', None)","old.pop('javaWindow', None)\n    old.pop('javaAudio', None)\n    old.pop('audioPcm', None)")
        text=one(text,'    validate_java_window_success(row,operations)', '    validate_java_window_success(row,operations)\n    validate_java_audio_success(row,operations)')
        text=one(text,"'nativePlay': False, 'cleanExitUserConfirmed'", "'javaOpenALVerified':passed,'audibleToneConfirmed':False,'nativePlay': False, 'cleanExitUserConfirmed'")
        text=text.replace('Native baseline, actual Java/LWJGL offscreen GL511 and Java GLFW GPU window passed, with four Java patterns, five Java window flip acknowledgments, cleanup and JVM destruction.', 'Native and Java GPU/GLFW plus actual Java OpenAL passed, with nonzero real PCM output, closed port, joined workers and clean JVM destruction; audibility requires a separate user observation.')
        extra='''
JA_BOOLS={'localFramePushed','localFramePopped','callReturned','resultVerified'}
PCM_FIELDS={'opens','closed','openCode','closeCode','writeErrors','ownershipErrors','handle','pending','writes','nonzeroBlocks','energy','peak','submittedBlocks','submittedFrames','drainCalls','moduleCode','initCode','selectedUserId','outputErrors'}
def java_audio_summary(row):
    if not row.get('workerJoined'):
        require('javaAudio' not in row and 'audioPcm' not in row,'Unjoined Java audio claim');return
    a=row.get('javaAudio');p=row.get('audioPcm')
    require(type(a) is dict and set(a)==JA_BOOLS|{'code'},'Java audio fields')
    for k in JA_BOOLS:require(type(a[k]) is bool,'Java audio boolean '+k)
    require(native.number(a['code']),'Java audio code type')
    require(type(p) is dict and set(p)==PCM_FIELDS,'PCM fields')
    for k in PCM_FIELDS:require(native.number(p[k],0,2**63-1) if k=='energy' else native.number(p[k]),'PCM integer '+k)
def java_audio_verified(a,p):
    return (a['code']==0 and all(a[k] is True for k in JA_BOOLS) and p['opens']==p['closed']==1 and p['openCode']==p['closeCode']==p['writeErrors']==p['ownershipErrors']==p['pending']==p['moduleCode']==p['outputErrors']==0 and p['handle']==-1 and p['selectedUserId']==255 and p['initCode'] in (0,-2144993266) and p['writes']>0 and 0<p['nonzeroBlocks']<=p['writes'] and p['energy']>0 and 0<p['peak']<=32768 and p['submittedBlocks']>=p['writes'] and p['submittedFrames']==p['submittedBlocks']*256 and p['drainCalls']>=p['submittedBlocks'])
def validate_java_audio_success(row,operations):
    java_audio_summary(row);a=row['javaAudio'];p=row['audioPcm'];require(java_audio_verified(a,p),'Java OpenAL/PCM incomplete')
    starts=[i for i,x in enumerate(operations) if x.get('operation')=='java-audio-invoke'];ends=[i for i,x in enumerate(operations) if x.get('operation')=='java-audio-returned']
    require(len(starts)==len(ends)==1 and starts[0]<ends[0] and operations[starts[0]]['code']==operations[ends[0]]['code']==0,'Java audio lifecycle')
    window_end=next(i for i,x in enumerate(operations) if x.get('operation')=='java-glfw-window-returned');destroy=next(i for i,x in enumerate(operations) if x.get('javaStage')=='Zero DestroyJavaVM begin')
    require(window_end<starts[0]<ends[0]<destroy,'Java audio ownership order')
    region=operations[starts[0]:ends[0]+1]
    for name,count in [('java-audio-before-pcm-open',1),('java-audio-pcm-open',1),('java-audio-pcm-write',p['writes']),('java-audio-pcm-close',1)]:
        found=[x for x in region if x.get('operation')==name]
        require(len(found)==count and all(x['code']==0 for x in found) and sum(x.get('operation')==name for x in operations)==count,'Missing/failed real PCM evidence '+name)
    opened=next(i for i,x in enumerate(region) if x.get('operation')=='java-audio-pcm-open');closed=next(i for i,x in enumerate(region) if x.get('operation')=='java-audio-pcm-close')
    require(all(opened<i<closed for i,x in enumerate(region) if x.get('operation')=='java-audio-pcm-write'),'PCM ownership order')

'''
        text=one(text,'def summary(data, expected):',extra+'def summary(data, expected):')
    text=text.replace("default='192.168.1.19'","default='192.168.1.18'").replace('docs/native-gpu-window-1.19.md','docs/native-gpu-audio-1.19.md')
    (target/name).write_text(text)
for name in ['test-startup-link.py','test-dispatch-link.py']:
    (HERE/name).write_text((ROOT/'native/gpu/java-window-v118'/name).read_text().replace('1.18','1.19'))
print('Prepared separate1.19 delivery with genuine audio gates.')
