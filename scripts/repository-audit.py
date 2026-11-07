#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Audit the complete Git index and reachable history before push. Reports paths,
line numbers and rules only, never the matching credential or file content.
Complement with Gitleaks; this is not a proof that arbitrary code is safe.
"""
from pathlib import Path
import argparse,collections,hashlib,json,re,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
FORBIDDEN_EXT={'.pkg','.elf','.oelf','.self','.prx','.sprx','.bin','.o','.obj','.a','.lib','.dll','.exe','.so','.dylib','.jar','.class','.jmod','.zip','.7z','.mrpack','.mca','.mcr','.dat','.db','.log','.jsonl','.pyc','.pdb','.pfx','.p12','.pem','.key','.jks','.keystore'}
FORBIDDEN_DIR={'.deps','.lwjgl','artifacts','build','output','dist','launcher-data','logs','saves','screenshots','crash-reports','local-history','node_modules','__pycache__','.private','security-audit-local'}
RULES=[
 ('github-credential',re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,255}|github_pat_[A-Za-z0-9_]{30,255})\b')),
 ('private-key-material',re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----')),
 ('jwt-credential',re.compile(rb'\beyJ[A-Za-z0-9_-]{8,4096}\.[A-Za-z0-9_-]{10,4096}\.[A-Za-z0-9_-]{10,4096}\b')),
 ('aws-access-key',re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b')),
 ('personal-workstation-path',re.compile(rb'C:[/\\]+Users[/\\]+(?:ali[ ]hashem|ALIHAS~1)',re.I)),
 ('credential-in-url',re.compile(rb'https?://[^\s/<>"\x27:]{1,100}:[^\s/@<>"\x27]{1,150}@',re.I)),
]
def git(*args,data=None):return subprocess.run(['git',*args],cwd=ROOT,input=data,capture_output=True,check=True).stdout
def path_rules(path):
    p=Path(path);parts=set(p.parts)
    r=[]
    if parts&FORBIDDEN_DIR:r.append('excluded-directory')
    if p.suffix.lower() in FORBIDDEN_EXT:r.append('generated-game-secret-or-binary-payload')
    if p.name in ['.env','accounts.json','account-public.ini','account-storage.ini','artwork-ledger.json','agent-handoff.md'] or re.search(r'\.(?:private|local)\.',p.name):r.append('private-local-state')
    return r
def inspect(path,data):
    findings=[dict(path=path,rule=r) for r in path_rules(path)]
    if len(data)>8*1024*1024:findings.append(dict(path=path,rule='file-over-8MiB-review-bound'))
    suffix=Path(path).suffix.lower()
    if suffix in {'.png','.ttf','.jpg','.jpeg'}:
        valid=(suffix=='.png' and data.startswith(b'\x89PNG\r\n\x1a\n')) or (suffix=='.ttf' and data[:4] in [b'\x00\x01\x00\x00',b'OTTO']) or (suffix in {'.jpg','.jpeg'} and data.startswith(b'\xff\xd8\xff'))
        if not valid:findings.append(dict(path=path,rule='invalid-artwork-font-signature'))
        return findings
    if b'\0' in data:findings.append(dict(path=path,rule='unexpected-binary-content'));return findings
    for name,pattern in RULES:
        for m in pattern.finditer(data):
            # Exact synthetic rejected-URI fixture, not a file-wide exception.
            fixture=(b'https://' + b'user:pass@api.minecraftservices.com/minecraft/profile')
            if name=='credential-in-url' and re.fullmatch(r'native/launcher-v[0-9]+/auth/AuthReference.java',path) and data[m.start():].startswith(fixture) and b'AccountSession.allowed(bad)' in data:continue
            # Reviewed synthetic JWT-shaped redaction input, never obtained
            # from an account or network. Exact file AND match hashes pin this
            # exception, including its historical blob; editing the fixture or
            # putting any other token here still fails. Do not exempt a whole
            # test directory, credential rule, commit, or JWT-shaped value.
            if (name=='jwt-credential' and path=='native/launcher-v250/services/RuntimeRecoveryReference.java'
                and hashlib.sha256(data).hexdigest()=='51dce4dd842f5173d2d9139812f0eddc3c9fdd8266b4501c45700678246881eb'
                and hashlib.sha256(m.group()).hexdigest()=='f0fb40303ea0b9a003d7cbd0e3340e0ba43f8c61cb1b56982c86a89b413c1f7e'):continue
            findings.append(dict(path=path,rule=name,line=data.count(b'\n',0,m.start())+1))
    # Actual Mojang game implementations must not be confused with the tiny
    # project-authored host fixture used by three historical owner-thread tests.
    if re.search(rb'^package net\.minecraft',data,re.M):
        fixture='/reference/forge-stop/net/minecraft/server/MinecraftServer.java'
        if not(path.endswith(fixture) and b'Host-only owner fixture. Never packaged.' in data and len(data)<600):findings.append(dict(path=path,rule='minecraft-package-source-needs-license-review'))
    if re.search(rb'Decompiled (?:with|by) (?:CFR|Fern[Ff]lower|Procyon)',data):findings.append(dict(path=path,rule='decompiled-source-needs-review'))
    return findings
def blob_batch(entries):
    p=subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for oid in entries:
            p.stdin.write(oid.encode()+b'\n');p.stdin.flush();h=p.stdout.readline().split();assert len(h)==3 and h[1]==b'blob'
            size=int(h[2]);data=p.stdout.read(size);assert len(data)==size and p.stdout.read(1)==b'\n';yield oid,data
    finally:p.stdin.close();p.stdout.close();assert p.wait()==0
def audit(history=False,worktree=False):
    entries=collections.defaultdict(set);modes={};commits=[];findings=[]
    for row in git('ls-files','--stage','-z').split(b'\0'):
        if not row:continue
        meta,path=row.split(b'\t',1);mode,oid,stage=meta.decode().split();path=path.decode('utf8');entries[oid].add(path);modes[path]=mode
        if stage!='0' or mode not in ['100644','100755']:findings.append(dict(path=path,rule='symlink-submodule-or-unmerged-entry'))
    indexPaths=len(modes)
    if history:
        commits=git('rev-list','--all').decode().splitlines()
        for commit in commits:
            for row in git('ls-tree','-r','-z',commit).split(b'\0'):
                if not row:continue
                meta,path=row.split(b'\t',1);mode,kind,oid=meta.decode().split();path=path.decode('utf8')
                if kind=='blob':entries[oid].add(path)
                else:findings.append(dict(path=path,rule='history-submodule'))
    count=0;total=0
    for oid,data in blob_batch(entries):
        total+=len(data);count+=1
        for path in entries[oid]:findings.extend(inspect(path,data))
    if worktree:
        for name in git('ls-files','--others','--exclude-standard','-z').split(b'\0'):
            if name:
                path=name.decode('utf8');findings.extend(inspect(path,(ROOT/path).read_bytes()))
    return dict(schema=1,passed=not findings,indexFiles=indexPaths,uniqueBlobsScanned=count,uniqueBlobBytes=total,reachableCommitsScanned=len(commits),
        worktreeUntrackedIncluded=worktree,findings=findings,matchedSecretValuesIncluded=False,ruleNames=[x[0] for x in RULES],
        generatedBuildsAndUserDataIntentionallyExcluded=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--history',action='store_true');p.add_argument('--worktree',action='store_true');p.add_argument('--report',type=Path);a=p.parse_args()
    result=audit(a.history,a.worktree)
    if a.report:a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,indent=2));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
