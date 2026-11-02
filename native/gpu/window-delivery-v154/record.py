"""Read exact Java/GPU1.54 records; never upload or control the console."""
import argparse
from datetime import datetime, timezone
from ftplib import FTP, all_errors
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('frozen_gpu_egl109_reader', ROOT/'native/gpu/egl-delivery-v109/record.py')
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
base, require, binding, strict_json = native.base, native.require, native.binding, native.strict_json
_stb_path=ROOT/'native/gpu/stb-receipt-v131/stb_receipt.py'
_stb_spec=importlib.util.spec_from_file_location('gpu_stb_receipt_122',_stb_path)
stb_receipt=importlib.util.module_from_spec(_stb_spec);_stb_spec.loader.exec_module(stb_receipt)
MAX_BYTES = native.MAX_BYTES
REMOTE = native.REMOTE
PROBE = 'native-java-gpu-window-v154'
IDENTITY_KEYS = native.IDENTITY_KEYS
JAVA_BOOLS = {'vmCreateReturned', 'vmPresent', 'envPresent', 'javaExecuted', 'destroyAttempted', 'destroyReturned',
              'glInputVerified', 'glFixturesVerified', 'glCallAttempted', 'glCallReturned',
              'glLocalFramePushed', 'glLocalFramePopped'}
JAVA_INTS = {'code', 'vmCreateCode', 'destroyCode', 'glCode', 'glStage', 'glExceptionStage', 'glResult'}
OPS = native.OPS | {'fault-capture-restored-before-jvm','window-egl-surface-created','window-before-make-current','window-after-make-current','window-current-size-validated','window-before-api-resolve','window-after-api-resolve','window-before-renderer-query','window-before-shaders','native-fault-capture-installed-before-jvm','window-egl-display','window-egl-create-surface','window-before-frame-fence','window-after-frame-readback','window-before-swap','window-after-swap-acknowledged','window-probe-returned','window-video-open','window-video-close','window-video-register','window-video-submit','window-video-acknowledged'}
WINDOW_BOOLS={'attempted','contextCreated','surfaceCreated','nativeRenderer','shadersLinked','guards','cleanupComplete'}
WINDOW_INTS={'code','stage','width','height','eglError','glError','framesDrawn','framesPresented','videoOpened','videoClosed',
             'videoRegistered','videoRegistrationFailures','videoErrors','videoHandle','videoWidth','videoHeight','videoPitch',
             'videoBuffers','videoFormat','videoTiling','submitted','acknowledged','lastSubmitted','lastAcknowledged','lastPending'}
COLORS=[[255,0,0,255],[0,255,0,255],[0,0,255,255],[255,255,0,255]]
WINDOW_PATTERNS=[[COLORS[(i+frame)%4] for i in range(4)] for frame in range(4)]


DISPATCH_NAMES=('driBindContext','CreateHeadlessSurfaceEXT','SurfaceSupportKHR','SurfacePresentModesKHR',
                'SurfaceCapabilitiesKHR','CreateSwapchainKHR','GetSwapchainImagesKHR','wsi_swapchain_init','wsi_create_image')
OPS=OPS|{'dispatch-'+phase+'-'+name for phase in ('before','after') for name in DISPATCH_NAMES}
GUARD_NAMES=('create-info','device-physical','physical-wsi','headless-policy','surface-platform','interface',
             'create-swapchain-callback','allocation-callback','CreateImage','GetImageMemoryRequirements',
             'GetImageSubresourceLayout','AllocateMemory','BindImageMemory','MapMemory','UnmapMemory','complete')
DEVICE_NAMES=('CreateImage','GetImageMemoryRequirements','GetImageSubresourceLayout','AllocateMemory','BindImageMemory',
              'MapMemory','UnmapMemory','GetImageMemoryRequirements2','GetImageSubresourceLayout2','BindImageMemory2','MapMemory2','UnmapMemory2')
OPS=OPS|{'wsi-guard-'+name for name in GUARD_NAMES}|{'wsi-device-'+name for name in DEVICE_NAMES}|{'dispatch-wsi-preflight-rejected'}
OPS=OPS|{'window-video-before-open','window-video-before-register'}
OPS=OPS|{'videoout-module-before-init','videoout-module-init','window-video-open-returned'}
OPS=OPS|{'window-glfw-error','glfw-initial-window-flip-acknowledged','java-glfw-window-invoke','java-glfw-window-phase','java-glfw-window-returned','java-audio-invoke','java-audio-returned','java-audio-before-pcm-open','java-audio-pcm-open','java-audio-pcm-write','java-audio-pcm-close'}

OPS=OPS|{'java-audio-call-'+name for name in ('alcOpenDevice', 'alcCreateContext', 'alcMakeContextCurrent', 'alcGetCurrentContext', 'alcDestroyContext', 'alcCloseDevice', 'alGenBuffers', 'alBufferData', 'alGenSources', 'alSourcei', 'alSourcePlay', 'alSourcePause', 'alSourceStop', 'alDeleteSources', 'alDeleteBuffers', 'alIsSource', 'alIsBuffer', 'alGetSourcei', 'alGetError')}

OPS=OPS|{'openal-event-thread', 'openal-event-kill', 'openal-sem-post-errno', 'openal-event-stop-post', 'openal-sem-trywait-errno', 'openal-sem-wait-errno', 'openal-sem-init-errno', 'openal-sem-wait', 'openal-sem-trywait', 'openal-sem-init', 'openal-deinit-waitmix', 'openal-event-wait', 'openal-deinit-events', 'openal-event-kill-enqueue', 'openal-sem-destroy-errno', 'openal-deinit-array', 'openal-deinit-backend', 'openal-event-stop', 'openal-deinit', 'openal-event-join', 'openal-sem-destroy', 'openal-sem-post'}

OPS=OPS|stb_receipt.STB_OPS
_input_spec=importlib.util.spec_from_file_location('gpu_input_receipt_124',ROOT/'native/gpu/window-delivery-v124/input_receipt.py')
input_receipt=importlib.util.module_from_spec(_input_spec);_input_spec.loader.exec_module(input_receipt)
OPS=OPS|input_receipt.OPS

def window(value):
    require(type(value) is dict and set(value)==WINDOW_BOOLS|WINDOW_INTS|{'pixels'}, 'Window fields')
    for key in WINDOW_BOOLS:require(type(value[key]) is bool, 'Window boolean type: '+key)
    for key in WINDOW_INTS:require(native.number(value[key],-2**63,2**63-1) if key in ('lastSubmitted','lastAcknowledged') else native.number(value[key]), 'Window integer type: '+key)
    pixels=value['pixels']
    require(type(pixels) is list and len(pixels)==4 and all(type(scene) is list and len(scene)==4 and
            all(type(pixel) is list and len(pixel)==4 and all(native.number(c,0,255) for c in pixel) for pixel in scene) for scene in pixels),
            'Window sample geometry/type')


def window_verified(w):
    return (all(w[k] is True for k in WINDOW_BOOLS) and w['code']==w['glError']==w['videoErrors']==w['lastPending']==0 and
            w['stage']==6 and w['width']==w['videoWidth']==1280 and w['height']==w['videoHeight']==720 and w['eglError']==0x3000 and
            w['framesDrawn']==w['framesPresented']==4 and w['submitted']==w['acknowledged']==w['lastSubmitted']==w['lastAcknowledged']==5 and
            w['videoRegistered']>=1 and w['videoPitch']>=1280 and 2<=w['videoBuffers']<=16 and w['videoFormat']==-2147474944 and
            w['videoTiling']==1 and 0<=w['videoRegistrationFailures']<=1 and w['videoOpened']==w['videoClosed']==1+w['videoRegistrationFailures'] and
            w['videoHandle']==-1 and w['pixels']==WINDOW_PATTERNS)


