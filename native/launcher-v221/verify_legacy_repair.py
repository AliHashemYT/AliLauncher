"""Reproduce the actual PS4 exception with desktop modules absent, then run real GUI methods."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os
target=ROOT/'artifacts/launcher-legacy-repair-2.21-v2.json';assert not target.exists()
bp=ROOT/'artifacts/native-launcher-build-2.21-v2.json';b=json.loads(bp.read_text());classes=Path(b['outputDirectory'])/'classes'
out=Path('G:/OrbisCraft-Builds/legacy189-repair-reference-2.21')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
payload=json.loads(Path(b['legacyPolicy']['path']).read_text());back=[r['path']for k,r in payload['payloads'].items()if k.endswith('-backend.jar')]
content=Path('G:/OrbisCraft-Builds/legacy189/run-20261025T063320116103Z/content');plan=json.loads((content/'shared/1.8.9/launch-plan.json').read_text());jars=[content/rel for rel in plan['classpath']]
package=json.loads((ROOT/'artifacts/native-launcher-package-2.16-v1.json').read_text());fabric=Path(package['outputDirectory'])/'extracted/uroot/runtime/fabric'
cp=os.pathsep.join(map(str,[classes,*back,*fabric.glob('asm*.jar'),*jars]));jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label,expected=0):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,expectedExitCode=expected,log=bind(log)));assert (r.returncode==0 if expected==0 else r.returncode!=0),str(log);print(label+' passed',flush=True);return r.stdout+r.stderr
source=ROOT/'native/legacy-runtime-v221/reference';refs=[source/'ClipboardReference.java',source/'LoggingReference.java']
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',out/'reference',*refs],'compile-exact-final-clipboard-and-logging-fixtures')
run([jdk/'javac.exe','-cp',cp,'-d',out/'original216',ROOT/'native/legacy-runtime/LegacyLoader.java',ROOT/'native/legacy-runtime/LegacyClassMapping.java'],'compile-original216-failure-mapping')
common=[jdk/'java.exe','--limit-modules','java.base,java.logging,java.xml,java.management,java.naming,jdk.unsupported','-Xverify:all']
args=['org.ps4java.legacy.reference.ClipboardReference',content,*[r['path']for k,r in payload['payloads'].items()if k.endswith('-facade.jar')]]
old=run([*common,'-cp',os.pathsep.join([str(out/'original216'),str(out/'reference'),cp]),*args],'reproduce-exact216-Transferable-failure-desktop-absent',1);assert 'java/awt/datatransfer/Transferable'in old
new=run([*common,'-cp',str(out/'reference')+os.pathsep+cp,*args],'originalMinecraftGui-copy-paste-with-desktop-absent');assert 'ORIGINAL_GUI_CLIPBOARD_PASS'in new
logging=run([jdk/'java.exe','-Xverify:all','-cp',str(out/'reference')+os.pathsep+cp,'org.ps4java.auth.LoggingReference',content/'shared/logging/client-1.7.xml',out/'isolated-game'],'actual-old-Log4j-guard-filter-and-preservation');assert 'LEGACY_LOGGING_REFERENCE_PASS'in logging
result=dict(schema=1,status='PC_reproduced_physical216_missing_class_and_original_GUI_copy_paste_repair_pass',build=bind(bp),outcome216=bind(ROOT/'artifacts/native-launcher-2.16-outcome-v1.json'),commands=commands,sources=[bind(p)for p in refs]+[bind(__file__)],originalMissingTransferableReproduced=True,actualOriginalGuiCopyPasteWithoutDesktopModules=True,unicodeAndOwnershipAndUnsupportedFlavorChecks=True,actualOldLog4jGuardAndFiltersPass=True,clipboardScope='application-local Unicode text; no PS4 OS clipboard claim',physicalPs4Verified=False,outputDirectory=str(out))
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
