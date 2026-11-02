"""Prepare new-version packaging and delivery scripts, without executing them."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
text=(ROOT/'native/c1-session-v167/package-v2.py').read_text(encoding='utf-8').replace('1.67','1.68')
text=text.replace('c1-standalone-build-1.68-v2.json','c1-standalone-build-1.68-v1.json').replace('c1-standalone-package-1.68-v2.json','c1-standalone-package-1.68-v1.json')
text=text.replace("'c1-jni-error-reference-v1.json','hotspot-c1-validation-v8.json'","'c1-jni-error-reference-v8.json','hotspot-c1-validation-v8.json','hotspot-c1-orbis-fpe-v9.json'")
text=text.replace("'c1-codecache-reference-v1.json','c1-jni-error-reference-v1.json']","'c1-codecache-reference-v1.json','c1-jni-error-reference-v8.json','hotspot-c1-orbis-fpe-v9.json']")
text=text.replace("purpose='Bundled C1 compiled semantics, object/GC roots, exceptions, worker/safepoints and same-VM interpreter benchmark; no Minecraft/world startup.'","purpose='Same expanded C1 suite after the confirmed native SIGFPE integer-code correction; no Minecraft/world startup.'")
text=text.replace("expandedSuiteReference=bind(ROOT/'artifacts/hotspot-c1-validation-v8.json')","nativeSignalFix=bind(ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json'),expandedSuiteReference=bind(ROOT/'artifacts/hotspot-c1-validation-v8.json')")
anchor=" shutil.copyfile(oldSessionPath,carried/'linked-source-receipt.json')"
addition=anchor+'''
 # Carry exact native source and the licensed public BSD signal reference.
 fixPath=ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json';fix=json.loads(fixPath.read_text(encoding='utf-8'))
 fixed=stage/'sources/c1-development/consumed-native-fpe-v9';fixed.mkdir(parents=True)
 for key in ['header','publicReference','osSource','diagnosticSource']:
  origin=checked(fix[key]);shutil.copyfile(origin,fixed/origin.name)
 (fixed/'PUBLIC-REFERENCE.txt').write_text(fix['publicReferenceUrl']+'\\nThe retained reference contains its original copyright and redistribution terms.\\n',encoding='utf-8')
'''
assert text.count(anchor)==1;text=text.replace(anchor,addition)
target=HERE/'package.py';assert not target.exists();target.write_text(text,encoding='utf-8')
text=(ROOT/'native/c1-session-v167/package-with-runtime-v2.py').read_text(encoding='utf-8').replace("with_name('package-v2.py')","with_name('package.py')")
target=HERE/'package-with-runtime.py';assert not target.exists();target.write_text(text,encoding='utf-8')
text=(ROOT/'native/c1-session-v167/stage-v2.py').read_text(encoding='utf-8').replace('1.67','1.68').replace('v167','v168')
text=text.replace('c1-standalone-package-1.68-v2.json','c1-standalone-package-1.68-v1.json').replace('c1-standalone-delivery-1.68-v2.json','c1-standalone-delivery-1.68-v1.json')
text=text.replace("  with package.open('rb') as stream:ftp.storbinary('STOR '+remote,stream,65536)","""  sent=0;next_upload=64*1024*1024
  def uploaded(block):
   nonlocal sent,next_upload
   sent+=len(block)
   if time.monotonic()>deadline:raise TimeoutError('Upload exceeded delivery bound')
   if sent>=next_upload:print(json.dumps(dict(uploadedBytes=sent,totalBytes=r['package']['bytes'])),flush=True);next_upload+=64*1024*1024
  with package.open('rb') as stream:ftp.storbinary('STOR '+remote,stream,65536,uploaded)
  print('Upload completed; verifying full readback',flush=True)""")
text=text.replace('   count=0','   count=0;next_readback=64*1024*1024')
text=text.replace('    nonlocal count','    nonlocal count,next_readback')
text=text.replace('    output.write(b)','    output.write(b)\n    if count>=next_readback:print(json.dumps(dict(readbackBytes=count,totalBytes=r[\'package\'][\'bytes\'])),flush=True);next_readback+=64*1024*1024')
target=HERE/'stage.py';assert not target.exists();target.write_text(text,encoding='utf-8')
print('Prepared new 1.68 packaging/runtime/upload scripts; no build or FTP performed')
