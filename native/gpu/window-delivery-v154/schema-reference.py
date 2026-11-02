"""Reject incomplete Java/OpenAL evidence, retaining the frozen GPU schema proof."""
import copy,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
s=importlib.util.spec_from_file_location('receiver119',HERE/'record.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
checks=0
def reject(call,prefix=None):
    global checks
    try:call()
    except (ValueError,KeyError,TypeError,IndexError) as e:
        if prefix:assert str(e).startswith(prefix),str(e)
        checks+=1;return
    raise AssertionError('Malformed audio evidence accepted')
def main():
    global checks
    prior=ROOT/'artifacts/gpu-window-schema-reference-1.18.json';old=json.loads(prior.read_text());assert old['checks']==100
    for row in [old['validator'],*old['inputs']]:assert r.binding(row['path'])==row
    a={**{k:True for k in r.JA_BOOLS},'code':0}
    p={k:0 for k in r.PCM_FIELDS};p.update(opens=1,closed=1,handle=-1,writes=3,nonzeroBlocks=2,energy=12345,peak=1024,submittedBlocks=4,submittedFrames=1024,drainCalls=4,selectedUserId=255)
    row=dict(workerJoined=True,javaAudio=a,audioPcm=p)
    for k in r.JA_BOOLS:
        reject(lambda k=k:r.java_audio_summary({**row,'javaAudio':{**a,k:1}}),'Java audio boolean')
        assert not r.java_audio_verified({**a,k:False},p);checks+=1
    for bad in (False,'0',None,2**31):reject(lambda bad=bad:r.java_audio_summary({**row,'javaAudio':{**a,'code':bad}}),'Java audio code')
    for k in r.PCM_FIELDS:
        for bad in (False,'0',None):reject(lambda k=k,bad=bad:r.java_audio_summary({**row,'audioPcm':{**p,k:bad}}),'PCM integer')
    for key,bad in [('opens',2),('closed',0),('openCode',5),('closeCode',5),('writeErrors',1),('ownershipErrors',1),('handle',0),('pending',1),('writes',0),('nonzeroBlocks',0),('nonzeroBlocks',4),('energy',0),('peak',0),('peak',32769),('submittedBlocks',2),('submittedFrames',1023),('drainCalls',3),('moduleCode',1),('initCode',1),('selectedUserId',0),('outputErrors',1)]:
        assert not r.java_audio_verified(a,{**p,key:bad});checks+=1
    for field in ['javaAudio','audioPcm']:
        for bad in [None,[],{},dict(row[field],extra=0)]:reject(lambda field=field,bad=bad:r.java_audio_summary({**row,field:bad}))
    reject(lambda:r.java_audio_summary({**row,'workerJoined':False}),'Unjoined Java audio')
    op=lambda name:dict(operation=name,stage=0,code=0)
    operations=[op('java-glfw-window-returned'),op('java-audio-invoke'),op('java-audio-before-pcm-open'),op('java-audio-pcm-open'),*[op('java-audio-pcm-write') for _ in range(3)],op('java-audio-pcm-close'),op('java-audio-returned'),{'javaStage':'Zero DestroyJavaVM begin'}]
    for name in ['java-audio-invoke','java-audio-returned','java-audio-before-pcm-open','java-audio-pcm-open','java-audio-pcm-write','java-audio-pcm-close']:
        changed=[x for x in operations if x.get('operation')!=name];reject(lambda changed=changed:r.validate_java_audio_success(row,changed))
        changed=[{**x,'code':5} if x.get('operation')==name else x for x in operations];reject(lambda changed=changed:r.validate_java_audio_success(row,changed))
    changed=operations[1:]+operations[:1];reject(lambda:r.validate_java_audio_success(row,changed),'Java audio ownership')
    changed=copy.deepcopy(operations);changed[4],changed[7]=changed[7],changed[4];reject(lambda:r.validate_java_audio_success(row,changed),'PCM ownership')
    names=('alcOpenDevice', 'alcCreateContext', 'alcMakeContextCurrent', 'alcGetCurrentContext', 'alcDestroyContext', 'alcCloseDevice', 'alGenBuffers', 'alBufferData', 'alGenSources', 'alSourcei', 'alSourcePlay', 'alSourcePause', 'alSourceStop', 'alDeleteSources', 'alDeleteBuffers', 'alIsSource', 'alIsBuffer', 'alGetSourcei', 'alGetError')
    for name in names:
        reject(lambda name=name:r.validate_audio_calls([dict(operation='java-audio-call-'+name,stage=0,code=0)]),'Missing audio call')
        reject(lambda name=name:r.validate_audio_calls([dict(operation='java-audio-call-'+name,stage=1,code=0)]),'Audio call return')
        for stage,code in [(2,0),(0,5),(1,5)]:
            reject(lambda name=name,stage=stage,code=code:r.validate_audio_calls([dict(operation='java-audio-call-'+name,stage=stage,code=code)]),'Audio call marker')
    reject(lambda:r.validate_audio_calls([]),'Missing audio call')
    reject(lambda:r.validate_audio_calls([dict(operation='java-audio-call-unknown',stage=0,code=0)]),'Audio call marker')
    for name in ('openal-deinit','openal-deinit-waitmix','openal-deinit-events','openal-deinit-backend','openal-event-thread','openal-event-stop','openal-event-kill-enqueue','openal-event-stop-post','openal-event-join','openal-sem-init','openal-sem-destroy'):
        reject(lambda name=name:r.validate_openal_shutdown([dict(operation=name,stage=0,code=0)]),'Missing OpenAL pair')
    reject(lambda:r.validate_openal_shutdown([]),'Missing OpenAL pair')
    raw=Path('D:/PS4-Java-Builds/gpu-window-console-1.18/run-20261015T191159945922Z/v118-1790280-summary.json');v=json.loads(raw.read_text());v.update(appVersion='1.54',probe=r.PROBE,faultRecordAppVersion='1.54')
    v['javaManagement']=dict(code=0,result=19,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
    v['javaEc']=dict(code=0,result=26,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
    v['javaTls']=next(c['result']['javaTls'] for c in json.loads((ROOT/'artifacts/tls-jni-session-reference-v1.json').read_text())['cases'] if c['name']=='controlled-success')
    v['minecraftLibraries']=dict(code=0,result=255,checks=41,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*8)
    v['minecraftSupport']=dict(code=0,result=63,checks=35,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*6)
    v['nioFilesystem']=dict(code=0,mask=7,directoryChecks=7,streamChecks=20,cryptoChecks=8,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*3)
    net=json.loads((ROOT/'artifacts/network-prerequisites-reference-v4.json').read_text())
    v['networkPrerequisites']=net['cases'][1]['result']['networkPrerequisites']
    reject(lambda:r.summary(json.dumps(v).encode(),{k:v[k] for k in r.IDENTITY_KEYS}),'Java audio fields')
    management_start=checks
    # Only the new subrecord is supplied here; no full positive console
    # summary/trace/receipt is manufactured.
    m=dict(code=0,result=19,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
    for key in m:
        bad=dict(m);bad.pop(key);reject(lambda bad=bad:r.management_summary(bad),'Management result fields')
    for value in (None,[],0,True,''):
        reject(lambda value=value:r.management_summary(value),'Management result fields')
    for key in ('code','result'):
        for value in (None,True,'0',0.0,2**80):
            bad={**m,key:value};reject(lambda bad=bad:r.management_summary(bad),'Management result integer types')
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for value in (None,0,1,'true'):
            bad={**m,key:value};reject(lambda bad=bad:r.management_summary(bad),'Management JNI boolean types')
    for value in (None,1,'a'*128,'with space','bad"name','nonascii\u00e9','bad\\name'):
        bad={**m,'exceptionType':value};reject(lambda bad=bad:r.management_summary(bad),'Management exception type')
    management_checks=checks-management_start
    library_start=checks
    fixture=dict(code=0,result=255,checks=41,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*8)
    for key in fixture:
        bad=dict(fixture);bad.pop(key);reject(lambda bad=bad:r.minecraft_summary(bad),'Minecraft library result fields')
    for value in (None,[],0,True,''):
        reject(lambda value=value:r.minecraft_summary(value),'Minecraft library result fields')
    for key in ('code','result','checks'):
        for value in (None,True,'0',0.0,2**80):
            reject(lambda key=key,value=value:r.minecraft_summary({**fixture,key:value}),'Minecraft library integer types')
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for value in (None,0,1,'true'):
            reject(lambda key=key,value=value:r.minecraft_summary({**fixture,key:value}),'Minecraft library JNI boolean types')
    for value in (None,1,'a'*128,'with space','bad"name','nonascii\u00e9','bad\\name'):
        reject(lambda value=value:r.minecraft_summary({**fixture,'exceptionType':value}),'Minecraft library exception type')
    for value in (None,{},['']*7,['']*9,['']*7+[None],['']*7+['private marker'],['']*7+['a'*128]):
        reject(lambda value=value:r.minecraft_summary({**fixture,'failureTypes':value}),'Minecraft library group failure types')
    events=[dict(javaStage=name) for name in ['Java management local frame end','Java Minecraft libraries local frame begin','Java Minecraft libraries invoke','Java Minecraft libraries returned','Java Minecraft libraries local frame end']]+[dict(operation='java-glfw-window-invoke')]
    for key,value in [('code',92),('result',254),('checks',40),('invoked',False),('returned',False),('localFramePushed',False),('localFramePopped',False),('exceptionType','java.lang.Error'),('failureTypes',['java.lang.Error']+['']*7)]:
        reject(lambda key=key,value=value:r.validate_minecraft_success({'minecraftLibraries':{**fixture,key:value}},events),'Minecraft libraries did not complete')
    for index in range(5):
        bad=events[:index]+events[index+1:];reject(lambda bad=bad:r.validate_minecraft_success({'minecraftLibraries':fixture},bad),'Missing/duplicate Minecraft library stage')
        bad=events[:index]+[events[index]]+events[index:];reject(lambda bad=bad:r.validate_minecraft_success({'minecraftLibraries':fixture},bad),'Missing/duplicate Minecraft library stage')
    reject(lambda:r.validate_minecraft_success({'minecraftLibraries':fixture},[events[1],events[0],*events[2:]]),'Minecraft library/window execution order')
    reject(lambda:r.validate_minecraft_success({'minecraftLibraries':fixture},[events[-1],*events[:-1]]),'Minecraft library/window execution order')
    library_checks=checks-library_start
    support_start=checks
    fixture=dict(code=0,result=63,checks=35,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*6)
    for key in fixture:
        bad=dict(fixture);bad.pop(key);reject(lambda bad=bad:r.support_summary(bad),'Minecraft support result fields')
    for value in (None,[],0,True,''):
        reject(lambda value=value:r.support_summary(value),'Minecraft support result fields')
    for key in ('code','result','checks'):
        for value in (None,True,'0',0.0,2**80):
            reject(lambda key=key,value=value:r.support_summary({**fixture,key:value}),'Minecraft support integer types')
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for value in (None,0,1,'true'):
            reject(lambda key=key,value=value:r.support_summary({**fixture,key:value}),'Minecraft support JNI boolean types')
    for value in (None,1,'a'*128,'with space','bad"name','nonascii\u00e9','bad\\name'):
        reject(lambda value=value:r.support_summary({**fixture,'exceptionType':value}),'Minecraft support exception type')
    for value in (None,{},['']*5,['']*7,['']*5+[None],['']*5+['private marker'],['']*5+['a'*128]):
        reject(lambda value=value:r.support_summary({**fixture,'failureTypes':value}),'Minecraft support group failure types')
    events=[dict(javaStage=name) for name in ['Java Minecraft libraries local frame end','Java Minecraft support local frame begin','Java Minecraft support invoke','Java Minecraft support returned','Java Minecraft support local frame end']]+[dict(operation='java-glfw-window-invoke')]
    for key,value in [('code',92),('result',62),('checks',34),('invoked',False),('returned',False),('localFramePushed',False),('localFramePopped',False),('exceptionType','java.lang.Error'),('failureTypes',['java.lang.Error']+['']*5)]:
        reject(lambda key=key,value=value:r.validate_support_success({'minecraftSupport':{**fixture,key:value}},events),'Minecraft support did not complete')
    for index in range(5):
        bad=events[:index]+events[index+1:];reject(lambda bad=bad:r.validate_support_success({'minecraftSupport':fixture},bad),'Missing/duplicate Minecraft support stage')
        bad=events[:index]+[events[index]]+events[index:];reject(lambda bad=bad:r.validate_support_success({'minecraftSupport':fixture},bad),'Missing/duplicate Minecraft support stage')
    reject(lambda:r.validate_support_success({'minecraftSupport':fixture},[events[1],events[0],*events[2:]]),'Minecraft support/window execution order')
    reject(lambda:r.validate_support_success({'minecraftSupport':fixture},[events[-1],*events[:-1]]),'Minecraft support/window execution order')
    support_checks=checks-support_start
    # Exercise only framing/typing here; never manufacture a successful
    # complete target receipt. The original byte limit remains unchanged.
    header=dict(schema=1,appVersion='1.54',probe=r.PROBE,buildId='fixture-only',runId='1',driverArchiveSha256='a'*64,eglArchiveSetSha256='b'*64,faultRecordAppVersion='1.54')
    first=json.dumps(dict(operation='system-service-init',stage=0,code=0)).encode()+b'\n'
    head=json.dumps(header).encode()+b'\n'
    valid_line=b'{"javaStage":"x"}\n'
    # Identity is compared to the same explicit supplied record by the low-level parser.
    limit=head+first+valid_line*65534
    assert len(limit)<r.MAX_BYTES and len(r.trace(limit,header))==65535;checks+=1
    reject(lambda:r.trace(limit+valid_line,header),'Trace line count')
    reject(lambda:r.trace(b'x'*(r.MAX_BYTES+1),header),'Trace size')
    reject(lambda:r.trace(head+first+b'{"javaStage":0}\n',header),'Java stage text')
    reject(lambda:r.trace(head+first+b'{"operation":"unknown","stage":0,"code":0}\n',header),'Unknown trace operation')
    target_errno=ROOT/'.deps/openorbis-0.5.4/include/bits/errno.h'
    import re
    constants=dict(re.findall(r'#define\s+(EINTR|EAGAIN)\s+(\d+)',target_errno.read_text()))
    assert constants=={'EINTR':'4','EAGAIN':'35'}
    xml_path=ROOT/'artifacts/xml-java-session-reference-v1.json';xml=json.loads(xml_path.read_text());xml_value=xml['cases'][0]['result']['javaXml']
    assert xml['status']=='passed_actual_xml_jni_session_host_reference' and xml_value['code']==0 and xml_value['result']==16
    xml_start=checks
    xml_names=['Java NIO filesystem local frame end','Java XML local frame begin','Java XML invoke','Java XML returned','Java XML local frame end','Zero DestroyJavaVM begin']
    xml_events=[dict(javaStage=n) for n in xml_names]
    for key in xml_value:
        reject(lambda key=key:r.validate_xml_success({'javaXml':{k:v for k,v in xml_value.items() if k!=key}},xml_events))
    for key in ('code','result'):
        for bad in (False,None,'16',2**31,-1):
            reject(lambda key=key,bad=bad:r.validate_xml_success({'javaXml':{**xml_value,key:bad}},xml_events))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for bad in (False,None,1,'true'):
            reject(lambda key=key,bad=bad:r.validate_xml_success({'javaXml':{**xml_value,key:bad}},xml_events))
    for bad in ('java.lang.NoClassDefFoundError',None,'secret marker',128*'x'):
        reject(lambda bad=bad:r.validate_xml_success({'javaXml':{**xml_value,'exceptionType':bad}},xml_events))
    for i in range(len(xml_events)):
        reject(lambda i=i:r.validate_xml_success({'javaXml':xml_value},xml_events[:i]+xml_events[i+1:]))
        reject(lambda i=i:r.validate_xml_success({'javaXml':xml_value},xml_events[:i]+[xml_events[i]]+xml_events[i:]))
    reject(lambda:r.validate_xml_success({'javaXml':xml_value},list(reversed(xml_events))))
    xml_negative=checks-xml_start
    selector_path=ROOT/'artifacts/nio-selector-java-session-reference-v2.json';selector=json.loads(selector_path.read_text());sv=selector['cases'][0]['result']['javaSelector']
    assert selector['expectedChecks']==40 and sv['code']==0 and sv['result']==40
    selector_start=checks
    selector_events=[dict(javaStage=n) for n in ['Java XML local frame end','Java selector local frame begin','Java selector invoke','Java selector returned','Java selector local frame end','Zero DestroyJavaVM begin']]
    for key in sv:
        reject(lambda key=key:r.validate_selector_success({'javaSelector':{k:v for k,v in sv.items() if k!=key}},selector_events))
    for key in ('code','result'):
        for bad in (False,None,'40',2**31,-1):reject(lambda key=key,bad=bad:r.validate_selector_success({'javaSelector':{**sv,key:bad}},selector_events))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for bad in (False,None,1,'true'):reject(lambda key=key,bad=bad:r.validate_selector_success({'javaSelector':{**sv,key:bad}},selector_events))
    for bad in ('java.lang.UnsatisfiedLinkError',None,'secret marker',128*'x'):
        reject(lambda bad=bad:r.validate_selector_success({'javaSelector':{**sv,'exceptionType':bad}},selector_events))
    for i in range(len(selector_events)):
        reject(lambda i=i:r.validate_selector_success({'javaSelector':sv},selector_events[:i]+selector_events[i+1:]))
        reject(lambda i=i:r.validate_selector_success({'javaSelector':sv},selector_events[:i]+[selector_events[i]]+selector_events[i:]))
    reject(lambda:r.validate_selector_success({'javaSelector':sv},list(reversed(selector_events))))
    selector_negative=checks-selector_start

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
    audio_format_path=ROOT/'artifacts/audio-format-java-session-reference-v1.json';audio_format=json.loads(audio_format_path.read_text());av=audio_format['cases'][0]['result']['javaAudioFormat']
    assert audio_format['expectedChecks']==32 and av['code']==0 and av['result']==32
    audio_format_start=checks
    audio_format_events=[dict(javaStage=n) for n in ['Java OPTIONS local frame end','Java AUDIO FORMAT local frame begin','Java AUDIO FORMAT invoke','Java AUDIO FORMAT returned','Java AUDIO FORMAT local frame end','Zero DestroyJavaVM begin']]
    r.validate_audio_format_success({'javaAudioFormat':av},audio_format_events)
    for key in av:
        reject(lambda key=key:r.validate_audio_format_success({'javaAudioFormat':{k:v for k,v in av.items() if k!=key}},audio_format_events))
    for key in ('code','result'):
        for bad in (False,None,'32',2**31,-1):reject(lambda key=key,bad=bad:r.validate_audio_format_success({'javaAudioFormat':{**av,key:bad}},audio_format_events))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for bad in (False,None,1,'true'):reject(lambda key=key,bad=bad:r.validate_audio_format_success({'javaAudioFormat':{**av,key:bad}},audio_format_events))
    for bad in ('java.lang.UnsatisfiedLinkError',None,'secret marker',128*'x'):
        reject(lambda bad=bad:r.validate_audio_format_success({'javaAudioFormat':{**av,'exceptionType':bad}},audio_format_events))
    for i in range(len(audio_format_events)):
        reject(lambda i=i:r.validate_audio_format_success({'javaAudioFormat':av},audio_format_events[:i]+audio_format_events[i+1:]))
        reject(lambda i=i:r.validate_audio_format_success({'javaAudioFormat':av},audio_format_events[:i]+[audio_format_events[i]]+audio_format_events[i:]))
    reject(lambda:r.validate_audio_format_success({'javaAudioFormat':av},list(reversed(audio_format_events))))
    audio_format_negative=checks-audio_format_start
    zipfs_path=ROOT/'artifacts/zipfs-java-session-reference-v1.json';zipfs=json.loads(zipfs_path.read_text());zv=zipfs['cases'][0]['result']['javaZipfs']
    assert zipfs['expectedChecks']==32 and zv['code']==0 and zv['result']==32
    zipfs_start=checks
    zipfs_events=[dict(javaStage=n) for n in ['Java AUDIO FORMAT local frame end','Java ZIPFS local frame begin','Java ZIPFS invoke','Java ZIPFS returned','Java ZIPFS local frame end','Zero DestroyJavaVM begin']]
    # Establish this standalone component's valid control before changing one
    # field/event per negative case. This is not a full hardware receipt.
    r.validate_zipfs_success({'javaZipfs':zv},zipfs_events)
    for key in zv:
        reject(lambda key=key:r.validate_zipfs_success({'javaZipfs':{k:v for k,v in zv.items() if k!=key}},zipfs_events))
    for key in ('code','result'):
        for bad in (False,None,'32',2**31,-1):reject(lambda key=key,bad=bad:r.validate_zipfs_success({'javaZipfs':{**zv,key:bad}},zipfs_events))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for bad in (False,None,1,'true'):reject(lambda key=key,bad=bad:r.validate_zipfs_success({'javaZipfs':{**zv,key:bad}},zipfs_events))
    for bad in ('java.lang.UnsatisfiedLinkError',None,'secret marker',128*'x'):
        reject(lambda bad=bad:r.validate_zipfs_success({'javaZipfs':{**zv,'exceptionType':bad}},zipfs_events))
    for i in range(len(zipfs_events)):
        reject(lambda i=i:r.validate_zipfs_success({'javaZipfs':zv},zipfs_events[:i]+zipfs_events[i+1:]))
        reject(lambda i=i:r.validate_zipfs_success({'javaZipfs':zv},zipfs_events[:i]+[zipfs_events[i]]+zipfs_events[i:]))
    reject(lambda:r.validate_zipfs_success({'javaZipfs':zv},list(reversed(zipfs_events))))
    zipfs_negative=checks-zipfs_start
    entry_path=ROOT/'artifacts/minecraft-entry-probe-reference-v2.json';entry=json.loads(entry_path.read_text());ev=entry['cases'][0]['result']['javaMinecraftEntry']
    entry_events=[dict(javaStage=n) for n in ['Java ZIPFS local frame end','Java MINECRAFT ENTRY local frame begin','Java MINECRAFT ENTRY invoke','Java MINECRAFT ENTRY returned','Java MINECRAFT ENTRY local frame end','Zero DestroyJavaVM begin']]
    checkpoint_events=[dict(javaStage=n) for n in entry['checkpointNames']]
    entry_events[3:3]=checkpoint_events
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
    inputs=[r.binding(p) for p in [__file__,HERE/'record.py',prior,raw,target_errno,xml_path,selector_path,tcp_path,options_path,audio_format_path,zipfs_path,entry_path]]+[old['validator'],*old['inputs']]
    stb_path=ROOT/'artifacts/gpu-stb-receipt-reference-1.31-v2.json';stb=json.loads(stb_path.read_text())
    assert stb['status']=='passed_stb_summary_and_low_level_trace_reference' and stb['negativeChecks']>=404 and not stb['fullHardwareReceiptConstructed'] and not stb['fullHardwareReceiptAccepted']
    for row in stb['inputs']:assert r.binding(row['path'])==row
    inputs += [r.binding(stb_path),*stb['inputs']]
    report=dict(schema=1,status='passed_negative_only_java_gpu_window_receipt_schema',checks=checks,priorNativeSchemaChecks=100,validator=r.binding(HERE/'record.py'),inputs=inputs,consoleTested=False,hardwarePositiveAccepted=False,realFtpUsed=False,scope='Real Java/OpenAL receiver extension rejects silent/missing/failed output, unclosed ports, ownership faults, wrong types and lifecycle order. Prior100 GPU extension checks and original332 native checks remain separately hash-bound. No full synthetic hardware success accepted.')
    report.update(checks=checks+stb['negativeChecks'],javaAudioNegativeChecks=checks-management_checks-xml_negative-selector_negative-tcp_negative-option_negative-audio_format_negative-zipfs_negative,managementNegativeChecks=management_checks,minecraftLibraryNegativeChecks=library_checks,minecraftSupportNegativeChecks=support_checks,xmlNegativeChecks=xml_negative,stbNegativeChecks=stb['negativeChecks'],stbReceiptReference=r.binding(stb_path))
    report.update(selectorNegativeChecks=selector_negative,tcpNegativeChecks=tcp_negative,optionNegativeChecks=option_negative,audioFormatNegativeChecks=audio_format_negative,zipfsNegativeChecks=zipfs_negative,entryNegativeChecks=entry_negative)
    out=ROOT/'artifacts/gpu-window-schema-reference-1.54.json';out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],checks=report['checks'],report=str(out))))
if __name__=='__main__':main()
