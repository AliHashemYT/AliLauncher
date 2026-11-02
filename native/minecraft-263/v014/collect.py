"""AliLauncher — created and maintained by AliHashemYT.

One-session read-only FTP collection for exactly the expected 0.14 build.
Only bounded /data/ps4java/port263 diagnostics are inspected. Account stores,
worlds, launcher logs and unrelated applications are never traversed/read.
"""
import sys,re
from pathlib import Path
from ftplib import FTP

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,bind,json,output,report

REMOTE='/data/ps4java/port263'
MAX_BYTES=32*1024*1024
MAX_FILE=4*1024*1024
MAX_HEADER_TRACE=256*1024
MAX_FILES=64
MAX_LISTING=4096
PARENT=re.compile(r'j25-([0-9]+)-(trace\.jsonl|native-startup\.jsonl|summary\.json|timeout\.json|vm\.log|java\.log|hs-error\.log|fault\.jsonl|startup\.log(?:\.[01])?)')
CHILD=re.compile(r'sdl-([0-9]+)-(trace\.jsonl|summary\.json|fault\.json|stack\.jsonl|driver\.log|error\.log)')
HEADER=re.compile(r'(?:j25-[0-9]+-(?:trace|native-startup)|sdl-[0-9]+-trace)\.jsonl')


class BoundsError(Exception):pass


def collect_from_ftp(ftp,build,out):
    assert build['appVersion']=='0.14' and isinstance(build['buildId'],str) and build['buildId']
    expected=build['buildId'];files=[];errors=[];received=0;cache={};headers={}
    listing=ftp.nlst(REMOTE)
    if len(listing)>MAX_LISTING:raise BoundsError('diagnostic directory listing exceeds bound')
    names=set()
    for value in listing:
        if not isinstance(value,str):continue
        name=value.rsplit('/',1)[-1]
        if value not in [name,REMOTE+'/'+name]:continue
        if PARENT.fullmatch(name) or CHILD.fullmatch(name):names.add(name)

    def fetch(name,limit):
        nonlocal received
        remote=REMOTE+'/'+name;size=ftp.size(remote)
        if size is None or not isinstance(size,int) or size<0 or size>limit:raise BoundsError('file size exceeds diagnostic bound')
        if received+size>MAX_BYTES:raise BoundsError('collection byte budget exceeded')
        data=bytearray()
        def consume(block):
            nonlocal received
            if len(data)+len(block)>limit or received+len(block)>MAX_BYTES:raise BoundsError('growing diagnostic exceeds byte budget')
            data.extend(block);received+=len(block)
        ftp.retrbinary('RETR '+remote,consume,64*1024)
        stable=ftp.size(remote)==size==len(data)
        return bytes(data),stable

    # Read complete, small trace files to keep the single FTP control session
    # synchronized; do not abort RETR after reading only its first packet.
    for name in sorted(names):
        if not HEADER.fullmatch(name):continue
        size=ftp.size(REMOTE+'/'+name)
        if size is None or size>MAX_HEADER_TRACE:
            errors.append(dict(file=name,stage='header',reason='header_trace_size_bound'));continue
        data,stable=fetch(name,MAX_HEADER_TRACE)
        try:first=json.loads(data.splitlines()[0].decode('utf8'))
        except (ValueError,IndexError,UnicodeDecodeError):continue
        if not isinstance(first,dict) or first.get('buildId')!=expected:continue
        match=PARENT.fullmatch(name) or CHILD.fullmatch(name)
        if first.get('runId')!=match[1] or first.get('appVersion')!='0.14':
            errors.append(dict(file=name,stage='header',reason='header_identity_mismatch'));continue
        cache[name]=(data,stable);headers[name]=first

    parent_ids={PARENT.fullmatch(n)[1] for n in headers if PARENT.fullmatch(n)}
    child_ids={CHILD.fullmatch(n)[1] for n,h in headers.items() if CHILD.fullmatch(n) and h.get('parentRunId') in parent_ids}
    selected=[]
    for name in sorted(names):
        p=PARENT.fullmatch(name);s=CHILD.fullmatch(name)
        if (p and p[1] in parent_ids) or (s and s[1] in child_ids):selected.append(name)
    if len(selected)>MAX_FILES:
        raise BoundsError('matching diagnostic file count exceeds bound')
    for name in selected:
        if name in cache:data,stable=cache[name]
        else:
            size=ftp.size(REMOTE+'/'+name)
            if size is None or size>MAX_FILE:
                errors.append(dict(file=name,stage='selected',reason='file_size_bound'));continue
            data,stable=fetch(name,MAX_FILE)
        path=out/name;path.write_bytes(data)
        files.append(dict(remote=REMOTE+'/'+name,local=bind(path),stable=stable))
    return dict(schema=1,readOnly=True,expectedBuildId=expected,appVersion='0.14',outputDirectory=str(out),
        credentialStorageExcluded=True,worldsExcluded=True,singleFtpSession=True,collectionComplete=True,
        limits=dict(totalBytes=MAX_BYTES,fileBytes=MAX_FILE,headerTraceBytes=MAX_HEADER_TRACE,files=MAX_FILES),
        bytesTransferredIncludingHeaderScans=received,parentRunIds=sorted(parent_ids),childRunIds=sorted(child_ids),files=files,errors=errors)


