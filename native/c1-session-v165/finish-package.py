"""Verify the already-built package against GP4 and its uroot extraction."""
from pathlib import Path
import hashlib,importlib.util,json,re,subprocess,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
OUT=Path('D:/PS4-Java-Builds/c1-package-1.65/run-20261021T233147425772Z')
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/c1-standalone-package-1.65-v1.json';assert not target.exists();stage=OUT/'package';extracted=OUT/'extracted/uroot'
 baselinePath=ROOT/'artifacts/gpu-java-package-1.64.json';baseline=json.loads(baselinePath.read_text(encoding='utf-8'));validator=baseline['privateValidator'];assert bind(validator['path'])==validator
 spec=importlib.util.spec_from_file_location('c1_structure',validator['path']);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 sessionPath=ROOT/'artifacts/c1-standalone-build-1.65-v5.json';session=json.loads(sessionPath.read_text(encoding='utf-8'));elf=Path(session['executable']['path']);assert bind(elf)==session['executable'];metadata=json.loads((stage/'c1-test-metadata.json').read_text(encoding='utf-8'));assert metadata['buildId']==session['buildId']
 content='IV0000-PSJV00003_00-PS4JAVAGPU000000';pkg=OUT/(content+'.pkg');tool=ROOT/'.deps/openorbis-0.5.4/bin/windows/PkgTool.Core.exe'
 result=subprocess.run([str(tool),'pkg_validate',str(pkg)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240);log=OUT/'final-crypto-validation.log';log.write_text(result.stdout+result.stderr,encoding='utf-8');assert result.returncode==0 and not re.search(r'\[(FAIL|ERROR|BAD)\]',result.stdout+result.stderr)
 sfo=v.parse_sfo((stage/'sce_sys/param.sfo').read_bytes());assert sfo['APP_VER']=='1.65' and sfo['TITLE']=='PS4 Java C1 Test'
 raw,entries=v.package_metadata(pkg,content,sfo,(stage/'sce_sys/icon0.png').read_bytes())
 tree=ET.parse(stage/'c1-test.gp4');files=tree.getroot().findall('./files/file');targets=sorted(f.get('targ_path') for f in files);assert len(targets)==len(set(targets));assert targets==sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file() and p.name!='c1-test.gp4')
 verified=[]
 for row in files:
  name=row.get('targ_path');origin=Path(row.get('orig_path'));origin=origin if origin.is_absolute() else stage/origin;assert origin.resolve()==(stage/name).resolve()
  expected=(stage/name).read_bytes();path=extracted/name
  if path.is_file():actual=path.read_bytes();source='extracted PFS'
  else:
   entry={'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}.get(name);assert entry is not None,'Missing payload '+name;actual=entries[entry];source='package system entry'
  if name=='sce_sys/param.sfo':assert all(v.parse_sfo(actual).get(k)==value for k,value in sfo.items())
  else:assert actual==expected,'Extracted payload mismatch '+name
  verified.append(dict(target=name,staged=bind(stage/name),extractedSource=source,actualSha256=hashlib.sha256(actual).hexdigest(),actualBytes=len(actual)))
 auth=(ROOT/'native/ps4/self-authinfo.hex').read_text(encoding='utf-8').strip();oelf=OUT/'c1.oelf';eboot=stage/'eboot.bin'
 validation=dict(lifecycle=v.validate_lifecycle(elf),tls=v.validate_tls_layout(elf,oelf),oelfStructure=v.validate_oelf(oelf),selfStructure=v.validate_self(eboot,oelf,True,bytes.fromhex(auth)),packageMetadata=raw)
 report=dict(schema=1,status='private_c1_test_package_structurally_cryptographically_and_payload_validated',appVersion='1.65',buildId=session['buildId'],title='PS4 Java C1 Test',sourceSession=bind(sessionPath),baseline=bind(baselinePath),package=bind(pkg),eboot=bind(eboot),oelf=bind(oelf),outputDirectory=str(OUT),sfo=sfo,payloads=verified,payloadFileCount=len(verified),validation=validation,metadata=metadata,validator=validator,packagingSources=[bind(HERE/n) for n in ['package.py','package-with-env.py','package-with-runtime.py','finish-package.py']],cryptoLog=bind(log),priorLogs=[bind(p) for p in sorted(OUT.glob('*.log'))],consoleTested=False,uploaded=False,gameplayVerified=False,targetCompiledJavaVerified=False,publicRedistributionReady=False,sourceProvenanceStatus=metadata['sourceProvenanceStatus'],scope='Completed validated package from preserved first successful build; finishing corrects extraction-root lookup only. No previous result or package was edited.')
 target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),package=str(pkg),sha256=report['package']['sha256'],files=len(verified))))
if __name__=='__main__':main()
