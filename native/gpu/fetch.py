"""Fetch pinned public GPU sources into a separate cache; no SDK binaries.

Archives are bound by exact commit URL and a retained SHA256 receipt. Existing
receipts are checked before reuse. Only archive files/directories inside the
named output root can be extracted; links and path escapes are rejected.
"""
import argparse,hashlib,json,tarfile,urllib.request,shutil
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[2]
LOCK=Path(__file__).with_name('sources.lock.json')
def binding(path):
    p=Path(path).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=Path('D:/PS4-Java-Builds/gpu-sources'));args=parser.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True);lock=json.loads(LOCK.read_text());entries=[]
    for source in lock['sources']:
        archive=out/(source['name']+'-'+source['revision']+'.tar.gz');url='https://codeload.github.com/'+source['repo']+'/tar.gz/'+source['revision']
        print('Fetching public source '+source['name'],flush=True)
        if not archive.exists():
            staged=archive.with_suffix('.partial')
            request=urllib.request.Request(url,headers={'User-Agent':'PS4-Java-GPU-prototype'})
            with urllib.request.urlopen(request,timeout=60) as response,staged.open('wb') as target:
                total=0
                while True:
                    block=response.read(1024*1024)
                    if not block:break
                    total+=len(block)
                    if total>150*1024*1024:raise ValueError('Source archive exceeds bounded download')
                    target.write(block)
            staged.replace(archive)
        archive_binding=binding(archive);receipt=archive.with_suffix('.receipt.json')
        expected={'url':url,'revision':source['revision'],'archive':archive_binding}
        if receipt.exists() and json.loads(receipt.read_text())!=expected:raise ValueError('Cached archive changed: '+str(archive))
        if not receipt.exists():receipt.write_text(json.dumps(expected,indent=2)+'\n')
        directory=out/(source['name']+'-'+source['revision']);marker=directory/'ps4-java-gpu-source.json'
        if directory.exists() and not marker.exists():raise ValueError('Incomplete cache preserved; choose another output root: '+str(directory))
        materialized=[]
        if not directory.exists():
            directory.mkdir()
            links=[]
            with tarfile.open(archive,'r:gz') as tar:
                for member in tar:
                    parts=PurePosixPath(member.name).parts
                    if not parts or len(parts)==1:continue
                    relative=PurePosixPath(*parts[1:])
                    if relative.is_absolute() or '..' in relative.parts or not(member.isfile() or member.isdir() or member.issym()):
                        raise ValueError('Unsafe source archive member '+member.name)
                    if member.issym():
                        link=directory/relative.as_posix();target=(link.parent/member.linkname).resolve()
                        if not target.is_relative_to(directory) or Path(member.linkname).is_absolute():raise ValueError('Source link escapes cache '+member.name)
                        links.append((link,target,member.linkname));continue
                    member.name=relative.as_posix();tar.extract(member,directory,filter='data')
            for link,target,original in links:
                if not target.exists():raise ValueError('Pinned source link target absent '+str(target))
                link.parent.mkdir(parents=True,exist_ok=True)
                if target.is_dir():shutil.copytree(target,link)
                else:shutil.copyfile(target,link)
                materialized.append({'path':str(link.relative_to(directory)),'target':original,'mode':'owned copy of internal source target'})
            marker.write_text(json.dumps({**expected,'materializedSourceLinks':materialized},indent=2)+'\n')
        cached=json.loads(marker.read_text())
        if {key:cached[key] for key in expected}!=expected:raise ValueError('Source cache revision receipt mismatch')
        materialized=cached['materializedSourceLinks']
        licenses=[binding(directory/path) for path in source['licenseFiles']]
        entries.append({**source,'directory':str(directory),'url':url,'archive':archive_binding,'licenseBindings':licenses,'materializedSourceLinks':materialized})
    report={'schema':1,'status':'fetched_pinned_public_sources','lock':binding(LOCK),'sources':entries,
        'consoleTested':False,'gpuAccelerated':False,'nativePlay':False,'sdkBinariesDownloaded':False}
    target=ROOT/'artifacts/gpu-source-fetch.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'report':str(target),'sources':len(entries)}))
if __name__=='__main__':main()
