#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Read-only inventory of a historical local build/package. Emits portable evidence
without developer drive names, console data, or account information.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, re, zipfile, struct

def binding(path):
    with path.open('rb')as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'bytes':path.stat().st_size,'sha256':sha}

def path_ok(name):
    return isinstance(name,str) and bool(name) and not name.startswith('/') and not any(c in name for c in '\\:') and all(p not in ('','..','.') for p in name.split('/'))

def package_metadata(path):
    result={};size=path.stat().st_size
    with path.open('rb')as file:
        header=file.read(0x80)
        if header[:4]!=b'\x7fCNT':raise ValueError('Invalid PS4 PKG magic')
        count=struct.unpack_from('>I',header,0x10)[0];offset=struct.unpack_from('>I',header,0x18)[0]
        if not 0<count<4096 or offset+count*32>size:raise ValueError('Invalid PKG metadata table')
        file.seek(offset);table=file.read(count*32);seen=set()
        for i in range(count):
            entry,_,flags,_,start,length,_,_=struct.unpack_from('>8I',table,i*32)
            if entry in seen or start+length>size:raise ValueError('Invalid/duplicate PKG entry')
            seen.add(entry)
            if entry not in (0x1000,0x1200):continue
            if flags&0x80000000 or length>4*1024*1024:raise ValueError('Encrypted/oversized PKG application metadata')
            file.seek(start);result['sce_sys/param.sfo' if entry==0x1000 else 'sce_sys/icon0.png']=file.read(length)
    if len(result)!=2:raise ValueError('Missing PKG application metadata')
    return result

def audit(build,package,stage,metadata=None):
    observed=[];findings=[];jars=0;forbidden=[];license_names=[]
    for row in package['payloads']:
        name=row['target']
        if not path_ok(name):raise ValueError('Unsafe package inventory path')
        file=stage/name
        if file.is_symlink() or not file.is_file():raise ValueError('Missing/linked package payload: '+name)
        data=(metadata or {}).get(name)
        actual={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} if data is not None else binding(file)
        if actual!={k:row[k] for k in ('bytes','sha256')}:raise ValueError('Package payload integrity mismatch: '+name)
        observed.append({'target':name,**actual})
        low=name.lower()
        if any(t in low for t in ('license','copying','notice','assembly_exception')):license_names.append(name)
        if re.search(r'(^|/)(account-public\.ini|account-storage\.ini|accounts\.json|account.*\.vault|servers\.dat|level\.dat|session\.lock)$',low) or '/saves/' in low or '/assets/objects/' in low:
            forbidden.append(name)
        if file.suffix.lower()=='.jar':
            jars+=1
            with zipfile.ZipFile(file) as jar:
                entries=set(jar.namelist())
                if entries.intersection({'net/minecraft/client/main/Main.class','com/mojang/authlib/GameProfile.class','optifine/OptiFineClassTransformer.class','Config.class'}):forbidden.append(name)
    commands=[c['command'] for c in build['commands']]
    link=next(command for command in commands if '-pie' in command)
    direct=[s for s in link if s.endswith('.o')]
    named={str(Path(row['path']).resolve()).lower() for row in build['objects'].values()}
    direct_rows=[{'index':index,'name':Path(path).name,**binding(Path(path)),
                  'representedInNamedObjectSummary':str(Path(path).resolve()).lower() in named}
                 for index,path in enumerate(direct)]
    archives=sorted(set(s for command in commands for s in command if s.endswith('.a')))
    archive_rows=[]
    for path in archives:
        p=Path(path);archive_rows.append({'name':p.name,**binding(p),'portableProviderRecipeVerified':False})
    source_rows=build.get('sourceTree',[])
    # Historical receipt bindings are observations, not proof of a clean source build.
    findings.extend([
        {'id':'build.receipt_chain','status':'blocked','reason':'Builder reads ignored prior receipts, inherited objects, generated headers and previous complete package trees.'},
        {'id':'build.runtime_recipes','status':'blocked','reason':'Static archive/object closure has not been rebuilt from a clean clone with the pinned inputs.'},
        {'id':'first_run.registration','status':'blocked','reason':'2.31 package has no initial public Microsoft registration configuration.'},
        {'id':'first_run.dns','status':'blocked','reason':'Historical generated engine hardcodes the development router resolver; alpha wrapper not physically verified.'},
        {'id':'license.corresponding_source','status':'unverified','reason':'Bundled notices/source archives exist, but complete modified GPL/LGPL corresponding source and relinking coverage are not proven.'},
        {'id':'acceptance.fresh_hardware','status':'unverified','reason':'Earlier gameplay on the development PS4 is not this alpha candidate on a fresh tester console.'},
    ])
    return {'schema':1,'creator':'AliHashemYT','baseline':'AliLauncher 2.31','package':{k:package['package'][k] for k in ('bytes','sha256')},
        'payloadCount':len(observed),'payloadBytes':sum(r['bytes'] for r in observed),'allPayloadBindingsVerified':True,'jarCount':jars,
        'forbiddenPayloads':sorted(set(forbidden)),'noticeOrLicenseFileCount':len(license_names),
        'compiledObjectCount':len(build['objects']),'compiledObjectCountScope':'Legacy receipt named-object summary only; not the full link closure',
        'directLinkedObjectCount':len(direct),'directLinkedObjects':direct_rows,
        'directObjectsOutsideNamedSummary':sum(not r['representedInNamedObjectSummary'] for r in direct_rows),
        'staticArchives':archive_rows,'sourceTreeBindingCount':len(source_rows),
        'sourceCommit':'05682a082cbcdf017f3c774d8d587b01f7cc2b22','physicalBaseline':'User reported 2.31 Minecraft launch succeeded; no fresh-install alpha claim.',
        'findings':findings,'alphaReady':False,'freshInstallVerified':False,'fullBuildReproducible':False,
        'scope':'Read-only historical payload hash and selected forbidden-content inventory, not exhaustive legal authorization or a token-value scan.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build-receipt',type=Path,required=True)
    p.add_argument('--package-receipt',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);p.add_argument('--report',type=Path,required=True)
    p.add_argument('--verify-pkg',type=Path);a=p.parse_args()
    build=json.loads(a.build_receipt.read_text(encoding='utf8'));package=json.loads(a.package_receipt.read_text(encoding='utf8'))
    metadata=package_metadata(a.verify_pkg) if a.verify_pkg else {}
    result=audit(build,package,a.stage.resolve(),metadata)
    if a.verify_pkg:
        if binding(a.verify_pkg)!=result['package']:raise ValueError('Historical PKG hash mismatch')
        result['wholePkgChecksumVerified']=True
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps({k:result[k] for k in ['payloadCount','payloadBytes','jarCount','forbiddenPayloads','noticeOrLicenseFileCount','compiledObjectCount','alphaReady']}))
    if result['forbiddenPayloads']:raise SystemExit(2)
if __name__=='__main__':main()
