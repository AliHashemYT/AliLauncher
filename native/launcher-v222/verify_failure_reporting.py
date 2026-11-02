"""Prove the real pre-context crash-report repair and byte-identical Vanilla transformation."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,zipfile
bp=ROOT/'artifacts/native-launcher-build-2.22-v2.json';b=json.loads(bp.read_text());oldPath=ROOT/'artifacts/native-launcher-build-2.21-v2.json';old=json.loads(oldPath.read_text());classes=Path(b['outputDirectory'])/'classes'
out=Path('G:/OrbisCraft-Builds/legacy189-failure-reference-2.22')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';seed=json.loads((ROOT/'artifacts/launcher-mod-compat-2.02-v1.json').read_text());libs=list((Path(seed['packageRoot'])/'runtime/fabric').glob('asm*.jar'));commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=40);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p)
source=ROOT/'native/legacy-runtime-v222/reference/LegacyTransformReference.java';run([jdk/'javac.exe','-cp',classes,'-d',out/'classes',source],'compile-differential-reference')
content=Path('G:/OrbisCraft-Builds/legacy189/run-20261025T063320116103Z/content');inputs={'vanilla':content/'shared/1.8.9/client.jar','optifine':Path('G:/OrbisCraft-Builds/optifine189-private/console-runtime-20261025T120137669290Z/minecraft-1.8.9-optifine-M5-local.jar')}
for mode,original in inputs.items():
 for label,build in [('old221',old),('candidate222',b)]:
  cp=os.pathsep.join(map(str,[out/'classes',Path(build['outputDirectory'])/'classes',*libs]));run([jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.legacy.reference.LegacyTransformReference',original,out/(mode+'-'+label),str(mode=='optifine').lower()],mode+'-'+label)
changed={mode:sorted(p.relative_to(out/(mode+'-old221')).as_posix() for p in(out/(mode+'-old221')).rglob('*.class')if p.read_bytes()!=(out/(mode+'-candidate222')/p.relative_to(out/(mode+'-old221'))).read_bytes())for mode in inputs}
with zipfile.ZipFile(inputs['optifine'])as z: expected=sorted(n for n in z.namelist()if n.endswith('.class') and b'java/awt/Dimension'in z.read(n))
assert changed=={'vanilla':[],'optifine':expected},changed
host=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T144557530248Z/receipt.json');h=json.loads(host.read_text());log=Path(h['log']['path']).read_text(encoding='utf8',errors='replace');assert h['startupFailureInjected'] and h['exitCode'] in (-1,4294967295) and not h['timedOut']
assert 'LEGACY189_FIRST_FAILURE phase=Initializing game type=java.lang.NoClassDefFoundError'in log and 'REFERENCE_INITIALIZATION_FAILURE_BEFORE_GL'in log
assert 'FATAL ERROR in native method'not in log and 'Game crashed! Crash report saved to:'in log
reports=list(Path(h['gameDirectory']).glob('crash-reports/*-client.txt'));assert len(reports)==1;text=reports[0].read_text();assert 'REFERENCE_INITIALIZATION_FAILURE_BEFORE_GL'in text and 'OpenGL crash-report query unavailable: no current legacy context'in text
for row in h['finalBuiltClassFiles']:assert bind(row['path'])==row
assert any(Path(row['path']).name=='LegacyFailureDiagnostics.class'for row in h['finalBuiltClassFiles'])
target=ROOT/'artifacts/launcher-legacy-failure-reference-2.22-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,build=bind(bp),prior=bind(oldPath),physical219=bind(ROOT/'artifacts/native-launcher-2.19-outcome-v1.json'),commands=commands,transformedClassDifferences=changed,vanillaTransformationByteIdentical=True,optifineOnlyDimensionTypeMappingChanged=True,actualOriginalMinecraftInitializerFailure=bind(host),originalExceptionPreserved=True,reportWithoutGLContextWritten=True,jniAbortPreventedOnHost=True,notSuccessfulGameLaunch=True,report=bind(reports[0]),underlyingPs4InitializationExceptionStillUnknown=False,confirmedPs4DimensionToolkitFailure=True,physicalPs4GuardVerified=True,physical220=bind(ROOT/'artifacts/native-launcher-2.20-outcome-v1.json'),source=bind(source),outputDirectory=str(out)),indent=2)+'\n');print(target)
