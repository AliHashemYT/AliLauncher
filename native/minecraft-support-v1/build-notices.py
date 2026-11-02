"""Preserve exact embedded/publisher metadata for13 private official support fixtures."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,re,urllib.request,zipfile,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/minecraft-support-notices-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-support-notices-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};payloads={};records=[];downloads=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        inputs[value['path']]=value;return value
    bind(__file__)
    p=ROOT/'artifacts/minecraft-support-reference-v1.json';reference=bind(p);support=json.loads(p.read_text())
    prior_path=ROOT/'artifacts/minecraft-libraries-notices-v1.json';bind(prior_path);prior=json.loads(prior_path.read_text())
    prior_inventory=json.loads(Path(prior['inventory']['path']).read_text());bind(prior['inventory']['path'],prior['inventory'])
    old_path=ROOT/'artifacts/minecraft-libraries-reference-v1.json';bind(old_path);old={e['name'] for e in json.loads(old_path.read_text())['libraries']}
    for entry in support['libraries']:
        if entry['name'] in old:continue
        name=entry['name'];row=entry['file'];bind(row['path'],row)
        with Path(row['path']).open('rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==entry['official']['sha1']
        prefix=re.sub('[^A-Za-z0-9._-]','_',name);notices=[]
        with zipfile.ZipFile(row['path']) as jar:
            for i,n in enumerate(jar.namelist()):
                if n.endswith('/') or not n.lower().split('/')[-1].startswith(('license','notice','copying')):continue
                assert jar.getinfo(n).file_size<=1048576
                dest=out/(prefix+'-'+str(i)+'-'+Path(n).name);dest.write_bytes(jar.read(n));item=bind(dest)
                payloads['notices/minecraft-support/'+dest.name]=item;notices.append(dict(origin='exact official JAR entry',entry=n,file=item))
        if name.startswith('io.netty:'):
            # Exact same publisher version already fetched and preserved for common/buffer.
            inherited=next(e for e in prior_inventory['libraries'] if e['name']=='io.netty:netty-common:4.1.82.Final')
            for notice in inherited['notices']:
                if notice['origin']=='exact official JAR entry':continue
                item=notice['file'];bind(item['path'],item)
                payloads['notices/minecraft-support/'+Path(item['path']).name]=item;notices.append(notice)
        url=entry['official']['url'];assert url.startswith('https://libraries.minecraft.net/') and url.endswith('.jar')
        pom_url=url[:-4]+'.pom';metadata=None;declared=[]
        try:
            request=urllib.request.Request(pom_url,headers={'User-Agent':'PS4-Java-private-fixture-notices/1'})
            with urllib.request.urlopen(request,timeout=20) as response:data=response.read(1048577);final=response.url
            assert 0<len(data)<=1048576
            path=out/(prefix+'.pom');path.write_bytes(data);metadata=bind(path)
            downloads.append(dict(url=pom_url,finalUrl=final,file=metadata));payloads['notices/minecraft-support/'+path.name]=metadata
            tree=ET.fromstring(data)
            for node in tree.iter():
                if node.tag.rsplit('}',1)[-1]=='license':declared.append({child.tag.rsplit('}',1)[-1]:(child.text or '').strip() for child in node})
        except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError) as exc:
            # A missing public POM is explicit inventory uncertainty, not a release clearance.
            downloads.append(dict(url=pom_url,status='unavailable',errorType=type(exc).__name__))
        records.append(dict(name=name,binary=row,notices=notices,publisherPom=metadata,declaredPomLicenses=declared,
            licenseStatus='notices_or_declarations_preserved_unreviewed' if notices or declared else 'unresolved_no_embedded_license_or_pom_declaration'))
    assert len(records)==13
    unresolved=[e['name'] for e in records if e['licenseStatus'].startswith('unresolved')]
    inventory=out/'inventory.json';inventory.write_text(json.dumps(dict(libraries=records,unresolved=unresolved,publicBinaryRedistributionReady=False,
        scope='Private diagnostic fixtures only. Embedded notices and observed publisher POM declarations preserved without inferring a license from source availability. Netty version-tag notices reused exactly from the prior4.1.82.Final inventory. No public binary redistribution clearance; a public launcher must download authorized official libraries separately.'),indent=2)+'\n')
    payloads['notices/minecraft-support/inventory.json']=bind(inventory)
    report=dict(schema=1,status='preserved_private_support_fixture_notices_and_metadata',libraryReference=reference,libraryCount=13,unresolved=unresolved,
        publicBinaryRedistributionReady=False,inventory=bind(inventory),payloads=payloads,downloads=downloads,inputs=list(inputs.values()),consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],libraries=13,unresolved=unresolved,report=str(target))))
if __name__=='__main__':main()