def expected_identity(delivery, run):
    expected = native.expected_identity(delivery, run)
    expected.update(appVersion='1.54', probe=PROBE, faultRecordAppVersion='1.54')
    return expected


identity = native.identity


def trace(data, expected):
    require(type(data) is bytes and 0 < len(data) <= MAX_BYTES, 'Trace size')
    lines = data.splitlines()
    require(2 <= len(lines) <= 65536, 'Trace line count')
    header = strict_json(lines[0])
    require(set(header) == IDENTITY_KEYS, 'Trace header fields')
    identity(header, expected)
    operations = []
    for line in lines[1:]:
        row = strict_json(line)
        if set(row) == {'javaStage'}:
            value = row['javaStage']
            require(type(value) is str and 0 < len(value) <= 256 and all(32 <= ord(c) < 127 for c in value),
                    'Java stage text type/bounds')
        else:
            require(set(row) == {'operation', 'stage', 'code'} and type(row['operation']) is str and row['operation'] in OPS,
                    'Unknown trace operation/fields')
            require(native.number(row['stage'], 0, 6) and native.number(row['code']), 'Trace stage/code type or bounds')
        operations.append(row)
    require(operations[0].get('operation') == 'system-service-init', 'Missing first service-init marker')
    return operations


def java_verified(row):
    return (row['code'] == row['vmCreateCode'] == row['destroyCode'] == row['glCode'] == row['glExceptionStage'] == 0 and
            row['glResult'] == 511 and row['glStage'] == 6 and all(row[k] is True for k in JAVA_BOOLS))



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
def validate_audio_calls(operations):
    names=set(('alcOpenDevice', 'alcCreateContext', 'alcMakeContextCurrent', 'alcGetCurrentContext', 'alcDestroyContext', 'alcCloseDevice', 'alGenBuffers', 'alBufferData', 'alGenSources', 'alSourcei', 'alSourcePlay', 'alSourcePause', 'alSourceStop', 'alDeleteSources', 'alDeleteBuffers', 'alIsSource', 'alIsBuffer', 'alGetSourcei', 'alGetError'))
    stack=[];seen=set()
    for row in operations:
        name=row.get('operation','')
        if not name.startswith('java-audio-call-'):continue
        function=name[len('java-audio-call-'):]
        require(function in names and row['code']==0 and row['stage'] in (0,1),'Audio call marker type/value')
        if row['stage']==0:stack.append(function)
        else:require(stack and stack.pop()==function,'Audio call return order')
        seen.add(function)
    require(not stack and seen==names,'Missing audio call entry/return markers')

