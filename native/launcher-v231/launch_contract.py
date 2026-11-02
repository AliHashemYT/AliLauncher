"""Bind the native game preflight to the exact packaged runtime inputs."""
from pathlib import Path
import json,re
from common import ROOT,bind

ROW=re.compile(r'\{"([^"]+)",\s*(\d+)ULL,\s*"([0-9a-f]{64})"\}')
ENGINE_RECEIPT=ROOT/'artifacts/native-launcher-build-2.27-v8.json'

def rows(text):
    return [dict(path=p,bytes=int(n),sha256=h) for p,n,h in ROW.findall(text)]

def prepare(base,out):
    engine=json.loads(ENGINE_RECEIPT.read_text(encoding='utf8'))
    old=Path(engine['objects']['session']['path']).parent
    assert bind(old/'session.o')==engine['objects']['session']
    original=(old/'minecraft_inputs.h').read_text(encoding='utf8')
    before=rows(original)
    assert len(before)==15 and before[13]['path']=='/app0/runtime/ps4-real-minecraft-launch.jar'
    changes=[]
    def replace(m):
        path,n,h=m.groups()
        assert path.startswith('/app0/'), 'Only immutable package inputs belong in this contract'
        row=base['minecraftLaunchPayloads'][path.removeprefix('/app0/')]
        assert bind(row['path'])==row, 'Runtime source changed: '+path
        if int(n)!=row['bytes'] or h!=row['sha256']:
            changes.append(dict(index=len(rows(original[:m.start()])),path=path,
                before=dict(bytes=int(n),sha256=h),after=dict(bytes=row['bytes'],sha256=row['sha256'])))
        return '{"'+path+'",'+str(row['bytes'])+'ULL,"'+row['sha256']+'"}'
    generated=ROW.sub(replace,original)
    # This repair changes the bridge expectation only. Refuse unrelated drift.
    assert [r['index'] for r in changes]==[13], changes
    (out/'minecraft_inputs.h').write_text(generated,encoding='utf8')
    (out/'launch_profile.h').write_bytes((old/'launch_profile.h').read_bytes())
    (out/'session.cpp').write_bytes((old/'session.cpp').read_bytes())
    assert rows(generated)[0:13]==before[0:13] and rows(generated)[14:]==before[14:]
    return dict(schema=1,baseline=bind(ENGINE_RECEIPT),baselineHeader=bind(old/'minecraft_inputs.h'),
        baselineSessionSource=bind(old/'session.cpp'),sessionSource=bind(out/'session.cpp'),
        header=bind(out/'minecraft_inputs.h'),profile=bind(out/'launch_profile.h'),
        changes=changes,inputs=rows(generated),hashVerificationDisabled=False)

def validate_package(contract,root):
    assert bind(contract['header']['path'])==contract['header']
    assert rows(Path(contract['header']['path']).read_text(encoding='utf8'))==contract['inputs']
    checked=[]
    for row in contract['inputs']:
        p=Path(root)/row['path'].removeprefix('/app0/')
        actual=bind(p)
        assert actual['bytes']==row['bytes'] and actual['sha256']==row['sha256'],row['path']
        checked.append(dict(target=row['path'],bytes=actual['bytes'],sha256=actual['sha256']))
    return checked
