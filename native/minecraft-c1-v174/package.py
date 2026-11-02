"""Private Minecraft C1 integration package; strict conversion, crypto and extraction."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,shutil,subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;SDK=ROOT/'.deps/openorbis-0.5.4'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def checked(row):
 assert bind(row['path'])==row,'Changed input '+row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-package-1.74-v1.json';assert not target.exists()
 sourceReport=ROOT/'artifacts/minecraft-c1-build-1.74-v1.json';session=json.loads(sourceReport.read_text(encoding='utf-8'))
 baselineReport=ROOT/'artifacts/gpu-java-package-1.64.json';baseline=json.loads(baselineReport.read_text(encoding='utf-8'))
 for name in ['c1-policy-reference-1.66-v1.json','c1-codecache-reference-v1.json','c1-jni-error-reference-v8.json','hotspot-c1-validation-v8.json','hotspot-c1-orbis-fpe-v9.json']:
  assert (ROOT/'artifacts'/name).exists()
 out=Path('D:/PS4-Java-Builds/minecraft-c1-package-1.74')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);stage=out/'package';commands=[]
 def run(c,label,cwd=None,timeout=240):
  c=list(map(str,c));r=subprocess.run(c,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True);return r.stdout+r.stderr
 # The prior staged files were validated byte-for-byte against its package.
 # Copy to a fresh output, then check every inherited payload against that
 # preserved extraction receipt. Never mutate the original stage or package.
 oldstage=Path(baseline['outputDirectory'])/'package'
 skipped={'eboot.bin','gpu-probe.gp4','gpu-probe-metadata.json','gpu-probe-build-manifest.json'}
 shutil.copytree(oldstage,stage,ignore=lambda directory,names:[n for n in names if Path(directory)==oldstage and n in skipped])
 for row in baseline['packageValidation']['files']:
  relative=row['target']
  if relative in skipped or relative=='sce_sys/param.sfo':continue
  assert bind(stage/relative)['sha256']==row['staged']['sha256'],'Inherited payload changed '+relative
 
 for relative,row in session['minecraftLaunchPayloads'].items():
  origin=checked(row);shutil.copyfile(origin,stage/relative)
 assert json.loads((ROOT/'artifacts/minecraft-c1-reference-1.74-v1.json').read_text())['legacySuitesDefaultDisabled']is True
 shutil.copytree(ROOT/'native/network-interface-v1',stage/'sources/c1-development/network-interface-v1')
 shutil.copyfile(ROOT/'artifacts/minecraft-c1-1.71-outcome-v1.json',stage/'sources/c1-development/minecraft-c1-1.71-outcome-v1.json')
 generated=Path(session['outputDirectory'])
 consumed=stage/'sources/c1-development/actual-game-v174';consumed.mkdir(parents=True)
 for row in session['sources']+session['javaSources']:
  origin=checked(row);shutil.copyfile(origin,consumed/origin.name)

 openal=json.loads(checked(session['openalCwdBuild']).read_text())
 for name in ['COPYING','LICENSE-pffft']:
  shutil.copyfile(Path(openal['outputDirectory'])/name,consumed/('OPENAL-'+name))

 for folder in sorted((ROOT/'native').glob('hotspot-c1-*'))+[HERE]:
  if folder.is_dir():shutil.copytree(folder,stage/'sources/c1-development'/folder.name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 shutil.copyfile(sourceReport,stage/'sources/c1-development/linked-session.json')
 # The unchanged VM archive and output-hook object are consumed from 1.66.
 # Preserve their exact generated sources alongside the new harness sources.
 oldSessionPath=ROOT/'artifacts/c1-standalone-build-1.66-v1.json'
 oldSession=json.loads(oldSessionPath.read_text(encoding='utf-8'))
 carried=stage/'sources/c1-development/consumed-c1-v166';carried.mkdir(parents=True)
 for row in [oldSession['primitivesSource']]+[r for r in oldSession['sources'] if Path(r['path']).name=='vm_output.cpp']:
  path=checked(row);shutil.copyfile(path,carried/path.name)
 shutil.copyfile(oldSessionPath,carried/'linked-source-receipt.json')

 # Carry the exact consumed native fix sources and public reference with its
 # original copyright/license, rather than only machine-specific path refs.
 fixPath=ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json';fix=json.loads(fixPath.read_text(encoding='utf-8'))
 fixed=stage/'sources/c1-development/consumed-native-fpe-v9';fixed.mkdir(parents=True)
 for key in ['header','publicReference','osSource','diagnosticSource']:
  origin=checked(fix[key]);shutil.copyfile(origin,fixed/origin.name)
 (fixed/'PUBLIC-REFERENCE.txt').write_text(fix['publicReferenceUrl']+'\nThe retained reference contains its original copyright and redistribution terms.\n',encoding='utf-8')

 for name in ['minecraft-c1-1.73-outcome-v1.json','openal-cwd-build-1.74-v1.json','openal-cwd-reference-1.74-v1.json','minecraft-c1-1.72-outcome-v1.json','c1-console-1.68-success-v1.json','minecraft-c1-reference-1.74-v1.json','minecraft-c1-1.69-crash-v1.json','hotspot-c1-orbis-core-v5.json','hotspot-c1-orbis-link-v7.json','hotspot-c1-validation-v8.json','c1-policy-reference-1.66-v1.json','c1-codecache-reference-v1.json','c1-jni-error-reference-v8.json','hotspot-c1-orbis-fpe-v9.json']:
  shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)
 validator=checked(baseline['privateValidator']);spec=importlib.util.spec_from_file_location('preserved_structure_validator',validator);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 elf=checked(session['executable']);auth=(ROOT/'native/ps4/self-authinfo.hex').read_text(encoding='utf-8').strip();assert re.fullmatch('[a-fA-F0-9]{272}',auth)
 oelf=out/'c1.oelf';eboot=stage/'eboot.bin'
 run([SDK/'bin/windows/create-fself.exe','-in',elf,'-out',oelf,'--eboot',eboot,'--paid','0x3800000000000011','--authinfo',auth],'convert-c1-self')
 lifecycle=v.validate_lifecycle(elf);tls=v.validate_tls_layout(elf,oelf);converted=v.validate_oelf(oelf);self_result=v.validate_self(eboot,oelf,True,bytes.fromhex(auth))
 content='IV0000-PSJV00003_00-PS4JAVAGPU000000';tool=SDK/'bin/windows/PkgTool.Core.exe';sfo=stage/'sce_sys/param.sfo'
 # This is the new output copy; the prior SFO stays immutable.
 run([tool,'sfo_setentry',sfo,'APP_VER','--type','Utf8','--maxsize','8','--value','1.74'],'sfo-app-version')
 run([tool,'sfo_setentry',sfo,'VERSION','--type','Utf8','--maxsize','8','--value','1.74'],'sfo-version')
 run([tool,'sfo_setentry',sfo,'TITLE','--type','Utf8','--maxsize','128','--value','OrbisCraft Minecraft JIT'],'sfo-title')
 sfo_values=v.parse_sfo(sfo.read_bytes());assert sfo_values['APP_VER']=='1.74' and sfo_values['TITLE_ID']=='PSJV00003'
 metadata=dict(schema=1,appVersion='1.74',buildId=session['buildId'],purpose='Fixes console-confirmed uncaught OpenAL HRTF current_path/getcwd ENOSYS exception; preserves C1, GPU, input and normal-mode fixes. Interactive actual Minecraft Java1.20.1 official demo with C1, preserved AMD GPU/input/audio/network/storage; expanded validation plus compiled virtual/interface/HashSet/null regression gates actual game VM; Normal gameplay startup with legacy suites behind developer option; preserves1.71 actual gameplay/C1/AMD GPU. Fixes persistent OpenAL provider lifetime, reduces Java stacks, requests4MiB internal thread-object pool, admits1.5GiB heap experiment with conservative pool headroom, records native resource/GPU allocation/fence/compilation timings. Console stability, audio and new performance pending.',sourceSession=bind(sourceReport),sourceElf=session['executable'],validationJar=session['probeJar'],deadlineSeconds=None,codecachePolicyGate='64MiB RWX mapping queried at both endpoints, restored and released before VM; failure stops test.',nativeSignalFix=bind(ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json'),expandedSuiteReference=bind(ROOT/'artifacts/hotspot-c1-validation-v8.json'),requiredNativeMethodStatus=31,javaHeapExecutable=False,gameplayVerified=False,priorC1ConsoleExecutionVerified=True,candidateC1ConsoleExecutionVerified=False,originalMinecraftPackagePreserved=bind(baselineReport),workingGameFilesModified=False,sourceProvenanceStatus='partial_historical_builder_divergence_inherited; new x86/C1 source and object receipts retained; not claimed whole-binary reproducible',privateDevelopmentPackage=True,publicRedistributionReady=False)
 (stage/'c1-test-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
 (stage/'C1-TEST-README.txt').write_text('OrbisCraft Minecraft JIT 1.74\nCorrects the native OpenAL HRTF optional-directory exception confirmed by1.73 kernel backtrace. Preserves its resource/audio changes, whose console behavior is still pending. Normal gameplay mode skips legacy diagnostic workloads. Developer mode is explicit in /data/ps4java/orbiscraft-1.74.ini. Default guarded Xmx1536m/Xms128m/Xss2m, CPU4, one background C1 compiler,1280x720. 3/4GiB heap is not enabled. Existing saves are preserved. Native SIGTERM requests cooperative original-game quit; forced OS kills cannot guarantee cleanup. Actual interactive Minecraft1.20.1 demo with x86/C1 and the preserved native AMD GPU path. The exact seven-phase C1 suite and old compatibility prerequisites run only in explicit developer mode. Essential image hashes, native entrypoints, memory admission, mapping/signal setup and C1 code-cache checks remain in normal mode. No menu or gameplay timer. Manually choose Play Demo World, try movement, Save and Quit to Title, then Quit Game. Original working Zero builds and saves remain preserved; this uses the existing isolated pregenerated demo profile. Native CPU/frame/memory counters and sparse actual game C1 metadata are logged. 1.71 actual gameplay and C1 are recorded; native I/O/Netty thread failures limit stability. No new stability or1.74 performance claim before real PS4 evidence. CPU3-6 and 960x540/1280x720 may be selected between manual runs through validated config.1.5/2GiB heaps pass host tests only; the default1.5GiB remains a console experiment. Actual heap and native/GPU counters measure headroom. MTU native query remains explicitly unsupported. C1 phase tracing is sampled without skipping game-save fsync. Keep FTP enabled and use no system firmware/account/DNS changes.\n',encoding='utf-8')
 payload={p.relative_to(stage).as_posix():bind(p) for p in sorted(stage.rglob('*')) if p.is_file()}
 (stage/'c1-payload-manifest.json').write_text(json.dumps(dict(schema=1,buildId=session['buildId'],payloads=payload,manifestHashOutsidePackage=True),indent=2)+'\n',encoding='utf-8')
 targets=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file());assert all(' ' not in n and '..' not in n.split('/') for n in targets)
 gp4=stage/'c1-test.gp4';run([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files',' '.join(targets)],'create-gp4',cwd=stage)
 tree=ET.parse(gp4);rootdir=tree.getroot().find('rootdir');assert rootdir is not None;rootdir.clear();directories={'':rootdir}
 for name in targets:
  parts=name.split('/')[:-1]
  for i in range(1,len(parts)+1):
   relative='/'.join(parts[:i])
   if relative not in directories:directories[relative]=ET.SubElement(directories['/'.join(parts[:i-1])],'dir',{'targ_name':parts[i-1]})
 tree.write(gp4,encoding='utf-8',xml_declaration=True)
 run([tool,'pkg_build',gp4.name,out],'build-package',cwd=stage);package=out/(content+'.pkg');text=run([tool,'pkg_validate',package],'validate-crypto');assert not re.search(r'\[(FAIL|ERROR|BAD)\]',text)
 extract=out/'extracted';run([tool,'pkg_extract',package,extract],'extract-package')
 raw,entries=v.package_metadata(package,content,sfo_values,(stage/'sce_sys/icon0.png').read_bytes())
 verified=[]
 for name in targets:
  expected=(stage/name).read_bytes();path=extract/'uroot'/name
  if path.is_file():actual=path.read_bytes();source='extracted PFS'
  else:
   entry={'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}.get(name);assert entry is not None,'Missing payload '+name;actual=entries[entry];source='package system entry'
  if name=='sce_sys/param.sfo':assert all(v.parse_sfo(actual).get(k)==value for k,value in sfo_values.items())
  else:assert actual==expected,'Extracted bytes differ '+name
  verified.append(dict(target=name,staged=bind(stage/name),actualSha256=hashlib.sha256(actual).hexdigest(),actualBytes=len(actual),extractedSource=source))
 result=dict(schema=1,status='private_c1_test_package_structurally_cryptographically_and_payload_validated',appVersion='1.74',title='OrbisCraft Minecraft JIT',buildId=session['buildId'],sourceSession=bind(sourceReport),baseline=bind(baselineReport),package=bind(package),oelf=bind(oelf),eboot=bind(eboot),lifecycle=lifecycle,tls=tls,oelfStructure=converted,selfStructure=self_result,outputDirectory=str(out),sfo=sfo_values,payloads=verified,metadata=metadata,builder=bind(__file__),validator=bind(validator),commands=commands,consoleTested=False,uploaded=False,sourceProvenanceStatus=metadata['sourceProvenanceStatus'],publicRedistributionReady=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),package=str(package),sha256=result['package']['sha256'],files=len(verified))))
if __name__=='__main__':main()
