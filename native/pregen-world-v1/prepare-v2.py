"""Clone a verified legitimate saved demo into a new immutable control fixture."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shutil
from world_check_v2 import binding,inspect_world
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def safe_files(root):
 root=Path(root).resolve();result=[]
 for directory,dirs,files in os.walk(root,followlinks=False):
  for name in dirs+files:
   p=Path(directory)/name
   if p.is_symlink() or p.is_junction():raise ValueError('Links not permitted in fixture')
   relative=p.relative_to(root).as_posix()
   if not p.resolve().is_relative_to(root) or any(s in ('','.','..') for s in relative.split('/')) or '\\' in relative or ':' in relative:raise ValueError('Unsafe world path')
  for name in files:
   p=Path(directory)/name
   if name=='session.lock':continue
   if not p.is_file() or p.stat().st_size>128*1024*1024:raise ValueError('World file bound/type')
   result.append((p,p.relative_to(root).as_posix()))
 return sorted(result,key=lambda x:x[1])
def main():
 target=ROOT/'artifacts/minecraft-pregen-world-v2.json';assert not target.exists();rp=ROOT/'artifacts/minecraft-world-final-host-v1.json';reference=json.loads(rp.read_text());assert reference['worldAndSaveVerifiedOnHost'] and reference['allDesktopNativesBlockedToPreventHostAwtLeak']
 source=Path(reference['outputDirectory'])/'game/saves/Demo_World';original=inspect_world(source);assert original['wasModded'] is False
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');out=Path('D:/PS4-Java-Builds/minecraft-pregen-world-v2')/('run-'+stamp);out.mkdir(parents=True);profile='pregen-'+stamp.lower();remote='/data/ps4java/performance-worlds/'+profile;game=out/'game';world=game/'saves/Demo_World';world.mkdir(parents=True)
 files=safe_files(source);copied=[];total=0
 for p,relative in files:
  before=binding(p);dest=world/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest);after=binding(p);copy=binding(dest);assert before==after and (copy['bytes'],copy['sha256'])==(before['bytes'],before['sha256']);total+=copy['bytes'];copied.append(dict(relative='game/saves/Demo_World/'+relative,source=before,local=copy,remote=remote+'/game/saves/Demo_World/'+relative))
 assert total<128*1024*1024 and not (world/'session.lock').exists()
 validation=inspect_world(world);assert validation['seed']==original['seed'] and validation['spawn']==original['spawn']
 options=game/'options.txt';options.write_text('onboardAccessibility:false\nrenderDistance:2\nsimulationDistance:5\ngraphicsMode:0\nmipmapLevels:0\nmaxFps:30\nenableVsync:false\nrenderClouds:false\nparticles:2\nentityShadows:false\nbiomeBlendRadius:0\n',encoding='utf-8')
 config_source=Path('D:/PS4-Java-Builds/minecraft-launch-content-delivery-v1/run-20261020T224255252551Z/launch.properties');config=config_source.read_text(encoding='utf-8');old='gameDir=/data/ps4java/minecraft-1.20.1/game';assert config.count(old)==1;config=config.replace(old,'gameDir='+remote+'/game');cfg=out/'launch.properties';cfg.write_text(config,encoding='utf-8')
 for p,relative in [(options,'game/options.txt'),(cfg,'launch.properties')]:copied.append(dict(relative=relative,local=binding(p),remote=remote+'/'+relative))
 manifest=out/'manifest.json';body=dict(schema=1,status='immutable_legitimate_saved_demo_world_control_ready',profileId=profile,remoteRoot=remote,remoteGameDir=remote+'/game',remoteConfig=remote+'/launch.properties',sourceReference=binding(rp),sourceWorldValidation=original,clonedWorldValidation=validation,sourceConfig=binding(config_source),launchConfig=binding(cfg),files=copied,fileCount=len(copied),totalBytes=sum(x['local']['bytes'] for x in copied),excludedNames=['session.lock'],onlyLaunchPropertyChanged='gameDir',originalClientUnmodified=True,demoRestrictionsPreserved=True,existingWorldsOverwritten=False,consoleTested=False,worldLoadOnPs4Verified=False,script=binding(__file__),validator=binding(HERE/'world_check_v2.py'))
 manifest.write_text(json.dumps(body,indent=2)+'\n',encoding='utf-8');report=dict(body,manifest=binding(manifest),outputDirectory=str(out));target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),files=body['fileCount'],bytes=body['totalBytes'],remoteGameDir=body['remoteGameDir'],fullChunks=validation['fullOverworldChunks'],spawn=validation['spawn'],seed=validation['seed'])),flush=True)
if __name__=='__main__':main()
