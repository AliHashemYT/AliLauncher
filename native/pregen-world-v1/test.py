"""Real fixture parsing and negative container/path/FTP simulations, no network."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import copy,importlib.util,io,json,sys,time
from world_check_v2 import binding,inspect_world,Nbt,region,inflated
import stage
ROOT=Path(__file__).resolve().parents[2]
class FakeFtp:
 def __init__(self):self.dirs={'/data/ps4java','/data/ps4java/other-profile'};self.files={'/data/ps4java/other-profile/level.dat':b'untouched'};self.current='/data/ps4java';self.stores=[];self.corrupt=False
 def path(self,p):return str(PurePosixPath(p) if p.startswith('/') else PurePosixPath(self.current)/p)
 def voidcmd(self,p):assert p=='TYPE I'
 def cwd(self,p):assert self.path(p) in self.dirs;self.current=self.path(p)
 def nlst(self):return sorted(p for p in self.dirs|set(self.files) if str(PurePosixPath(p).parent)==self.current)
 def mkd(self,p):p=self.path(p);assert p not in self.dirs and p not in self.files and str(PurePosixPath(p).parent) in self.dirs;self.dirs.add(p)
 def storbinary(self,command,stream,blocksize):
  assert command.startswith('STOR ');p=self.path(command[5:]);assert p not in self.files;data=bytearray()
  while b:=stream.read(blocksize):data.extend(b)
  self.files[p]=bytes(data);self.stores.append(p)
 def size(self,p):return len(self.files[self.path(p)])
 def retrbinary(self,command,callback,blocksize):
  assert command.startswith('RETR ');data=self.files[self.path(command[5:])]
  if self.corrupt and data:data=bytes([data[0]^1])+data[1:]
  for i in range(0,len(data),blocksize):callback(data[i:i+blocksize])
def main():
 target=ROOT/'artifacts/minecraft-pregen-world-reference-v1.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-pregen-world-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);checks=[]
 def check(name,fn,negative=False):
  try:fn()
  except (ValueError,AssertionError,UnicodeDecodeError):
   assert negative,name
  else:assert not negative,name
  checks.append(name)
 r=json.loads((ROOT/'artifacts/minecraft-pregen-world-v3.json').read_text(encoding='utf-8'));check('actual_local_fixture_sha_and_destination_bounds',lambda:stage.validate(r));v=inspect_world(Path(r['outputDirectory'])/'game/saves/Demo_World');assert v['fullOverworldChunks']==v['litOverworldChunks']==529 and v['spawn3x3Full'] and v['player3x3Full'];checks.append('actual_529_full_lit_chunks_and_ready_spawn')
 check('valid_empty_compound',lambda:Nbt(b'\x0a\x00\x00\x00').root());check('truncated_nbt',lambda:Nbt(b'\x0a\x00').root(),True);check('trailing_nbt',lambda:Nbt(b'\x0a\x00\x00\x00X').root(),True);check('unknown_tag',lambda:Nbt(b'\x0a\x00\x00\x0d\x00\x00').root(),True);check('negative_array_length',lambda:Nbt(b'\x0a\x00\x00\x07\x00\x01x\xff\xff\xff\xff\x00').root(),True)
 terrain=next(Path(x['file']['path']) for x in v['regions'] if Path(x['file']['path']).parent.name=='region');original=terrain.read_bytes();first=next(i for i in range(1024) if int.from_bytes(original[i*4:i*4+4],'big'));location=int.from_bytes(original[first*4:first*4+4],'big');offset,count=location>>8,location&255
 for name,mutate in [('bad_sector_alignment',lambda b:b+b'X'),('invalid_header_sector',lambda b:b[:first*4]+((1<<8)|count).to_bytes(4,'big')+b[first*4+4:]),('external_payload_flag',lambda b:b[:offset*4096+4]+bytes([b[offset*4096+4]|128])+b[offset*4096+5:]),('oversized_chunk_length',lambda b:b[:offset*4096]+(count*4096).to_bytes(4,'big')+b[offset*4096+4:])]:
  d=out/name;d.mkdir();p=d/terrain.name;p.write_bytes(mutate(original));check(name,lambda p=p:region(p,True),True)
 for name,mutate in [('path_escape',lambda q:q['files'][0].update(relative='../outside')),('absolute_path',lambda q:q['files'][0].update(relative='/data/outside')),('session_lock',lambda q:q['files'][0].update(relative='game/saves/Demo_World/session.lock')),('wrong_remote_root',lambda q:q.update(remoteRoot='/data/ps4java/minecraft-1.20.1/game'))]:
  q=copy.deepcopy(r);mutate(q);check(name,lambda q=q:stage.validate(q),True)
 good=FakeFtp();proof=stage.transfer(good,r,io.StringIO(),time.monotonic()+30);assert proof['allFullReadbacksVerified'] and proof['fileCount']==24 and good.files['/data/ps4java/other-profile/level.dat']==b'untouched' and all(p.startswith(r['remoteRoot']+'/') for p in good.stores);checks.append('actual_transfer_algorithm_full_readbacks_and_other_profile_preserved')
 exists=FakeFtp();exists.dirs|={'/data/ps4java/performance-worlds',r['remoteRoot']};check('existing_profile_rejected_before_any_store',lambda:stage.transfer(exists,r,io.StringIO(),time.monotonic()+30),True);assert not exists.stores
 bad=FakeFtp();bad.corrupt=True;check('corrupt_readback_rejected',lambda:stage.transfer(bad,r,io.StringIO(),time.monotonic()+30),True);assert bad.files['/data/ps4java/other-profile/level.dat']==b'untouched'
 proof=dict(schema=1,status='actual_saved_world_container_and_safe_staging_negative_cases_passed',checks=len(checks),cases=checks,sourceFixture=binding(ROOT/'artifacts/minecraft-pregen-world-v3.json'),source=binding(__file__),validator=binding(Path(__file__).with_name('world_check_v2.py')),stageScript=binding(Path(__file__).with_name('stage.py')),fullOverworldChunks=529,spawn3x3Full=True,player3x3Full=True,realNetworkUsed=False,ftpSimulationExplicit=True,actualPs4WorldLoaded=False,originalWorldFilesMutated=False)
 target.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),checks=len(checks))),flush=True)
if __name__=='__main__':main()
