"""Read project-only156 evidence. Return-home alone never proves a title screen."""
from datetime import datetime,timezone
from ftplib import FTP
from pathlib import Path
import argparse,hashlib,importlib.util,json,re,time
ROOT=Path(__file__).resolve().parents[3];REMOTE='/data/ps4java/gpu-probe';CAP=8*1024*1024
_spec=importlib.util.spec_from_file_location('game_previous_typed_blocks',ROOT/'native/gpu/window-delivery-v154/record.py')
previous=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(previous)
GAME_FIELDS={'code','preflightFiles','expectedPreflightFiles','invoked','returned','result','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered','phase','phaseError','vmExitHookCalled','vmExitCode','submitted','acknowledged','videoOpened','videoClosed','videoErrors','exceptionType','demo','authenticated','nativePlay'}
def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=digest)
def strict(data):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError('Duplicate JSON key')
            result[k]=v
        return result
    return json.loads(data.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
def identity(value,delivery,run):
    for k,v in dict(schema=1,appVersion='1.63',probe='native-java-gpu-window-v163',buildId=delivery['buildId'],runId=run,
        driverArchiveSha256=delivery['driverArchive']['sha256'],eglArchiveSetSha256=delivery['eglArchiveSetSha256'],faultRecordAppVersion='1.63').items():
        if value.get(k)!=v or type(value[k]) is not type(v):raise ValueError('Run identity mismatch: '+k)
def game_verified(row):
    if type(row) is not dict or set(row)!=GAME_FIELDS:return False
    bools={'invoked','returned','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered','phaseError','vmExitHookCalled','demo','authenticated','nativePlay'}
    if any(type(row[k]) is not bool for k in bools):return False
    if any(type(row[k]) is not int for k in GAME_FIELDS-bools-{'exceptionType'}):return False
    return (row['code']==0 and row['preflightFiles']==row['expectedPreflightFiles']==48 and row['phase']==5
        and row['invoked'] and not row['returned'] and row['result']==-1 and row['localFramePushed'] and not row['localFramePopped']
        and row['checkpointRegistered'] and not row['checkpointUnregistered'] and not row['phaseError']
        and row['vmExitHookCalled'] and row['vmExitCode']==0 and row['submitted']==row['acknowledged']>=5
        and row['videoOpened']==row['videoClosed']>=1 and row['videoErrors']==0 and row['exceptionType']==''
        and row['demo'] and not row['authenticated'] and not row['nativePlay'])
def durability_verified(value):
    return type(value) is dict and set(value)=={'code','result','invoked','returned','localFramePushed','localFramePopped','exceptionType'} and type(value['code']) is int and value['code']==0 and type(value['result']) is int and value['result']==39 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']==''

def interactive_verified(value,game):
    fields={'mode','automaticMenuExit','gameplayDeadlineEnabled','renderLoopObserved','frameCompletions','firstFrameMs','firstTitleMs','worldAndPlayerObserved','worldClearedObserved','keyEvents','mouseEvents','scrollEvents','videoOutAckInference'}
    flags={'automaticMenuExit','gameplayDeadlineEnabled','renderLoopObserved','worldAndPlayerObserved','worldClearedObserved','videoOutAckInference'}
    if type(value) is not dict or set(value)!=fields or value['mode']!='interactive':return False
    if any(type(value[k]) is not bool for k in flags):return False
    if any(type(value[k]) is not int or value[k]<0 for k in fields-flags-{'mode'}):return False
    if value['automaticMenuExit'] or value['gameplayDeadlineEnabled'] or value['videoOutAckInference'] or not value['renderLoopObserved'] or value['frameCompletions']<5:return False
    if type(game) is not dict or set(game)!=GAME_FIELDS:return False
    bools={'invoked','returned','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered','phaseError','vmExitHookCalled','demo','authenticated','nativePlay'}
    if any(type(game[k]) is not bool for k in bools):return False
    if any(type(game[k]) is not int for k in GAME_FIELDS-bools-{'exceptionType'}):return False
    return game['code']==0 and game['preflightFiles']==game['expectedPreflightFiles']==48 and game['phase'] in (3,4,5) and game['invoked'] and not game['returned'] and game['result']==-1 and game['localFramePushed'] and not game['localFramePopped'] and game['checkpointRegistered'] and not game['checkpointUnregistered'] and not game['phaseError'] and game['vmExitHookCalled'] and game['vmExitCode']==0 and game['submitted']>=5 and game['videoOpened']==game['videoClosed']>=1 and game['videoErrors']==0 and game['exceptionType']=='' and game['demo'] and not game['authenticated'] and not game['nativePlay']


def world_io_verified(value):
    fields={'code','result','invoked','returned','localFramePushed','localFramePopped','exceptionType'}
    return type(value) is dict and set(value)==fields and type(value['code']) is int and value['code']==0 and type(value['result']) is int and value['result']==57 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']==''

def callback_verified(value):
    return type(value) is dict and set(value)=={'calls','restored','mismatches'} and all(type(value[k]) is int for k in value) and value==dict(calls=1,restored=1,mismatches=0)

def socket_verified(value):
    try:
        row=previous.management_summary(value)
        return row['code']==0 and row['result']==35 and row['exceptionType']=='' and all(row[k] for k in ('invoked','returned','localFramePushed','localFramePopped'))
    except (KeyError,ValueError,TypeError,AttributeError):return False

def previous_groups_verified(value):
    try:
        for name in ('javaManagement','javaXml','javaSelector','javaTcp','javaOptions','javaAudioFormat','javaZipfs','javaMinecraftEntry','javaEc'):
            row=previous.management_summary(value.get(name))
            if row['exceptionType'] or not all(row[k] for k in ('invoked','returned','localFramePushed','localFramePopped')):return False
        for name,validator in [('minecraftLibraries',previous.minecraft_summary),('minecraftSupport',previous.support_summary),('nioFilesystem',previous.nio_summary),('javaTls',previous.tls_summary)]:
            row=validator(value.get(name))
            if row['exceptionType'] or not all(row[k] for k in ('invoked','returned','localFramePushed','localFramePopped')):return False
            if any(row.get('failureTypes',[])):return False
        previous.network_summary(value.get('networkPrerequisites'))
    except (ValueError,KeyError,TypeError):return False
    for name,checks in [('javaManagement',19),('javaXml',16),('javaSelector',40),('javaTcp',32),('javaOptions',41),('javaAudioFormat',32),('javaZipfs',32),('javaMinecraftEntry',8),('javaEc',26)]:
        row=value.get(name,{})
        if row.get('code')!=0 or row.get('result')!=checks or row.get('returned') is not True:return False
    for name,mask,checks in [('minecraftLibraries',255,41),('minecraftSupport',63,35)]:
        row=value.get(name,{})
        if row.get('code')!=0 or row.get('result')!=mask or row.get('checks')!=checks:return False
    tls=value.get('javaTls',{})
    if not (tls.get('code')==0 and tls.get('result')==127 and tls.get('checks')==53 and tls.get('checkpoints')==15 and not tls.get('checkpointError') and tls.get('returned') is True):return False
    nio=value.get('nioFilesystem',{})
    if not(nio.get('code')==0 and nio.get('mask')==7 and nio.get('directoryChecks')==7 and nio.get('streamChecks')==20 and nio.get('cryptoChecks')==8):return False
    network=value.get('networkPrerequisites',{})
    if not(network.get('code')==0 and network.get('dns',{}).get('result')==8 and network.get('nativePrng',{}).get('result')==12):return False
    # The existing GL/window/image/audio fixtures have their actual full result
    # blocks retained. Do not infer them from a title-screen callback.
    for name in ('javaWindow','javaStb','javaAudio'):
        row=value.get(name,{})
        if row.get('code')!=0:return False
        if name=='javaAudio':
            if row.get('callReturned') is not True or row.get('resultVerified') is not True:return False
        elif not (row.get('result')==511 and row.get('returned') is True and row.get('errors')==row.get('lastPending')==0
                  and row.get('submitted')==row.get('acknowledged')==(5 if name=='javaWindow' else 3)
                  and row.get('opened')==row.get('closed') and row.get('opened',0)>=1):return False
    return True


DIRECT_FIELDS={'auditCode','auditBytes','initialZeroVerified','patternVerified','resetVerified','partialTrimVerified','auditPhysicalReleased','configured','allocations','maps','protects','unmaps','releases','heldBytes','peakHeldBytes','liveRegions','quarantinedRegions','zeroedBytes','logicalUncommittedBytes','lastError','lastNativeCode','firstNativeError','firstNativeOperation','jitExecutableHeap'}
def direct_verified(row):
    if type(row) is not dict or set(row)!=DIRECT_FIELDS:return False
    bools={'initialZeroVerified','patternVerified','resetVerified','partialTrimVerified','auditPhysicalReleased','configured','jitExecutableHeap'}
    if any(type(row[k]) is not bool for k in bools):return False
    if any(type(row[k]) is not int for k in DIRECT_FIELDS-bools):return False
    if not all(row[k] for k in bools-{'jitExecutableHeap'}) or row['jitExecutableHeap']:return False
    if not(row['auditCode']==0 and row['auditBytes']==1073741824 and row['quarantinedRegions']==0 and row['firstNativeError']==0 and row['firstNativeOperation']==0):return False
    # The original game exits the process before DestroyJavaVM; its live heap
    # remains owned until process teardown, which is not claimed as an observed release.
    if not(0<=row['heldBytes']<=row['peakHeldBytes']<=1610612736 and row['peakHeldBytes']>=1073741824 and 0<=row['liveRegions']<=8):return False
    return row['allocations']>=2 and row['maps']>=2 and row['protects']>=5 and row['unmaps']>=3 and row['releases']>=1 and row['zeroedBytes']>=2147483648 and row['logicalUncommittedBytes']>=1073741824

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--host',default='192.168.1.18');parser.add_argument('--port',type=int,default=2121)
    parser.add_argument('--run');parser.add_argument('--user-saw-title',action='store_true');parser.add_argument('--normal-exit-confirmed',action='store_true');args=parser.parse_args()
    deliverypath=ROOT/'artifacts/gpu-window-delivery-1.63.json';delivery=json.loads(deliverypath.read_text());assert delivery['transferVerified'] and delivery['appVersion']=='1.63'
    assert binding(delivery['packageReport']['path'])==delivery['packageReport'] and binding(delivery['receiver']['path'])==delivery['receiver']==binding(__file__)
    out=Path('D:/PS4-Java-Builds/minecraft-console-1.63')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    error_name='hs_err_gpu1.63.log'
    files={};rows=[];pattern=re.compile(r'v163-([0-9]{1,20})-(trace\.jsonl|summary\.json|fault\.json|driver\.log|minecraft-exit\.json|minecraft\.log|memory\.jsonl|telemetry\.jsonl|pregame\.json)')
    class_pattern=re.compile(r'v163-'+re.escape(delivery['buildId'])+r'-([0-9]{1,20})-class-load\.log')
    if args.run and not re.fullmatch(r'[0-9]{1,20}',args.run):raise ValueError('Run ID bounds')
    with FTP(timeout=20) as ftp:
        ftp.connect(args.host,args.port);ftp.login();ftp.cwd(REMOTE);ftp.voidcmd('TYPE I')
        names=ftp.nlst();assert len(names)<=4096
        for name in sorted(Path(n).name for n in names):
            match=pattern.fullmatch(name) or class_pattern.fullmatch(name)
            if not match and name!=error_name:continue
            if match and args.run and match[1]!=args.run:continue
            copies=[]
            for iteration in range(2):
                size=ftp.size(name);limit=64*1024*1024 if class_pattern.fullmatch(name) else CAP;assert type(size) is int and 0<=size<=limit,(name,size,limit)
                data=bytearray();deadline=time.monotonic()+60
                def append(block):
                    if len(data)+len(block)>size or time.monotonic()>deadline:raise ValueError('Read bounds')
                    data.extend(block)
                ftp.retrbinary('RETR '+REMOTE+'/'+name,append,blocksize=65536);assert len(data)==size;copies.append(bytes(data))
            if copies[0]!=copies[1]:raise ValueError('Run still changing: '+name)
            file=out/name;file.write_bytes(copies[0]);rows.append(binding(file));files[name]=copies[0]
    runs=sorted({m[1] for n in files if (m:=pattern.fullmatch(n))},key=int);results=[]
    for run in runs:
        before_count=len(results)
        memory=[strict(line) for line in files.get('v163-'+run+'-memory.jsonl',b'').splitlines()]
        fatal=files.get(error_name,b'').decode('utf-8',errors='replace')
        fatal_associated=delivery['buildId']+'-'+run+'-class-load.log' in fatal
        fatal_head=[line for line in fatal.splitlines()[:28] if line.startswith('#') and ('failed' in line or 'Error' in line or 'fatal' in line)] if fatal_associated else []
        prefix='v163-'+run;trace=files.get(prefix+'-trace.jsonl',b'');lines=trace.splitlines()
        if not lines:raise ValueError('Trace missing')
        identity(strict(lines[0]),delivery,run);events=[strict(line) for line in lines[1:]]
        for name in ('pregame.json','summary.json','minecraft-exit.json'):
            if prefix+'-'+name not in files:continue
            value=strict(files[prefix+'-'+name]);identity(value,delivery,run)
            if name=='minecraft-exit.json' and value.get('status')!='actual_jvm_exit_hook':raise ValueError('Exit record type')
            game=value.get('minecraftStartup');fault=files.get(prefix+'-fault.json')
            ordered=['Minecraft complete input preflight begin','Minecraft complete input preflight passed','Minecraft isolated Java bridge invoke','Minecraft launch inputs opened','Minecraft actual Main invoked','Minecraft actual render loop observed','Minecraft actual title screen stable','Minecraft normal stop requested','Minecraft JVM exit hook invoked']
            stages=[e.get('javaStage') for e in events];positions=[stages.index(n) if stages.count(n)==1 else -1 for n in ordered]
            stage_ok=-1 not in positions and positions==sorted(positions)
            log=files.get(prefix+'-minecraft.log',b'').decode('utf-8',errors='replace')
            game_log_ok='REAL_MINECRAFT actual_title_screen_stable_no_loading_overlay' in log and 'REAL_MINECRAFT normal_client_stop_requested' in log and 'Stopping!' in log
            final=events[-1] if events else None
            session=value.get('interactiveSession');interactive_ok=interactive_verified(session,game)
            native_title=world_io_verified(value.get('javaWorldIo')) and durability_verified(value.get('javaDurability')) and callback_verified(value.get('nativeCallbackScope')) and socket_verified(value.get('javaSocket')) and direct_verified(value.get('gameDirectHeap')) and interactive_ok and 'REAL_MINECRAFT actual_title_first_seen_no_loading_overlay' in log and 'Stopping!' in log and 'diagnostic_normal_client_stop_requested' not in log and fault==b'' and previous_groups_verified(value)
            exit_ok=value.get('requestedExitCode')==0 and final==dict(operation='shell-exit-request',stage=6,code=0)
            accepted=native_title and exit_ok and args.user_saw_title and args.normal_exit_confirmed
            results.append(dict(runId=run,record=name,status='native_demo_title_and_exit_verified' if accepted else 'real_startup_evidence_pending_or_blocked',
                interactiveSession=session,interactiveCompleted=interactive_ok,worldAndPlayerObserved=bool(session and session.get('worldAndPlayerObserved') is True),nativeGameplayVerified=False,minecraftStartup=game,gameDirectHeap=value.get('gameDirectHeap'),directHeapVerified=direct_verified(value.get('gameDirectHeap')),priorWorkloadVerified=previous_groups_verified(value),nativeTitleEvidence=native_title,
                normalExitTrace=exit_ok,userSawActualTitle=args.user_saw_title,userConfirmedNormalReturn=args.normal_exit_confirmed,
                nativeTitleVerified=accepted,nativePlay=False,actual=value,lastTraceRecord=final,
                worldIoVerified=world_io_verified(value.get('javaWorldIo')),javaWorldIo=value.get('javaWorldIo'),profileCpuWallCalls=value.get('profileCpuWallCalls'),executionPermissionProbe=value.get('executionPermissionProbe'),durabilityVerified=durability_verified(value.get('javaDurability')),javaDurability=value.get('javaDurability'),memoryEvents=memory,associatedFatalError=fatal_associated,fatalDetails=fatal_head,callbackScopeVerified=callback_verified(value.get('nativeCallbackScope')),socketVerified=socket_verified(value.get('javaSocket')),gameLogTail=log.splitlines()[-80:],lastJavaStages=[s for s in stages if s][-25:]))
        if len(results)==before_count:
            stages=[event.get('javaStage') for event in events]
            results.append(dict(runId=run,record='trace_only',status='incomplete_startup_no_summary_or_game_exit',nativeTitleEvidence=False,nativeTitleVerified=False,minecraftStartup=None,lastJavaStages=[stage for stage in stages if stage][-25:],lastTraceRecords=events[-30:],memoryEvents=memory,associatedFatalError=fatal_associated,fatalDetails=fatal_head,nativePlay=False))
    result=dict(schema=1,status='project_console_records_preserved_and_evaluated',delivery=binding(deliverypath),packageSha256=delivery['package']['sha256'],
        buildId=delivery['buildId'],receiver=binding(__file__),files=rows,runs=results,consoleTested=bool(results),nativePlay=False)
    report=out/'console-receipt.json';report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(report=str(report),runs=[{k:r[k] for k in ('runId','status','nativeTitleEvidence','nativeTitleVerified','minecraftStartup','lastJavaStages')} for r in results])),flush=True)

if __name__=='__main__':main()
