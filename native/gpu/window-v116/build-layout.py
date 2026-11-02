"""Derive public Mesa target ABI descriptors; execute no target code."""
from datetime import datetime,timezone
import ctypes,hashlib,json,re,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(path):
 p=Path(path).resolve()
 with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}
database=Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target/compile_commands.json')
entry=next(r for r in json.loads(database.read_text()) if r['file'].endswith('/wsi_common.c'))
parse=ctypes.windll.shell32.CommandLineToArgvW;parse.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_int)];parse.restype=ctypes.POINTER(ctypes.c_wchar_p)
count=ctypes.c_int();v=parse(entry['command'],ctypes.byref(count));args=[v[i] for i in range(count.value)];ctypes.windll.kernel32.LocalFree(v)
clean=[];i=0
while i<len(args):
 if args[i] in ('-MF','-MQ','-o','-c'):i+=2;continue
 if args[i]=='-MD':i+=1;continue
 clean.append(args[i]);i+=1
out=Path('D:/PS4-Java-Builds/gpu-window-layout-1.16')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
obj=out/'wsi-layout.o';command=clean+['-H','-c',str(HERE/'wsi_layout.c'),'-o',str(obj)]
p=subprocess.run(command,cwd=entry['directory'],capture_output=True,text=True,timeout=90);log=out/'compile.log';log.write_text(p.stdout+p.stderr)
if p.returncode:raise ValueError('Layout compiler failed: '+str(log))
b=obj.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);sections=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*64) for i in range(h[12])]
found=[]
for s in sections:
 if s[1]!=2:continue
 t=sections[s[6]];strings=b[t[4]:t[4]+t[5]]
 for symbol in struct.iter_unpack('<IBBHQQ',b[s[4]:s[4]+s[5]]):
  end=strings.find(b'\0',symbol[0]);name=strings[symbol[0]:end].decode('ascii')
  if name=='ps4java_wsi_layout':
   section=sections[symbol[3]];found.append(struct.unpack_from('<30I',b,section[4]+symbol[4]))
assert len(found)==1;values=found[0]
assert values[0]==0x70 and values[1]==0x40 and values[2]==0x15d0 and values[3]==0x300 and values[4]==0x4e8 and values[5]==9 and values[6]==0x30
names=['DEVICE_PHYSICAL','DEVICE_ALLOC','PHYSICAL_WSI','FORCE_HEADLESS','WSI_INTERFACES','HEADLESS_PLATFORM','IFACE_CREATE_SWAPCHAIN','CREATE_IMAGE','IMAGE_REQUIREMENTS','IMAGE_LAYOUT','ALLOCATE_MEMORY','BIND_IMAGE_MEMORY','MAP_MEMORY','UNMAP_MEMORY','WSI_BYTES','IFACE_BYTES','ALLOCATOR_ALLOCATION']
names+=['DEVICE_BYTES','DEVICE_CREATE_IMAGE','DEVICE_IMAGE_REQUIREMENTS','DEVICE_IMAGE_LAYOUT','DEVICE_ALLOCATE_MEMORY',
        'DEVICE_BIND_IMAGE_MEMORY','DEVICE_MAP_MEMORY','DEVICE_UNMAP_MEMORY','DEVICE_IMAGE_REQUIREMENTS2',
        'DEVICE_IMAGE_LAYOUT2','DEVICE_BIND_IMAGE_MEMORY2','DEVICE_MAP_MEMORY2','DEVICE_UNMAP_MEMORY2']
header=HERE/'wsi_layout.h';header.write_text('/* Generated public Mesa target ABI; see layout receipt. */\n'+''.join('#define PS4J_WSI_'+n+' '+str(x)+'U\n' for n,x in zip(names,values)))
inputs={}
for file in [__file__,HERE/'wsi_layout.c',database,args[0],log,obj,header]:r=binding(file);inputs[r['path']]=r
for line in p.stderr.splitlines():
 m=re.fullmatch(r'\.+ (.+)',line)
 if m:
  file=Path(m.group(1));file=file if file.is_absolute() else Path(entry['directory'])/file
  r=binding(file);inputs[r['path']]=r
report={'schema':1,'status':'passed_public_mesa_target_layout_derivation','values':dict(zip(names,values)),'command':command,'cwd':entry['directory'],'inputs':list(inputs.values()),'header':binding(header),'object':binding(obj),'consoleTested':False,'scope':'Native public target headers/options; initial seven offsets match the prior executable instructions and headless ICD enum. No runtime pointer validity or crash fix proof.'}
target=ROOT/'artifacts/gpu-window-layout-1.16.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'values':report['values'],'report':str(target)}))
