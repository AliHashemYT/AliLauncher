"""Repair the packaged bridge/native preflight mismatch against immutable 2.30."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,zipfile,uuid
from common import ROOT,HERE,LLVM,bind
from launch_contract import prepare,ENGINE_RECEIPT
baselinePath=ROOT/'artifacts/alilauncher-build-2.30.json';base=json.loads(baselinePath.read_text(encoding='utf8'))
out=Path('G:/OrbisCraft-Builds/alilauncher-2.31')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
identity='alilauncher-231-'+uuid.uuid4().hex[:16];(out/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+identity+'"\n',encoding='utf8')
commands=[];objects=dict(base['objects']);replaced={};sources=[]
def run(c,label):
 c=list(map(str,c));actual=c
 if label=='link-native-frontend':
  rsp=out/'link.rsp';rsp.write_text('\n'.join(chr(34)+x.replace('\\','/').replace(chr(34),'\\'+chr(34))+chr(34) for x in c[1:]),encoding='utf8');actual=[c[0],'@'+str(rsp)]
 p=subprocess.run(actual,cwd=out,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=600);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));print(label,p.returncode,flush=True)
 if p.returncode:print(p.stdout+p.stderr);raise SystemExit(p.returncode)
 return p.stdout+p.stderr
# Recompile every native frontend translation unit against the new UI structs/font.
for command in base['commands']:
 c=command['command']
 if '-c' not in c:continue
 source=Path(c[c.index('-c')+1])
 if 'launcher-v230' not in str(source) or source.suffix not in ['.cpp','.c']:continue
 if source.name in ['io_profile.c']:continue
 new=HERE/source.relative_to(ROOT/'native/launcher-v230');dest=out/(source.stem+'.o');old=c[c.index('-o')+1]
 cmd=[str(x).replace(str(ROOT/'native/launcher-v230'),str(HERE)).replace(base['outputDirectory'],str(out)) for x in c];cmd[cmd.index('-c')+1]=str(new);cmd[cmd.index('-o')+1]=str(dest);cmd=[x for x in cmd if x!='-H'];cmd[1:1]=['-I',str(out),'-I',str(Path(base['outputDirectory'])),'-I',str(HERE/'third_party/stb')]
 run(cmd,'compile-'+source.stem);replaced[old]=str(dest);sources.append(bind(new))
 for key,row in list(objects.items()):
  if row['path']==old:objects[key]=bind(dest)
template=next(x['command'] for x in base['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1].endswith('ui.cpp'))
extra=[]
for name in []:
 cmd=[str(x).replace(str(ROOT/'native/launcher-v230'),str(HERE)).replace(base['outputDirectory'],str(out)) for x in template];source=HERE/'input'/f'{name}.cpp';dest=out/f'{name}.o';cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(dest);cmd=[x for x in cmd if x!='-H'];cmd[1:1]=['-I',str(out),'-I',str(Path(base['outputDirectory'])),'-I',str(HERE/'third_party/stb')];run(cmd,'compile-'+name);extra.append(str(dest));objects['launcher_'+name]=bind(dest);sources.append(bind(source))
required={'ui.cpp','ui_layout.cpp','platform.cpp','r4_bridge.cpp','model.cpp','touchpad.cpp','ali_actions.cpp','artwork.cpp'}
assert required<={Path(row['path']).name for row in sources},'Refuse to link without compiling every required current UI/input source'
# The bridge changed in 2.28. Reusing 2.27 session.o pins its obsolete hash and
# rejects every Play request with EPROTO (92 on Orbis). Keep the session body
# byte-identical; regenerate its immutable input table from actual payloads.
contract=prepare(base,out)
engine=json.loads(ENGINE_RECEIPT.read_text(encoding='utf8'))
sessionCommand=list(next(x['command'] for x in engine['commands'] if '-c' in x['command'] and Path(x['command'][x['command'].index('-c')+1]).name=='session.cpp'))
sessionCommand=[x for x in sessionCommand if x!='-H']
sessionCommand[1:1]=['-I',str(out),'-I',str(HERE/'auth'),'-I',str(HERE/'core')]
sessionCommand[sessionCommand.index('-c')+1]=str(out/'session.cpp')
sessionCommand[sessionCommand.index('-o')+1]=str(out/'session.o')
run(sessionCommand,'compile-current-game-preflight')
oldSession=objects['session']['path'];objects['session']=bind(out/'session.o')
replaced[oldSession]=str(out/'session.o');sources.extend([bind(out/'session.cpp'),bind(out/'minecraft_inputs.h'),bind(out/'launch_profile.h')])
contract['object']=objects['session']
link=list(next(x['command'] for x in base['commands'] if '-pie' in x['command']));elf=out/'alilauncher.elf';link[link.index('-o')+1]=str(elf)
for old,new in replaced.items():assert link.count(old)==1;link[link.index(old)]=new
link=[x for x in link if not x.startswith('--Map=')];link.append('--Map='+str(out/'link.map'));pos=next(i for i,x in enumerate(link) if x.endswith('.a'));link[pos:pos]=extra;run(link,'link-native-frontend')
# Preserve every Java/runtime payload. Only the native preflight expectation
# changes to match the bridge already shipped in 2.28 through 2.30.
jar=Path(base['observerJar']['path']);assert bind(jar)==base['observerJar']
payloads=dict(base['minecraftLaunchPayloads']);runtimeUnchanged=payloads
preserved=[]
with zipfile.ZipFile(jar) as archive:preserved=archive.namelist()
result=dict(base);result.update(schema=1,appVersion='2.31',title='AliLauncher by AliHashemYT',buildId=identity,baseline=bind(baselinePath),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources+[bind(p) for p in (HERE/'core').glob('*.h')]+[bind(p) for p in (HERE/'core').glob('*.inc')],commands=commands,observerJar=bind(jar),minecraftLaunchPayloads=payloads,sourceTree=[bind(p) for p in sorted(HERE.rglob("*")) if p.is_file() and "__pycache__" not in p.parts],unchangedRuntimePayloadCount=len(runtimeUnchanged),preservedJarEntries=preserved,consoleTested=False,publicRedistributionReady=False,sourceProvenanceStatus='Focused native-input delta reproducible against archived 2.30; inherited whole-runtime provenance limitations remain')
result['gamePreflightContract']=contract
target=ROOT/'artifacts/alilauncher-build-2.31.json';target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(target)