def selftest():
    import tempfile
    expected='synthetic-collector-only'
    def data(header):return (json.dumps(header)+'\n').encode()
    class Fake:
        def __init__(self,store):self.store=store;self.calls=[]
        def nlst(self,path):assert path==REMOTE;return list(self.store)+[REMOTE+'/../accounts.json',REMOTE+'/account-public.ini','/data/ps4java/launcher/v1/accounts.json']
        def size(self,path):assert path.startswith(REMOTE+'/');self.calls.append(('size',path));return len(self.store[path])
        def retrbinary(self,cmd,callback,blocksize):
            assert cmd.startswith('RETR '+REMOTE+'/');path=cmd[5:];self.calls.append(('read',path));callback(self.store[path])
    h=dict(buildId=expected,appVersion='0.14',runId='123')
    child=dict(buildId=expected,appVersion='0.14',runId='456',parentRunId='123')
    store={REMOTE+'/j25-123-native-startup.jsonl':data(h),REMOTE+'/j25-123-trace.jsonl':data(h),REMOTE+'/j25-123-summary.json':b'{}',
        REMOTE+'/sdl-456-trace.jsonl':data(child),REMOTE+'/sdl-456-summary.json':b'{}',
        REMOTE+'/j25-999-trace.jsonl':data(dict(h,buildId='other',runId='999')),REMOTE+'/j25-999-java.log':b'UNRELATED_NOT_READ',
        REMOTE+'/sdl-777-trace.jsonl':data(dict(child,runId='777',parentRunId='999')),REMOTE+'/sdl-777-driver.log':b'UNRELATED_NOT_READ'}
    with tempfile.TemporaryDirectory(prefix='ali-v014-collector-') as directory:
        f=Fake(store);result=collect_from_ftp(f,dict(appVersion='0.14',buildId=expected),Path(directory))
        assert result['parentRunIds']==['123'] and result['childRunIds']==['456']
        assert len(result['files'])==5 and not result['errors']
        assert all('accounts' not in p and 'account-public' not in p and 'launcher/v1' not in p for _,p in f.calls)
        assert not any(n=='read' and p.endswith(('j25-999-java.log','sdl-777-driver.log')) for n,p in f.calls)
        assert len(list(Path(directory).iterdir()))==5
    with tempfile.TemporaryDirectory(prefix='ali-v014-collector-bounds-') as directory:
        large=dict(store);large[REMOTE+'/j25-123-summary.json']=b'X'*(MAX_FILE+1)
        large[REMOTE+'/j25-888-trace.jsonl']=b'X'*(MAX_HEADER_TRACE+1)
        f=Fake(large);result=collect_from_ftp(f,dict(appVersion='0.14',buildId=expected),Path(directory))
        assert {x['reason'] for x in result['errors']}=={'header_trace_size_bound','file_size_bound'}
        assert not any(n=='read' and p.endswith(('j25-123-summary.json','j25-888-trace.jsonl')) for n,p in f.calls)
    class TooMany(Fake):
        def nlst(self,path):return [REMOTE+'/j25-123-trace.jsonl']*(MAX_LISTING+1)
    class Growing(Fake):
        def retrbinary(self,cmd,callback,blocksize):callback(b'X'*(MAX_HEADER_TRACE+1))
    for fake in [TooMany(store),Growing(store)]:
        with tempfile.TemporaryDirectory(prefix='ali-v014-collector-reject-') as directory:
            try:collect_from_ftp(fake,dict(appVersion='0.14',buildId=expected),Path(directory))
            except BoundsError:pass
            else:raise AssertionError('Unbounded diagnostic input accepted')
    print('COLLECTOR_REFERENCE_OK synthetic_only=1 selected_files=5 bounds_scenarios=3 unrelated_payload_reads=0 account_reads=0')
    report('minecraft263-collector-reference-v014.json',dict(schema=1,status='PC_synthetic_readonly_bounded_collector_checks_passed',
        source=bind(__file__),selectedFixtureFiles=5,boundsScenarios=3,accountReads=0,unrelatedPayloadReads=0,ftpExecuted=False,physicalPs4Executed=False))


def main():
    bp=ROOT/'artifacts/java25-lwjgl343-build-v014.json';b=json.loads(bp.read_text(encoding='utf8'));out=output('minecraft263-console-v014')
    try:
        with FTP(timeout=20) as f:
            f.connect('192.168.1.15',2121);f.login();f.voidcmd('TYPE I')
            result=collect_from_ftp(f,b,out)
    except Exception as error:
        # Preserve already downloaded project diagnostics on a broken FTP
        # session. Never describe a partial collection as complete/stable.
        partial=[dict(remote=REMOTE+'/'+p.name,local=bind(p),stable=False) for p in out.iterdir()
            if p.is_file() and (PARENT.fullmatch(p.name) or CHILD.fullmatch(p.name))]
        result=dict(schema=1,readOnly=True,expectedBuildId=b['buildId'],appVersion='0.14',outputDirectory=str(out),
            credentialStorageExcluded=True,worldsExcluded=True,singleFtpSession=True,collectionComplete=False,files=partial,
            errors=[dict(stage='collection',reason=type(error).__name__)])
    result['build']=bind(bp)
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    report('minecraft263-console-collection-v014.json',result)


if __name__=='__main__':
    selftest() if '--selftest' in sys.argv else main()
