"""Reuse hash-verified immutable1.58 copies; freeze every new1.59 input.

Every reused byte range is rehashed before being admitted to the new index.
No prior index or file is modified, and no original-path/SHA match is assumed.
"""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[3]
def freeze(out,report,rows,base):
    delivery_path=ROOT/'artifacts/gpu-window-delivery-1.58.json';prior=base.read(delivery_path)
    base.require(prior['appVersion']=='1.58' and prior['transferVerified'] is True,'Unverified preservation ancestor')
    row=prior['preservationIndex'];base.require(base.binding(row['path'])==row,'Changed preservation ancestor index')
    old_index=base.read(row['path']);lookup={}
    for item in old_index['files']:
        base.require(item['originalPath'] not in lookup,'Duplicate preservation ancestor original')
        lookup[item['originalPath']]=item
    for p in (Path(__file__),delivery_path,Path(row['path'])):rows[p.resolve()]=base.binding(p)
    directory=out/'preserved';directory.mkdir();files=[];reused=0
    for original,row in sorted(rows.items(),key=lambda pair:str(pair[0])):
        older=lookup.get(str(original));destination=None
        if older and older['bytes']==row['bytes'] and older['sha256']==row['sha256']:
            candidate=Path(older['preservedPath']).resolve()
            base.require(candidate.is_relative_to(Path('D:/PS4-Java-Builds').resolve()),'Preservation ancestor path escaped build root')
            expected=dict(path=str(candidate),bytes=row['bytes'],sha256=row['sha256'])
            base.require(base.binding(candidate)==expected,'Changed reusable frozen input')
            destination=candidate;reused+=1
        else:
            identity=hashlib.sha256(str(original).encode()).hexdigest()[:16]
            destination=directory/(identity+'-'+row['sha256']+'-'+original.name)
            if not destination.exists():shutil.copyfile(original,destination)
            base.require(destination.stat().st_size==row['bytes'] and base.digest(destination)==row['sha256'],'New frozen copy mismatch')
        files.append(dict(originalPath=str(original),preservedPath=str(destination),bytes=row['bytes'],sha256=row['sha256']))
    index=dict(schema=1,status='gpu_package_inputs_frozen',createdAtUtc=base.utc(),packageSha256=base.PACKAGE_SHA,packageReportSha256=base.REPORT_SHA,sourceProvenanceStatus=report['sourceProvenanceStatus'],reproducibleSourceBuildEstablished=False,historicalInputDivergences=report['historicalInputDivergences'],files=files,preservedFileCount=len(files),reusedPreviouslyFrozenFiles=reused,ancestorIndex=prior['preservationIndex'],reusePolicy='Every prior copy is independently rehashed; matching original path, byte length and digest required; previous files/index remain unchanged.')
    path=out/'preservation-index.json';path.write_text(json.dumps(index,indent=2)+'\n');return index,path