def validate_openal_shutdown(operations):
    def pair(name,count=1,after_code=0):
        rows=[(i,x) for i,x in enumerate(operations) if x.get('operation')==name]
        require(len(rows)==count*2,'Missing OpenAL pair '+name)
        for j in range(count):
            a,b=rows[j*2:j*2+2]
            require(a[1]['stage']==0 and b[1]['stage']==1 and a[1]['code']==0 and b[1]['code']==after_code,'Failed OpenAL pair '+name)
        return rows[0][0],rows[-1][0]
    bounds={}
    for name in ('openal-deinit','openal-deinit-waitmix','openal-deinit-events','openal-deinit-backend','openal-event-thread','openal-event-stop','openal-event-kill-enqueue','openal-event-stop-post','openal-event-join','openal-sem-init','openal-sem-destroy'):
        bounds[name]=pair(name)
    bounds['openal-deinit-array']=pair('openal-deinit-array',after_code=1)
    for name in ('init','destroy','post','wait','trywait'):
        call_positions=[i for i,x in enumerate(operations) if x.get('operation')=='openal-sem-'+name]
        error_positions=[i for i,x in enumerate(operations) if x.get('operation')=='openal-sem-'+name+'-errno']
        calls=[operations[i] for i in call_positions];errors=[operations[i] for i in error_positions]
        require(len(calls)%2==0 and len(errors)==len(calls)//2 and all(x['stage']==1 for x in errors),'Missing OpenAL captured errno '+name)
        if name=='post':require(len(calls)>0,'Missing OpenAL semaphore post')
        for j,error in enumerate(errors):
            before,after=calls[j*2:j*2+2]
            require(before['stage']==0 and before['code']==0 and after['stage']==1,'OpenAL semaphore pairing '+name)
            require(call_positions[j*2+1]<error_positions[j],'OpenAL errno precedes result '+name)
            # Target SDK errno: EINTR=4; EAGAIN=35. Success does not clear errno.
            allowed=(4,) if name=='wait' else (4,35) if name=='trywait' else ()
            require(after['code']==0 or (after['code']==-1 and error['code'] in allowed),'OpenAL semaphore failure '+name)
        if name=='wait' and calls:require(calls[-1]['code']==0,'OpenAL interrupted wait did not retry successfully')
    order=[bounds[n][j] for n,j in [('openal-sem-init',1),('openal-deinit',0),('openal-deinit-array',0),('openal-deinit-waitmix',0),('openal-deinit-waitmix',1),('openal-deinit-array',1),('openal-deinit-events',0),('openal-event-stop',0),('openal-event-kill-enqueue',0),('openal-event-kill-enqueue',1),('openal-event-stop-post',0),('openal-event-stop-post',1),('openal-event-join',0),('openal-event-join',1),('openal-event-stop',1),('openal-deinit-events',1),('openal-deinit-backend',0),('openal-deinit-backend',1),('openal-deinit',1),('openal-sem-destroy',0),('openal-sem-destroy',1)]]
    require(order==sorted(set(order)),'OpenAL shutdown ownership order')
    require(bounds['openal-sem-init'][1]<bounds['openal-event-thread'][0]<bounds['openal-event-thread'][1],'OpenAL event start order')
    kill=[(i,x) for i,x in enumerate(operations) if x.get('operation')=='openal-event-kill']
    require(len(kill)==1 and kill[0][1]['stage']==1 and kill[0][1]['code']==0 and bounds['openal-event-kill-enqueue'][0]<kill[0][0]<bounds['openal-event-thread'][1]<bounds['openal-event-join'][1],'OpenAL event thread did not exit before join')
    closed=[i for i,x in enumerate(operations) if x.get('operation')=='java-audio-pcm-close' and x['code']==0]
    require(len(closed)==1 and bounds['openal-deinit-backend'][0]<closed[0]<bounds['openal-deinit-backend'][1],'OpenAL backend did not close PCM while joining')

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
    validate_audio_calls(region)
    validate_openal_shutdown(region)
    require(sum(x.get('operation','').startswith('java-audio-call-') for x in region)==sum(x.get('operation','').startswith('java-audio-call-') for x in operations),'Audio calls outside invocation')


def baseline_summary(data, expected):
    row = strict_json(data)
    identity(row, expected)
    java_audio_summary(row)
    stb_receipt.stb_summary(row)
    stb_receipt.exception_summary(row)
    java_window_summary(row)
    require(type(row.get('workerJoined')) is bool and type(row.get('javaIntegrated')) is bool, 'Joined/integrated type')
    if row['workerJoined']:
        require('javaGpu' in row and type(row['javaGpu']) is dict, 'Missing Java GPU result')
        java = row['javaGpu']
        require(set(java) == JAVA_BOOLS | JAVA_INTS, 'Java GPU fields')
        for key in JAVA_BOOLS:
            require(type(java[key]) is bool, 'Java boolean type: ' + key)
        for key in JAVA_INTS:
            require(native.number(java[key]), 'Java integer type: ' + key)
        require(row['javaIntegrated'] == (java_verified(java) and stb_receipt.stb_verified(row['javaStb'])), 'Java integrated claim disagrees with actual result')
    else:
        require('javaGpu' not in row and row['javaIntegrated'] is False, 'Unjoined Java scope claim')
    require(type(row.get('videoOutPresented')) is bool, 'Presentation type')
    if row['workerJoined']:
        require('window' in row, 'Missing window result')
        window(row['window'])
        require(row['videoOutPresented']==window_verified(row['window']), 'Presentation claim disagrees with actual result')
    else:
        require('window' not in row and row['videoOutPresented'] is False, 'Unjoined presentation claim')
    input_receipt.summary(row)
    # Reuse the frozen native scene parser, preserving its exact narrow scope.
    old = dict(row)
    old.pop('gpuInput', None)
    old.pop('javaGpu', None)
    old.pop('javaStb', None)
    old.pop('javaStbException', None)
    old.pop('javaWindow', None)
    old.pop('javaAudio', None)
    old.pop('audioPcm', None)
    old.pop('window', None)
    old['videoOutPresented'] = False
    old['javaIntegrated'] = False
    native.summary(json.dumps(old).encode('ascii'), expected)
    return row


def validate_success(row, operations):
    require(row.get('workerJoined') is True, 'Worker deadline or join failed')
    validate_minecraft_success(row,operations)
    validate_support_success(row,operations)
    validate_nio_success(row,operations)
    validate_xml_success(row,operations)
    validate_selector_success(row,operations)
    validate_tcp_success(row,operations)
    validate_options_success(row,operations)
    validate_audio_format_success(row,operations)
    validate_zipfs_success(row,operations)
    validate_entry_success(row,operations)
    validate_network_success(row,operations)
    validate_ec_success(row,operations)
    validate_tls_success(row,operations)
    m=row['javaManagement']
    require(m['code']==0 and m['result']==19 and all(m[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and m['exceptionType']=='','Java management did not complete')
    stages=['Java management local frame begin','Java management invoke','Java management returned','Java management local frame end']
    positions=[]
    for name in stages:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate management stage: '+name);positions.append(found[0])
    require(positions==sorted(positions) and positions[-1]<next((i for i,event in enumerate(operations) if event.get('operation')=='java-glfw-window-invoke'),-1),'Management/window execution order')
    old = dict(row)
    old.pop('networkPrerequisites',None)
    old.pop('javaEc',None)
    old.pop('javaTls',None)
    old.pop('javaZipfs',None)
    old.pop('javaAudioFormat',None)
    old.pop('javaOptions',None)
    old.pop('javaTcp',None)
    old.pop('javaSelector',None)
    old.pop('javaManagement',None)
    old.pop('minecraftLibraries',None)
    old.pop('minecraftSupport',None)
    old.pop('nioFilesystem',None)
    old.pop('gpuInput', None)
    old.pop('javaGpu', None)
    old.pop('javaStb', None)
    old.pop('javaStbException', None)
    old.pop('javaWindow', None)
    old.pop('javaAudio', None)
    old.pop('audioPcm', None)
    old.pop('window', None)
    old['videoOutPresented'] = False
    old['javaIntegrated'] = False
    native.validate_success(old, [r for r in operations if 'operation' in r])
    input_receipt.validate_success(row,operations)
    validate_java_window_success(row,operations)
    stb_receipt.validate_stb_success(row,operations)
    validate_java_audio_success(row,operations)
    service_before=[i for i,x in enumerate(operations) if x.get('operation')=='videoout-module-before-init']
    service_after=[i for i,x in enumerate(operations) if x.get('operation')=='videoout-module-init']
    require(len(service_before)==len(service_after)==1 and service_before[0]==1 and service_after[0]==2 and
            operations[service_before[0]]['code']==operations[service_after[0]]['code']==0,
            'Missing/failed/reordered VideoOut service initialization')
    require(row['javaIntegrated'] is True and java_verified(row['javaGpu']), 'Java/JNI GPU session did not finish cleanly')
    deferred = [i for i, r in enumerate(operations) if r.get('operation') == 'native-fault-capture-installed-before-jvm']
    require(len(deferred) == 1 and operations[deferred[0]]['code'] == 0, 'Missing/failed native fault capture marker')
    stages = ['Native GPU Java bootstrap begin', 'Zero JNI_CreateJavaVM begin', 'Zero JNI_CreateJavaVM returned',
              'GL actual Java render calls begin', 'Zero DestroyJavaVM begin', 'Zero DestroyJavaVM returned',
              'Native GPU Java bootstrap returned']
    positions = []
    for name in stages:
        matches = [i for i, r in enumerate(operations) if r.get('javaStage') == name]
        require(len(matches) == 1, 'Missing/repeated Java stage: ' + name)
        positions.append(matches[0])
    require(positions == sorted(positions) and len(set(positions)) == len(positions), 'Java stage order')
    native_done = next(i for i, r in enumerate(operations) if r.get('operation') == 'after-egl-scene-2-readback')
    joined = next(i for i, r in enumerate(operations) if r.get('operation') == 'worker-joined')
    require(deferred[0] < native_done < positions[0] < positions[-1] < joined, 'Native/Java worker lifecycle order')
    region = operations[positions[3]:positions[4]]
    for name in ('sceGnmFlushGarlic', 'sceGnmSubmitCommandBuffers'):
        before = [i for i, r in enumerate(region) if r.get('operation') == 'before-' + name]
        after = [i for i, r in enumerate(region) if r.get('operation') == 'after-' + name and r.get('code') == 0]
        require(before and after and any(a < b for a in before for b in after), 'No actual Java GL native forwarding: ' + name)

    value=row['window']
    require(row['videoOutPresented'] is True and window_verified(value), 'Native window presentation did not complete')
    begin=[i for i,x in enumerate(operations) if x.get('operation')=='window-egl-display']
    end=[i for i,x in enumerate(operations) if x.get('operation')=='window-probe-returned']
    require(len(begin)==len(end)==1 and native_done<begin[0]<end[0]<positions[0] and
            operations[begin[0]]['code']==operations[end[0]]['code']==0, 'Window lifecycle order/return')
    restored=[i for i,x in enumerate(operations) if x.get('operation')=='fault-capture-restored-before-jvm']
    require(len(restored)==1 and end[0]<restored[0]<positions[0] and operations[restored[0]]['code']==0, 'Native fault ownership not restored before JVM')
    region=operations[begin[0]:end[0]+1]
    initial=[i for i,x in enumerate(region) if x.get('operation')=='glfw-initial-window-flip-acknowledged']
    first_draw=next(i for i,x in enumerate(region) if x.get('operation')=='window-before-frame-fence')
    require(sum(x.get('operation')=='glfw-initial-window-flip-acknowledged' for x in operations)==1 and
            len(initial)==1 and initial[0]<first_draw and region[initial[0]]['code']==0,
            'Missing/failed/reordered GLFW initialization flip acknowledgment')
    require(not any(x.get('operation')=='window-glfw-error' for x in operations), 'GLFW emitted an error during the native window session')
    for name in ('window-video-submit','window-video-acknowledged'):
        require(sum(x.get('operation')==name and x.get('code')==0 for x in operations)==13 and
                sum(x.get('operation')==name and x.get('code')==0 for x in region)==5 and
                any(x.get('operation')==name and x.get('code')==0 for x in region[:initial[0]]),
                'GLFW initial or four-frame video observation missing')
    open_events=[x for x in region if x.get('operation') in
                 ('window-video-before-open','window-video-open-returned','window-video-open')]
    expected_open_order=['window-video-before-open','window-video-open-returned','window-video-open']
    require(len(open_events)==3*value['videoOpened'] and all(
            [x['operation'] for x in open_events[i:i+3]]==expected_open_order and
            open_events[i+1]['code']==open_events[i+2]['code'] and open_events[i+1]['code']>=0
            for i in range(0,len(open_events),3)), 'VideoOut raw return/observer sequence mismatch')
    require(any(x.get('operation')=='wsi-guard-complete' and x.get('code')==0 for x in region), 'Missing successful WSI preflight')
    for name in DISPATCH_NAMES:
        before=[i for i,x in enumerate(region) if x.get('operation')=='dispatch-before-'+name]
        after=[i for i,x in enumerate(region) if x.get('operation')=='dispatch-after-'+name and x.get('code')==0]
        require(before and after and any(a<b for a in before for b in after), 'Missing actual window dispatch: '+name)
    for frame in range(4):
        names=['window-before-frame-fence','window-after-frame-readback','window-before-swap','window-after-swap-acknowledged']
        points=[]
        for name in names:
            found=[i for i,x in enumerate(region) if x.get('operation')==name and x.get('code')==frame]
            require(len(found)==1, 'Missing/repeated window frame marker: '+name)
            points.append(found[0])
        require(points==sorted(points), 'Window frame order')
        for name in ('after-sceGnmFlushGarlic','after-sceGnmSubmitCommandBuffers'):
            require(any(x.get('operation')==name and x.get('code')==0 for x in region[points[0]:points[1]]), 'Window draw lacks real native forwarding')
        for name in ('window-video-submit','window-video-acknowledged'):
            require(any(x.get('operation')==name and x.get('code')==0 for x in region[points[2]:points[3]]), 'Swap lacks actual video submission/acknowledgment')
    opened=sum(x.get('operation')=='window-video-open' and x.get('code',-1)>=0 for x in region)
    closed=sum(x.get('operation')=='window-video-close' and x.get('code')==0 for x in region)
    registered=sum(x.get('operation')=='window-video-register' and x.get('code')==0 for x in region)
    rejected=sum(x.get('operation')=='window-video-register' and x.get('code',0)<0 for x in region)
    require(opened==value['videoOpened'] and closed==value['videoClosed'] and registered==value['videoRegistered'] and
            rejected==value['videoRegistrationFailures'], 'VideoOut observation/trace count mismatch')


def delivery(path):
    d = base.read(path)
    require(d.get('appVersion') == '1.54' and d.get('probe') == PROBE and d.get('transferVerified') is True and
            d.get('remotePackage') == '/data/pkg/PS4-Java-GPU-Probe-1.54.pkg' and d.get('jvmOwnsSignalSetup') is True and d.get('nativeFaultCaptureBeforeJvm') is True and d.get('faultRecordAppVersion')=='1.54',
            'Unverified/wrong Java GPU delivery')
    for key in ('package', 'packageReport', 'preservationIndex', 'preservedPackage', 'packageReadback', 'schemaReference'):
        base.verify_binding(d[key])
    p = d['package']
    for key in ('preservedPackage', 'packageReadback'):
        require(d[key]['bytes'] == p['bytes'] and d[key]['sha256'] == p['sha256'], 'Delivery/readback hash mismatch')
    index = base.read(d['preservationIndex']['path'])
    require(index['packageSha256'] == p['sha256'] and index['packageReportSha256'] == d['packageReport']['sha256'], 'Preservation identity')
    copies = {}
    for row in index['files']:
        base.verify_binding({'path': row['preservedPath'], 'bytes': row['bytes'], 'sha256': row['sha256']})
        require(row['originalPath'] not in copies, 'Duplicate preserved original')
        copies[row['originalPath']] = row
    report = base.read(d['packageReport']['path'])
    require(report['status'] == 'native_java_gpu_experimental_package_structurally_validated' and report['appVersion'] == '1.54' and
            report['buildId'] == d['buildId'] and report['driverArchive'] == d['driverArchive'] and
            report['eglArchives'] == d['eglArchives'] and report['eglArchiveSetSha256'] == d['eglArchiveSetSha256'] and report['package'] == p,
            'Package/delivery archive binding mismatch')
    for key in ('runtimeImageBuild','minecraftLibraryReference','minecraftSessionReference','minecraftSessionSource','minecraftSessionObject','minecraftPayloads','minecraftLibraryJar','minecraftLibraryCount','minecraftExpectedMask','minecraftExpectedChecks','supportNoticesBuild','supportReference','supportSessionReference','supportObjectBuild','supportSource','supportObject','supportPayloads','supportProbeJar','supportLibraryCount','supportAddedLibraryCount','supportExpectedMask','supportExpectedChecks','nettyAllocationPolicy','timezoneBuild','timezoneReference','timezoneData','timezonePayloads','timezonePreflight','sourcePatch','vmOrJavaProbeChanged','timezonePropertyOverrideAdded','nioRuntimeBuild','nioJavaReference','nioSessionReference','nioSessionSource','nioSessionObject','nioPayloads','nioProbeJar','nioExpectedMask','nioExpectedCounts','previousFailedSession','firstInitFailureReference','bsdProviderReference','xmlImageBuild','xmlVmBuild','xmlSessionReference','xmlSessionSource','xmlSessionObject','xmlPayloads','xmlExpectedChecks','xmlPreviousSession','xmlPatch','inetRuntimeBuild','inetPreviousSession','inetPatch','selectorRuntimeBuild','selectorProbeBuild','selectorWakeupReference','selectorSessionReference','selectorSessionSource','selectorSessionObject','selectorPayloads','selectorExpectedChecks','selectorPreviousSession','selectorPatch','tcpRuntimeBuild','tcpProbeBuild','tcpSessionReference','tcpSessionSource','tcpSessionObject','tcpPayloads','tcpExpectedChecks','tcpPreviousSession','tcpPatch','optionsRuntimeBuild','optionsProbeBuild','optionsSessionReference','optionsSessionSource','optionsSessionObject','optionsPayloads','optionsExpectedChecks','optionsPreviousSession','optionsPatch','audioFormatImageBuild','audioFormatVmBuild','audioFormatSessionReference','audioFormatSessionSource','audioFormatSessionObject','audioFormatPayloads','audioFormatExpectedChecks','audioFormatPreviousSession','audioFormatPatch','zipfsImageBuild','zipfsVmBuild','zipfsSessionReference','zipfsSessionSource','zipfsSessionObject','zipfsPayloads','zipfsExpectedChecks','zipfsPreviousSession','zipfsPatch','mutationRuntimeBuild','mutationPreviousSession','mutationPatch','realpathRuntimeBuild','realpathPreviousSession','realpathPatch','entryProbeReference','entrySessionReference','entrySessionSource','entrySessionObject','entryPayloads','entryClient','entryClientTarget','entryExpectedChecks','entryHeapMiB','entryPreviousSession','entryPatch','heapVmBuild','heapPolicyReference','heapPreviousSession','heapPatch','entryHashReference','entryHashPreviousSession','entryHashPatch','networkPrerequisiteReference','networkPrerequisiteSource','networkPrerequisiteObject','networkPrerequisitePayloads','networkPrerequisitePreviousSession','networkPrerequisitePatch','networkDnsExpectedChecks','networkNativePrngExpectedChecks','managementImageBuild','classLoadLogPath','classLoadLogOption','classLoadLogCollectionLimit') + ('ecImageBuild', 'ecVmBuild', 'ecImageGateReference', 'ecSessionReference', 'ecSessionSource', 'ecSessionObject', 'ecPayloads', 'ecExpectedChecks', 'ecPreviousSession', 'ecPreviousAccepted', 'ecPatch') + ('tlsReference', 'tlsSessionReference', 'tlsSessionSource', 'tlsSessionObject', 'tlsPayloads', 'tlsExpectedMask', 'tlsExpectedChecks', 'tlsExpectedCheckpoints', 'tlsPreviousSession', 'tlsPreviousAccepted', 'tlsPatch') + ('phaseTraceReference', 'phaseTraceSource', 'phaseTraceObject', 'phaseTracePreviousSession', 'phaseTracePreviousCapture', 'phaseTracePatch', 'phaseTracePolicy'):
        require(d[key]==report[key], 'Diagnostic image/log metadata differs: '+key)
    diagnostic_path='/data/ps4java/gpu-probe/v154-'+d['buildId']+'-{run}-class-load.log'
    require(d['classLoadLogPath']==diagnostic_path and d['classLoadLogOption']=='-Xlog:class+load=info,class+init=info,exceptions=info:file='+diagnostic_path+'::filecount=0' and d['classLoadLogCollectionLimit']==MAX_BYTES,'Wrong diagnostic log identity/bounds')
    require(re.fullmatch('[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', d['buildId']), 'Build UUID format')
    require(len(d['eglArchives']) == 4 and hashlib.sha256(''.join(r['sha256'] for r in d['eglArchives']).encode('ascii')).hexdigest() == d['eglArchiveSetSha256'],
            'EGL archive aggregate mismatch')
    for row in report['inputs']:
        preserved = copies.get(row['path'])
        require(preserved is not None and preserved['bytes'] == row['bytes'] and preserved['sha256'] == row['sha256'], 'Missing frozen input')
    gate = base.read(d['schemaReference']['path'])
    require(gate['status'] == 'passed_negative_only_java_gpu_window_receipt_schema' and gate['validator'] == binding(__file__) and
            gate['hardwarePositiveAccepted'] is False and gate['realFtpUsed'] is False, 'Changed receiver/schema gate')
    require(gate['stbReceiptReference']==binding(ROOT/'artifacts/gpu-stb-receipt-reference-1.31-v2.json') and
            gate['stbNegativeChecks']>=404,'Changed STB receiver reference')
    stb_gate=base.read(gate['stbReceiptReference']['path'])
    for row in stb_gate['inputs']:base.verify_binding(row)
    input_gate_path=ROOT/'artifacts/gpu-input-receipt-reference-1.24.json'
    for path in (ROOT/'native/gpu/window-delivery-v124/input_receipt.py',input_gate_path):
        current=binding(path);preserved=copies.get(str(path.resolve()))
        require(preserved is not None and preserved['bytes']==current['bytes'] and preserved['sha256']==current['sha256'],'Changed GPU input receiver/reference')
    input_gate=base.read(input_gate_path)
    require(input_gate['status']=='passed_negative_gpu_input_receipt_reference' and input_gate['checks']>=100 and input_gate['validator']==binding(ROOT/'native/gpu/window-delivery-v124/input_receipt.py') and input_gate['fullHardwareReceiptConstructed'] is False,'GPU input receiver gate')
    for row in input_gate['inputs']:base.verify_binding(row)
    return d


def collect(args):
    d = delivery(args.delivery)
    expected = expected_identity(d, args.run)
    names = [f'v154-{args.run}-{suffix}' for suffix in ('trace.jsonl', 'summary.json', 'fault.json', 'driver.log')]
    prior_names = {r['name'] for key in ('beforeInventory', 'afterUploadInventory') for r in d[key]['files']}
    require(not set(names) & prior_names, 'Selected run predates upload')
    contents = {}
    diagnostic_path=d['classLoadLogPath'].replace('{run}',args.run)
    diagnostic_name=Path(diagnostic_path).name
    diagnostic_data=None
    diagnostic_error=None
    with FTP(timeout=15) as ftp:
        ftp.connect(args.host, args.port)
        ftp.login()
        ftp.cwd(REMOTE)
        ftp.voidcmd('TYPE I')
        seen = {Path(n).name for n in ftp.nlst()}
        require(names[0] in seen, 'Exact trace absent')
        for name in names:
            if name not in seen:
                continue
            captures = []
            for attempt in range(2):
                data = bytearray()
                deadline = time.monotonic() + 30
                def append(part):
                    require(len(data) + len(part) <= MAX_BYTES and time.monotonic() < deadline, 'Retrieval exceeds bounds/deadline')
                    data.extend(part)
                ftp.retrbinary('RETR ' + REMOTE + '/' + name, append, blocksize=4096)
                captures.append(bytes(data))
            require(captures[0] == captures[1], 'Record changed while reading')
            contents[name] = captures[0]
        # Build-level diagnostic only: it does not carry the strict per-run
        # identity header and never participates in acceptance of a run.
        if diagnostic_name in seen:
            try:
                size=ftp.size(diagnostic_path)
                require(type(size) is int and 0<=size<=MAX_BYTES,'Diagnostic class log exceeds collection limit')
                captures=[]
                for attempt in range(2):
                    data=bytearray();deadline=time.monotonic()+30
                    def append_diagnostic(part):
                        require(len(data)+len(part)<=MAX_BYTES and time.monotonic()<deadline,'Diagnostic log retrieval bounds/deadline')
                        data.extend(part)
                    ftp.retrbinary('RETR '+diagnostic_path,append_diagnostic,blocksize=4096)
                    captures.append(bytes(data))
                require(captures[0]==captures[1] and len(captures[0])==size,'Diagnostic class log changed while reading')
                diagnostic_data=captures[0]
            except all_errors+(ValueError,) as error:
                diagnostic_error=str(error)
    out = Path('D:/PS4-Java-Builds/gpu-window-console-1.54')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    files = []
    for name, data in contents.items():
        p = out/name
        p.write_bytes(data)
        files.append(binding(p))
    diagnostic_row=None
    if diagnostic_data is not None:
        path=out/diagnostic_name;path.write_bytes(diagnostic_data);diagnostic_row=binding(path)
        files.append(diagnostic_row)
    # Raw evidence is retained even when parsing or lifecycle checks reject it.
    passed, result, operations = False, None, []
    captured_fault=None
    reason = 'Worker did not produce a complete result; durable markers retained.'
    try:
        if contents.get(names[2]):
            original=strict_json(contents[names[2]]);require(original.get('appVersion')=='1.54', 'Fault format identity');compat=dict(original);compat['appVersion']='1.07';native.fault(json.dumps(compat).encode('ascii'),expected);captured_fault=original
        operations = trace(contents[names[0]], expected)
        result = summary(contents[names[1]], expected) if names[1] in contents else None
        if names[3] in contents:
            header = strict_json(contents[names[3]].splitlines()[0])
            require(set(header) == IDENTITY_KEYS, 'Driver identity fields')
            identity(header, expected)
        if result:
            require(names[3] in contents and names[2] in contents and contents[names[2]] == b'', 'Missing driver log/empty success fault file')
            validate_success(result, operations)
            passed = True
            reason = 'Minecraft dependency groups/management and native/Java GPU/GLFW, Java STB PNG/font GPU presentation and actual Java OpenAL passed, with nonzero real PCM output, closed ports, joined workers and clean JVM destruction; audibility requires a separate user observation.'
    except (ValueError, KeyError, TypeError, IndexError) as error:
        reason = str(error)
    receipt = {'schema': 1, 'status': 'passed_java_gpu_window_correctness' if passed else 'java_gpu_window_result_incomplete_or_rejected',
               'appVersion': '1.54', 'buildId': d['buildId'], 'runId': args.run, 'packageSha256': d['package']['sha256'],
               'delivery': binding(args.delivery), 'files': files, 'summary': result, 'lastTraceRecord': operations[-1] if operations else None,
               'reason': reason, 'fault': captured_fault, 'consoleObservationRetrieved': True, 'javaGpuIntegrationVerified': passed,
               'hardwareOpenGLScenesVerified': passed, 'openGLConformanceEstablished': False,
               'videoOutPresented': passed, 'nativeGlfwWindowPresentationVerified':passed,'javaGlfwWindowHandoffVerified':passed,
               'nioFilesystemVerified':passed,'fixedVectorCryptoVerified':passed,'secureEntropyVerified':False,'minecraftSupportVerified':passed,'minecraftLibrariesVerified':passed,'actualMinecraftStartupTested':False,'javaManagementVerified':passed,'gpuInputLifecycleVerified':passed,'javaOpenALVerified':passed,'javaStbGpuVerified':passed,'audibleToneConfirmed':False,'nativePlay': False, 'cleanExitUserConfirmed': args.normal_exit_confirmed,
               'userReportedCrash': args.crash_confirmed,
               'classLoadDiagnostic':diagnostic_row,'classLoadDiagnosticError':diagnostic_error,
               'classLoadDiagnosticAssociation':'Build UUID and native runId; elapsed-process-time IDs may collide. Optional diagnostic bytes do not satisfy per-run success checks.',
               'scope': 'Source/package-associated native baseline and actual Java GLFW GPU window. No full conformance, Minecraft game/world, performance or firmware attestation.'}
    target = out/'console-receipt.json'
    target.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'status': receipt['status'], 'report': str(target), 'lastTraceRecord': receipt['lastTraceRecord'], 'reason': reason}))
    return 0 if passed else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delivery', type=Path, default=ROOT/'artifacts/gpu-window-delivery-1.54.json')
    parser.add_argument('--host', required=True)
    parser.add_argument('--port', type=int, default=2121)
    parser.add_argument('--run', required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--normal-exit-confirmed', action='store_true')
    group.add_argument('--crash-confirmed', action='store_true')
    return collect(parser.parse_args())


def minecraft_summary(value):
    require(type(value) is dict and set(value)=={'code','result','checks','invoked','returned','localFramePushed','localFramePopped','exceptionType','failureTypes'},'Minecraft library result fields')
    require(all(native.number(value[k]) for k in ('code','result','checks')),'Minecraft library integer types')
    require(all(type(value[k]) is bool for k in ('invoked','returned','localFramePushed','localFramePopped')),'Minecraft library JNI boolean types')
    def typename(s):
        return type(s) is str and len(s)<128 and all(c.isascii() and (c.isalnum() or c in '.$_') for c in s)
    require(typename(value['exceptionType']),'Minecraft library exception type')
    require(type(value['failureTypes']) is list and len(value['failureTypes'])==8 and all(typename(s) for s in value['failureTypes']),'Minecraft library group failure types')
    return value

def validate_minecraft_success(row,operations):
    v=minecraft_summary(row['minecraftLibraries'])
    require(v['code']==0 and v['result']==255 and v['checks']==41 and all(v[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and v['exceptionType']=='' and v['failureTypes']==['']*8,'Minecraft libraries did not complete')
    names=['Java management local frame end','Java Minecraft libraries local frame begin','Java Minecraft libraries invoke','Java Minecraft libraries returned','Java Minecraft libraries local frame end']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate Minecraft library stage: '+name);positions.append(found[0])
    require(positions==sorted(positions) and positions[-1]<next((i for i,event in enumerate(operations) if event.get('operation')=='java-glfw-window-invoke'),-1),'Minecraft library/window execution order')

def support_summary(value):
    require(type(value) is dict and set(value)=={'code','result','checks','invoked','returned','localFramePushed','localFramePopped','exceptionType','failureTypes'},'Minecraft support result fields')
    require(all(native.number(value[k]) for k in ('code','result','checks')),'Minecraft support integer types')
    require(all(type(value[k]) is bool for k in ('invoked','returned','localFramePushed','localFramePopped')),'Minecraft support JNI boolean types')
    def typename(s):
        return type(s) is str and len(s)<128 and all(c.isascii() and (c.isalnum() or c in '.$_') for c in s)
    require(typename(value['exceptionType']),'Minecraft support exception type')
    require(type(value['failureTypes']) is list and len(value['failureTypes'])==6 and all(typename(s) for s in value['failureTypes']),'Minecraft support group failure types')
    return value

def validate_support_success(row,operations):
    v=support_summary(row['minecraftSupport'])
    require(v['code']==0 and v['result']==63 and v['checks']==35 and all(v[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and v['exceptionType']=='' and v['failureTypes']==['']*6,'Minecraft support did not complete')
    names=['Java Minecraft libraries local frame end','Java Minecraft support local frame begin','Java Minecraft support invoke','Java Minecraft support returned','Java Minecraft support local frame end']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate Minecraft support stage: '+name);positions.append(found[0])
    require(positions==sorted(positions) and positions[-1]<next((i for i,event in enumerate(operations) if event.get('operation')=='java-glfw-window-invoke'),-1),'Minecraft support/window execution order')

def management_summary(management):
    require(type(management) is dict and set(management)=={'code','result','invoked','returned','localFramePushed','localFramePopped','exceptionType'}, 'Management result fields')
    require(native.number(management['code']) and native.number(management['result']), 'Management result integer types')
    require(all(type(management[k]) is bool for k in ('invoked','returned','localFramePushed','localFramePopped')), 'Management JNI boolean types')
    require(type(management['exceptionType']) is str and len(management['exceptionType'])<128 and all(c.isascii() and (c.isalnum() or c in '.$_') for c in management['exceptionType']), 'Management exception type')
    return management

def summary(data, expected):
    value = strict_json(data)
    if type(value) is dict and value.get('workerJoined') is False:
        require('networkPrerequisites' not in value and 'javaEc' not in value and 'javaTls' not in value,'Unjoined network/EC/TLS prerequisite claim')
        return baseline_summary(data, expected)
    tls = tls_summary(value.pop('javaTls',None))
    ec = management_summary(value.pop('javaEc',None))
    network = network_summary(value.pop('networkPrerequisites',None))
    libraries = minecraft_summary(value.pop('minecraftLibraries', None))
    support = support_summary(value.pop('minecraftSupport', None))
    entry = value.pop('javaMinecraftEntry', None)
    zipfs = value.pop('javaZipfs', None)
    audio_format = value.pop('javaAudioFormat', None)
    options = value.pop('javaOptions', None)
    tcp = value.pop('javaTcp', None)
    selector = value.pop('javaSelector', None)
    xml = value.pop('javaXml', None)
    nio = nio_summary(value.pop('nioFilesystem', None))
    management = management_summary(value.pop('javaManagement', None))
    result = baseline_summary(json.dumps(value).encode(), expected)
    # The original validator returns the parsed summary; preserve the new block.
    result['javaManagement'] = management
    result['minecraftLibraries'] = libraries
    result['minecraftSupport'] = support
    result['nioFilesystem'] = nio
    result['javaXml'] = management_summary(xml)
    result['javaSelector'] = management_summary(selector)
    result['javaTcp'] = management_summary(tcp)
    result['javaOptions'] = management_summary(options)
    result['javaAudioFormat'] = management_summary(audio_format)
    result['javaZipfs'] = management_summary(zipfs)
    result['javaMinecraftEntry'] = management_summary(entry)
    result['networkPrerequisites'] = network
    result['javaEc'] = ec
    result['javaTls'] = tls
    return result

def validate_xml_success(row,operations):
    value=management_summary(row['javaXml'])
    require(value['code']==0 and value['result']==16 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','XML did not complete')
    names=['Java NIO filesystem local frame end','Java XML local frame begin','Java XML invoke','Java XML returned','Java XML local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        matches=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(matches)==1,'Missing/duplicate XML stage: '+name);positions.append(matches[0])
    require(positions==sorted(positions),'XML execution order')

def nio_summary(value):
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

def validate_selector_success(row,operations):
    value=management_summary(row['javaSelector'])
    require(value['code']==0 and value['result']==40 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','BSD selector did not complete')
    names=['Java XML local frame end','Java selector local frame begin','Java selector invoke','Java selector returned','Java selector local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate selector stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'Selector execution order')




def validate_tcp_success(row,operations):
    value=management_summary(row['javaTcp'])
    require(value['code']==0 and value['result']==32 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','TCP fixture did not complete')
    names=['Java selector local frame end','Java TCP local frame begin','Java TCP invoke','Java TCP returned','Java TCP local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate TCP stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'TCP execution order')



def validate_options_success(row,operations):
    value=management_summary(row['javaOptions'])
    require(value['code']==0 and value['result']==41 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','Socket options did not complete')
    names=['Java TCP local frame end','Java OPTIONS local frame begin','Java OPTIONS invoke','Java OPTIONS returned','Java OPTIONS local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate option stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'Option execution order')

def validate_audio_format_success(row,operations):
    value=management_summary(row['javaAudioFormat'])
    require(value['code']==0 and value['result']==32 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','Audio format did not complete')
    names=['Java OPTIONS local frame end','Java AUDIO FORMAT local frame begin','Java AUDIO FORMAT invoke','Java AUDIO FORMAT returned','Java AUDIO FORMAT local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate audio-format stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'Audio-format execution order')

def validate_zipfs_success(row,operations):
    value=management_summary(row['javaZipfs'])
    require(value['code']==0 and value['result']==32 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','ZIPFS did not complete')
    names=['Java AUDIO FORMAT local frame end','Java ZIPFS local frame begin','Java ZIPFS invoke','Java ZIPFS returned','Java ZIPFS local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/duplicate ZIPFS stage: '+name);positions.append(found[0])
    require(positions==sorted(positions),'ZIPFS execution order')


def validate_entry_success(row,operations):
    value=management_summary(row['javaMinecraftEntry'])
    require(value['code']==0 and value['result']==8 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','Minecraft entry/rejection probe did not complete')
    names=['Java ZIPFS local frame end','Java MINECRAFT ENTRY local frame begin','Java MINECRAFT ENTRY invoke','Java MINECRAFT ENTRY returned','Java MINECRAFT ENTRY local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,x in enumerate(operations) if x.get('javaStage')==name]
        require(len(found)==1,'Missing/repeated Minecraft entry stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Minecraft entry stages reordered')
    checkpoints=['Minecraft entry path begin','Minecraft entry hash begin','Minecraft entry hash complete','Minecraft entry loader begin','Minecraft entry class resolved','Minecraft entry Main invoke','Minecraft entry required options verified','Minecraft entry loader closed']
    found=[]
    for name in checkpoints:
        indexes=[i for i,x in enumerate(operations) if x.get('javaStage')==name]
        require(len(indexes)==1,'Missing/repeated entry checkpoint '+name);found.append(indexes[0])
    require(found==sorted(found) and positions[2]<found[0]<found[-1]<positions[3],'Entry checkpoint order')


def network_summary(value):
    require(type(value) is dict and set(value)=={'code','localFramePushed','localFramePopped','dns','nativePrng','randomDevice'},'Network prerequisite fields')
    require(native.number(value['code']) and all(type(value[k]) is bool for k in ('localFramePushed','localFramePopped')),'Network prerequisite types')
    for name in ('dns','nativePrng'):
        v=value[name];require(type(v) is dict and set(v)=={'code','result','invoked','returned','exceptionType'},'Network group fields')
        require(native.number(v['code']) and native.number(v['result']) and type(v['invoked']) is bool and type(v['returned']) is bool,'Network group types')
        t=v['exceptionType'];require(type(t) is str and len(t)<128 and all(c.isascii() and (c.isalnum() or c in '.$_') for c in t),'Network exception type')
    v=value['randomDevice'];require(type(v) is dict and set(v)=={'code','bytes','reads','closeCode','opened','closed','guards','changed'},'Random device fields')
    require(native.number(v['code']) and native.number(v['closeCode']) and native.number(v['bytes'],0,64) and native.number(v['reads'],0,8),'Random device integer types')
    require(all(type(v[k]) is bool for k in ('opened','closed','guards','changed')),'Random device boolean types')
    return value

def validate_network_success(row,operations):
    v=network_summary(row['networkPrerequisites']);require(v['code']==0 and v['localFramePushed'] and v['localFramePopped'],'Network prerequisites did not complete')
    for name,count in [('dns',8),('nativePrng',12)]:
        x=v[name];require(x['code']==0 and x['result']==count and x['invoked'] and x['returned'] and x['exceptionType']=='','Network prerequisite group did not pass: '+name)
    x=v['randomDevice'];require(x['code']==x['closeCode']==0 and x['bytes']==64 and 1<=x['reads']<=8 and all(x[k] for k in ('opened','closed','guards','changed')),'OS random device did not complete')
    names=['Java MINECRAFT ENTRY local frame end','Java NETWORK prerequisites begin','Native OS random device begin','Native OS random device returned','Java DNS invoke','Java DNS returned','Java NATIVEPRNG invoke','Java NATIVEPRNG returned','Java NETWORK prerequisites end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,x in enumerate(operations) if x.get('javaStage')==name];require(len(found)==1,'Missing/repeated network prerequisite stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Network prerequisite stage order')


_before_native_net_summary=network_summary
def network_summary(value):
    require(type(value) is dict and 'nativeNet' in value,'Missing native network setup')
    previous=dict(value);net=previous.pop('nativeNet');result=_before_native_net_summary(previous)
    fields={'code','initCode','poolId','initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued'}
    require(type(net) is dict and set(net)==fields,'Native network setup fields')
    require(all(native.number(net[key]) for key in ('code','initCode','poolId')) and all(type(net[key]) is bool for key in fields-{'code','initCode','poolId'}),'Native network setup types')
    result['nativeNet']=net;return result

_before_native_net_validation=validate_network_success
def validate_network_success(row,operations):
    _before_native_net_validation(row,operations)
    value=network_summary(row['networkPrerequisites']);net=value['nativeNet'];device=value['randomDevice']
    require(net['code']==net['initCode']==0 and net['poolId']>=0 and all(net[key] for key in ('initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued')),'Native network setup/release did not complete')
    marker='Native random result code %d bytes %d reads %d close %d guards %d'%(device['code'],device['bytes'],device['reads'],device['closeCode'],int(device['guards']))
    names=['Native OS random device returned',marker,'Native SceNet initialization begin','Native SceNet initialization code 0','Native SceNet pool creation begin','Native SceNet pool id '+str(net['poolId']),'Java DNS invoke','Java DNS returned','Native SceNet pool release begin','Native SceNet pool release returned','Java NATIVEPRNG invoke']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name];require(len(found)==1,'Missing/repeated native network stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Native network initialization/DNS/release order')
    require(not any(event.get('javaStage')=='Java DNS skipped after native network setup failure' for event in operations),'DNS was skipped')


_before_module_net_summary=network_summary
def network_summary(value):
    require(type(value) is dict and type(value.get('nativeNet')) is dict,'Missing module setup')
    previous=dict(value);net=dict(value['nativeNet']);extra={}
    for key in ('moduleCode','moduleLoadInvoked','moduleLoadReturned'):
        require(key in net,'Missing module field '+key);extra[key]=net.pop(key)
    previous['nativeNet']=net;result=_before_module_net_summary(previous)
    require(native.number(extra['moduleCode']) and type(extra['moduleLoadInvoked']) is bool and type(extra['moduleLoadReturned']) is bool,'Module field types')
    result['nativeNet'].update(extra);return result

_before_module_net_validation=validate_network_success
def validate_network_success(row,operations):
    _before_module_net_validation(row,operations)
    net=network_summary(row['networkPrerequisites'])['nativeNet']
    require(net['moduleCode']==0 and net['moduleLoadInvoked'] and net['moduleLoadReturned'],'Network module load failed')
    names=['Native OS random device returned','Native SceNet module load begin','Native SceNet module load code 0','Native SceNet initialization begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name];require(len(found)==1,'Missing/repeated module stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Network module must precede initialization')


_before_application_dns_summary=network_summary
def network_summary(value):
    require(type(value) is dict and 'applicationDns' in value,'Missing application DNS')
    previous=dict(value);policy=previous.pop('applicationDns');result=_before_application_dns_summary(previous)
    fields={'code','configured','overrideActive','wrapperCalls','overrideCalls','realCalls','gaiCalls','gaiReturned','gaiSuccesses','lastGaiCode','lastGaiErrno','primary','secondary'}
    require(type(policy) is dict and set(policy)==fields,'Application DNS fields')
    for key in fields-{'configured','primary','secondary'}:require(native.number(policy[key],-2**31,2**31-1),'Application DNS integer '+key)
    require(type(policy['configured']) is bool and type(policy['primary']) is str and type(policy['secondary']) is str and len(policy['primary'])<=15 and len(policy['secondary'])<=15,'Application DNS scalar fields')
    result['applicationDns']=policy;return result

_before_application_dns_validation=validate_network_success
def validate_network_success(row,operations):
    _before_application_dns_validation(row,operations)
    p=network_summary(row['networkPrerequisites'])['applicationDns']
    require(p['code']==0 and p['configured'] and p['overrideActive']==1 and p['primary']=='192.168.1.1' and p['secondary']=='','Selected application DNS was not configured')
    require(p['wrapperCalls']==p['overrideCalls']>=1 and p['realCalls']==0 and p['gaiCalls']==p['gaiReturned']>=1 and 1<=p['gaiSuccesses']<=p['gaiCalls'],'Application DNS did not serve real resolver calls')
    names=['Application DNS configuration begin','Application DNS configuration code 0','Native SceNet module load begin','Java DNS invoke','Java DNS returned','Application DNS summary code 0 active 1 override %d real 0 gai %d returned %d success %d'%(p['overrideCalls'],p['gaiCalls'],p['gaiReturned'],p['gaiSuccesses']),'Java NETWORK prerequisites end']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name];require(len(found)==1,'Missing/repeated application DNS stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'Application DNS stage order')
    begins=[i for i,event in enumerate(operations) if event.get('javaStage')=='Application getaddrinfo begin'];ends=[]
    for i,event in enumerate(operations):
        match=re.fullmatch(r'Application getaddrinfo returned code (-?[0-9]+) errno ([0-9]+)',event.get('javaStage',''))
        if match:ends.append((i,int(match[1]),int(match[2])))
    require(len(begins)==len(ends)==p['gaiCalls'] and all(positions[3]<a<b<positions[4] for a,(b,code,err) in zip(begins,ends)),'Application getaddrinfo invocation order/count')
    require(sum(code==0 for i,code,err in ends)==p['gaiSuccesses'] and (ends[-1][1],ends[-1][2])==(p['lastGaiCode'],p['lastGaiErrno']),'Application getaddrinfo results mismatch')


def validate_ec_success(row,operations):
    value=management_summary(row['javaEc'])
    require(value['code']==0 and value['result']==26 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']=='','EC provider did not complete')
    names=['Java NETWORK prerequisites end','Java EC local frame begin','Java EC invoke','Java EC returned','Java EC local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name]
        require(len(found)==1,'Missing/repeated EC stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'EC stage order')


def tls_summary(value):
    fields={'code','result','checks','invoked','returned','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered','checkpoints','checkpointError','exceptionType'}
    require(type(value) is dict and set(value)==fields,'TLS result fields')
    for key in ('code','result','checks','checkpoints'):require(native.number(value[key]),'TLS result integer '+key)
    for key in fields-{'code','result','checks','checkpoints','exceptionType'}:require(type(value[key]) is bool,'TLS result boolean '+key)
    text=value['exceptionType'];require(type(text) is str and len(text)<128 and all(c.isascii() and (c.isalnum() or c in '.$_') for c in text),'TLS exception type')
    return value

def validate_tls_success(row,operations):
    v=tls_summary(row['javaTls'])
    require(v['code']==0 and v['result']==127 and v['checks']==53 and v['checkpoints']==15 and not v['checkpointError'] and v['exceptionType']=='','TLS scenarios did not complete')
    require(all(v[key] for key in ('invoked','returned','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered')),'TLS frame/registration cleanup failed')
    names=['Java EC local frame end','Java TLS local frame begin','Java TLS checkpoint registered','Java TLS invoke']+['Java TLS checkpoint '+str(n) for n in range(1,16)]+['Java TLS returned','Java TLS checkpoint unregistered','Java TLS local frame end','Zero DestroyJavaVM begin']
    positions=[]
    for name in names:
        found=[i for i,event in enumerate(operations) if event.get('javaStage')==name];require(len(found)==1,'Missing/repeated TLS stage '+name);positions.append(found[0])
    require(positions==sorted(positions),'TLS stage order')
    actual=[event['javaStage'] for event in operations if event.get('javaStage','').startswith('Java TLS checkpoint ') and event['javaStage'] not in ('Java TLS checkpoint registered','Java TLS checkpoint unregistered')]
    require(actual==['Java TLS checkpoint '+str(n) for n in range(1,16)],'Unexpected TLS checkpoint')

if __name__ == '__main__':
    raise SystemExit(main())
