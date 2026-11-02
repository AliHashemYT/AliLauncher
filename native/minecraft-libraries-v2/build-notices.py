"""Preserve notices for private official-library fixtures; flag unresolved metadata."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,re,urllib.request,zipfile
ROOT=Path(__file__).resolve().parents[2]

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/minecraft-libraries-notices-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-libraries-notices-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};downloads=[];payloads={}
    def bind(path,row=None):
        value=binding(path)
        if row:assert value==row
        inputs[value['path']]=value;return value
    bind(__file__);p=ROOT/'artifacts/minecraft-libraries-reference-v1.json';bind(p);libs=json.loads(p.read_text())
    sources={
      'gson':('Apache-2.0','https://raw.githubusercontent.com/google/gson/gson-parent-2.10/LICENSE'),
      'guava':('Apache-2.0','https://raw.githubusercontent.com/google/guava/v31.1/COPYING'),
      'brigadier':('MIT','https://raw.githubusercontent.com/Mojang/brigadier/master/LICENSE'),
      'fastutil':('Apache-2.0','https://raw.githubusercontent.com/vigna/fastutil/8.5.9/LICENSE-2.0'),
      'netty':('Apache-2.0','https://raw.githubusercontent.com/netty/netty/netty-4.1.82.Final/LICENSE.txt'),
      'slf4j':('MIT','https://raw.githubusercontent.com/qos-ch/slf4j/v_2.0.1/LICENSE.txt')}
    fetched={}
    def fetch(key,url):
        if url in fetched:return fetched[url]
        request=urllib.request.Request(url,headers={'User-Agent':'PS4-Java-library-notice-audit/1'})
        with urllib.request.urlopen(request,timeout=20) as response:
            data=response.read(1048577);final=response.url
        assert data and len(data)<=1048576
        path=out/(key+'.txt');path.write_bytes(data);row=bind(path)
        downloads.append(dict(url=url,finalUrl=final,file=row));fetched[url]=row
        return row
    records=[]
    for entry in libs['libraries']:
        row=entry['file'];bind(row['path'],row)
        with Path(row['path']).open('rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==entry['official']['sha1']
        name=entry['name'];identifier=re.sub('[^A-Za-z0-9._-]','_',name);notices=[]
        with zipfile.ZipFile(row['path']) as jar:
            paths=[n for n in jar.namelist() if not n.endswith('/') and n.lower().split('/')[-1].startswith(('license','notice','copying'))]
            for index,n in enumerate(paths):
                info=jar.getinfo(n);assert info.file_size<=1048576
                output=out/(identifier+'-'+str(index)+'-'+Path(n).name);output.write_bytes(jar.read(n));value=bind(output)
                relative='notices/minecraft-libs/'+output.name;assert relative not in payloads
                payloads[relative]=value;notices.append(dict(origin='exact official JAR entry',entry=n,file=value))
        if name.startswith('com.google.code.gson:'):family='gson'
        elif name.startswith('com.google.guava:'):family='guava'
        elif name.startswith('com.mojang:brigadier:'):family='brigadier'
        elif name.startswith('it.unimi.dsi:fastutil:'):family='fastutil'
        elif name.startswith('io.netty:'):family='netty'
        elif name.startswith('org.slf4j:'):family='slf4j'
        else:family=None
        if family:
            spdx,url=sources[family];value=fetch(family+'-LICENSE',url);payloads['notices/minecraft-libs/'+Path(value['path']).name]=value
            notices.append(dict(origin='publisher source license',url=url,file=value,exactBinarySourceTag=family!='brigadier' and ':failureaccess:' not in name))
            if family=='netty':
                url='https://raw.githubusercontent.com/netty/netty/netty-4.1.82.Final/NOTICE.txt';value=fetch('netty-NOTICE',url);payloads['notices/minecraft-libs/'+Path(value['path']).name]=value;notices.append(dict(origin='publisher version-tag notice',url=url,file=value))
                tree_url='https://api.github.com/repos/netty/netty/contents/license?ref=netty-4.1.82.Final'
                tree_file=fetch('netty-license-tree',tree_url);tree=json.loads(Path(tree_file['path']).read_text());assert type(tree) is list
                for item in tree:
                    assert item['type']=='file' and item['path'].startswith('license/')
                    url='https://raw.githubusercontent.com/netty/netty/netty-4.1.82.Final/'+item['path'];value=fetch('netty-third-party-'+Path(item['path']).name,url)
                    payloads['notices/minecraft-libs/'+Path(value['path']).name]=value;notices.append(dict(origin='publisher version-tag third-party notice',url=url,file=value))
        elif name.startswith('org.joml:'):spdx='MIT'
        elif name.startswith(('commons-codec:','commons-io:','org.apache.logging.log4j:')):spdx='Apache-2.0'
        elif name=='com.mojang:logging:1.1.1':
            spdx=None
            value=fetch('mojang-logging-1.1.1-pom','https://libraries.minecraft.net/com/mojang/logging/1.1.1/logging-1.1.1.pom')
            assert b'<licenses>' not in Path(value['path']).read_bytes()
            payloads['notices/minecraft-libs/mojang-logging-1.1.1-pom.txt']=value
        else:raise AssertionError(name)
        assert notices or spdx is None,name
        records.append(dict(name=name,binary=row,declaredLicense=spdx,notices=notices,licenseStatus='publisher_or_embedded_license_preserved' if spdx else 'unresolved_no_license_declaration_in_official_artifact_metadata'))
    unresolved=[r['name'] for r in records if r['declaredLicense'] is None];assert unresolved==['com.mojang:logging:1.1.1']
    inventory=out/'inventory.json'
    inventory.write_text(json.dumps(dict(libraries=records,downloads=downloads,publicBinaryRedistributionReady=False,unresolved=unresolved,scope='Private test fixtures obtained from official Minecraft downloads. Publisher notices retained; Brigadier license fetched from current publisher repository and hashed, not claimed to identify the exact binary source commit. Mojang logging has no license declaration in its official POM or observed source/JAR; source availability is not recorded as an open-source license. Keep these fixture JARs out of public repositories/releases pending review; public launcher should fetch official libraries separately.'),indent=2)+'\n',encoding='utf-8')
    payloads['notices/minecraft-libs/inventory.json']=bind(inventory)
    report=dict(schema=1,status='preserved_official_library_notices_with_unresolved_mojang_logging',libraryReference=bind(p),libraryCount=15,identifiedLicenseCount=14,unresolved=unresolved,publicBinaryRedistributionReady=False,payloads=payloads,inventory=bind(inventory),downloads=downloads,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Notice preservation and explicit metadata limits for private test packaging; no public release or legal clearance asserted.')
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],identified=14,unresolved=unresolved,report=str(target))))

if __name__=='__main__':main()
