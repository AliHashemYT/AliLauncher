"""Prepare a new packager from the preserved 1.65 workflow, with fixed extraction."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
text=(ROOT/'native/c1-session-v165/package.py').read_text(encoding='utf-8')
text=text.replace('1.65','1.66').replace('c1-standalone-build-1.66-v5.json','c1-standalone-build-1.66-v1.json')
text=text.replace(" for name in ['c1-codecache-reference-v1.json','c1-jni-error-reference-v1.json','hotspot-c1-validation-v6.json']:"," for name in ['c1-policy-reference-1.66-v1.json','c1-codecache-reference-v1.json','c1-jni-error-reference-v1.json','hotspot-c1-validation-v6.json']:")
text=text.replace("['hotspot-c1-orbis-core-v5.json','hotspot-c1-orbis-link-v7.json','hotspot-c1-validation-v6.json','c1-codecache-reference-v1.json','c1-jni-error-reference-v1.json']","['hotspot-c1-orbis-core-v5.json','hotspot-c1-orbis-link-v7.json','hotspot-c1-validation-v6.json','c1-policy-reference-1.66-v1.json','c1-codecache-reference-v1.json','c1-jni-error-reference-v1.json']")
text=text.replace(' import ',' import ',1)
start=text.index(' verified=[]\n');end=text.index(' result=dict(',start)
text=text[:start]+''' raw,entries=v.package_metadata(package,content,sfo_values,(stage/'sce_sys/icon0.png').read_bytes())
 verified=[]
 for name in targets:
  expected=(stage/name).read_bytes();path=extract/'uroot'/name
  if path.is_file():actual=path.read_bytes();source='extracted PFS'
  else:
   entry={'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}.get(name);assert entry is not None,'Missing payload '+name;actual=entries[entry];source='package system entry'
  if name=='sce_sys/param.sfo':assert all(v.parse_sfo(actual).get(k)==value for k,value in sfo_values.items())
  else:assert actual==expected,'Extracted bytes differ '+name
  verified.append(dict(target=name,staged=bind(stage/name),actualSha256=hashlib.sha256(actual).hexdigest(),actualBytes=len(actual),extractedSource=source))
'''+text[end:]
text=text.replace("status='private_c1_test_package_structurally_and_cryptographically_validated'","status='private_c1_test_package_structurally_cryptographically_and_payload_validated'")
text=text.replace("sfo=sfo_values,payloads=verified","outputDirectory=str(out),sfo=sfo_values,payloads=verified")
text=text.replace(" codecachePolicyGate=", " codecachePolicyGate=")
target=HERE/'package.py';assert not target.exists();target.write_text(text,encoding='utf-8')
runner=(ROOT/'native/c1-session-v165/package-with-runtime.py').read_text(encoding='utf-8');target=HERE/'package-with-runtime.py';assert not target.exists();target.write_text(runner,encoding='utf-8')
stage=(ROOT/'native/c1-session-v165/stage.py').read_text(encoding='utf-8').replace('1.65','1.66').replace('v165','v166')
target=HERE/'stage.py';assert not target.exists();target.write_text(stage,encoding='utf-8')
print('Prepared new 1.66 package, runtime launcher and bounded upload scripts')
