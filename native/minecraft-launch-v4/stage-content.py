"""Stage only verified project game inputs over one FTP connection.

No console input/control or system/account/firmware changes. Existing differing
files are retained and reported; uploads use a temporary name then rename.
"""
from datetime import datetime,timezone
from ftplib import FTP, error_perm
from pathlib import Path, PurePosixPath
import argparse,hashlib,importlib.util,json,time,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('mc_stage_inputs',ROOT/'native/minecraft-launch-v1/prepare.py');prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(prepare)
binding=prepare.binding
BASE='/data/ps4java/minecraft-1.20.1'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--host',default='192.168.1.18');parser.add_argument('--port',type=int,default=2121);args=parser.parse_args()
    target=ROOT/'artifacts/minecraft-launch-content-delivery-v1.json';assert not target.exists()
    prepared=json.loads(args.inputs.read_text());assert prepared['assetsComplete'] and len(prepared['assetFiles'])==prepared['assetObjectCount']==3575
    out=Path('D:/PS4-Java-Builds/minecraft-launch-content-delivery-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    config=out/'launch.properties';logging=out/'game-log4j2.xml';options=out/'options.txt'
    fields={'mode':'official-demo','version':'1.20.1','client':prepared['clientTarget'],'gameDir':BASE+'/game',
        'assetsDir':BASE+'/assets','library.count':str(len(prepared['libraries'])),'deadline.seconds':'780',
        'log4j.configuration':'/app0/runtime/minecraft/game-log4j2.xml'}
    fields.update({'library.'+str(i):row['target'] for i,row in enumerate(prepared['libraries'])})
    assert all('\n' not in v and '\r' not in v and '\\' not in v for v in fields.values())
    config.write_text(''.join(k+'='+v+'\n' for k,v in fields.items()),encoding='utf-8')
    logging.write_text('<Configuration status="WARN"><Appenders><Console name="Console" target="SYSTEM_OUT" follow="true"><PatternLayout pattern="[%d{HH:mm:ss}] [%t/%level]: %msg%n%throwable"/></Console></Appenders><Loggers><Root level="info"><AppenderRef ref="Console"/></Root></Loggers></Configuration>\n')
    options.write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:4\nmaxFps:30\nfullscreen:false\n')
    files=[dict(local=row['actual'],remote=row['target'],kind='library') for row in prepared['libraries']]
    files += [dict(local=prepared['assetIndex'],remote=BASE+'/assets/indexes/5.json',kind='asset-index')]
    for row in prepared['assetFiles']:
        local={k:row[k] for k in ('path','bytes','sha256')}
        files.append(dict(local=local,remote=BASE+'/assets/objects/'+row['sha1'][:2]+'/'+row['sha1'],kind='asset-object',officialSha1=row['sha1']))
    files += [dict(local=binding(config),remote=BASE+'/launch.properties',kind='launch-config'),
              dict(local=binding(options),remote=BASE+'/game/options.txt',kind='initial-demo-options')]
    assert len({r['remote'] for r in files})==len(files)
    for row in files:assert binding(row['local']['path'])==row['local']
    manifest=dict(schema=1,preparation=binding(args.inputs),source=binding(__file__),files=files,
        configuration=binding(config),loggingConfiguration=binding(logging),clientAlreadyInstalled=prepared['client'],clientTarget=prepared['clientTarget'],
        nativeGameRoot=BASE+'/game',nativeAssetsRoot=BASE+'/assets',nativeConfig=BASE+'/launch.properties')
    manifestpath=out/'content-manifest.json';manifestpath.write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(contentManifest=str(manifestpath),files=len(files),bytes=sum(r['local']['bytes'] for r in files))),flush=True)
    transferred=[];directories={'/'};journal=out/'transfer.jsonl'
    def ensure(ftp,directory):
        if directory in directories:return
        path=PurePosixPath(directory);ensure(ftp,str(path.parent))
        try:ftp.cwd(directory)
        except error_perm:
            ftp.mkd(directory);ftp.cwd(directory)
        directories.add(directory)
    def size(ftp,name):
        try:return ftp.size(name)
        except error_perm as e:
            if not str(e).startswith('550'):raise
            return None
    def verify(ftp,name,expected):
        digest=hashlib.sha256();count=0;deadline=time.monotonic()+90
        def receive(block):
            nonlocal count
            count+=len(block)
            if count>expected['bytes'] or time.monotonic()>deadline:raise ValueError('Readback bounds')
            digest.update(block)
        ftp.retrbinary('RETR '+name,receive,blocksize=131072)
        if count!=expected['bytes'] or digest.hexdigest()!=expected['sha256']:raise ValueError('Remote hash mismatch: '+name)
    with FTP(timeout=20) as ftp,journal.open('w') as records:
        ftp.connect(args.host,args.port);ftp.login();ftp.voidcmd('TYPE I')
        verify(ftp,prepared['clientTarget'],prepared['client'])
        for i,row in enumerate(files,1):
            remote=row['remote'];assert remote.startswith(BASE+'/') and '..' not in PurePosixPath(remote).parts
            ensure(ftp,str(PurePosixPath(remote).parent));ftp.voidcmd('TYPE I');existing=size(ftp,remote)
            if existing is not None:
                if existing!=row['local']['bytes']:raise ValueError('Existing differing file retained: '+remote)
                verify(ftp,remote,row['local']);action='reused_verified'
            else:
                temporary=remote+'.upload-'+uuid.uuid4().hex
                with Path(row['local']['path']).open('rb') as stream:ftp.storbinary('STOR '+temporary,stream,blocksize=131072)
                verify(ftp,temporary,row['local'])
                if size(ftp,remote) is not None:raise ValueError('Concurrent remote file appeared')
                ftp.rename(temporary,remote);action='uploaded_full_readback_verified'
            value=dict(remote=remote,local=row['local'],action=action)
            records.write(json.dumps(value)+'\n');records.flush();transferred.append(value)
            if i%200==0 or i==len(files):print(json.dumps(dict(verifiedFiles=i,total=len(files))),flush=True)
    result=dict(schema=1,status='all_official_game_inputs_staged_with_full_ftp_readback',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        host=args.host,port=args.port,contentManifest=binding(manifestpath),source=binding(__file__),transferJournal=binding(journal),
        files=len(transferred),bytes=sum(r['local']['bytes'] for r in files),allReadbacksVerified=True,
        clientReuploaded=False,clientFullReadbackVerified=True,consoleControlled=False,systemSettingsChanged=False,
        assetsComplete=True,gameStarted=False,nativeTitleVerified=False,packageReady=False)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),status=result['status'])),flush=True)

if __name__=='__main__':main()
