"""Execute the public SELF converter and original TLS validator on actual ELFs."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,os,subprocess
from build import binding
ROOT=Path(__file__).resolve().parents[3]
rpath=ROOT/'artifacts/gpu-java-window-build-1.42.json';r=json.loads(rpath.read_text());assert r['loaderTlsAlignment']==32
bad=Path('D:/PS4-Java-Builds/gpu-java-package-1.19/run-20261015T192927899487Z');validator=bad/'verify_java_gpu_artifacts.py'
spec=importlib.util.spec_from_file_location('tls_actual',validator);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
bad_elf=Path('D:/PS4-Java-Builds/gpu-java-audio-1.19/run-20261015T192221892893Z/gpu-java-audio.elf');bad_oelf=bad/'gpu-java-session.oelf'
try:v.validate_tls_layout(bad_elf,bad_oelf)
except ValueError as error:assert str(error)=='Converted TLS padding moves initialized data away from compiled static TLS offsets'
else:raise AssertionError('Original real TLS mismatch accepted')
out=Path('D:/PS4-Java-Builds/gpu-audio-tls-reference-1.42')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
tool=ROOT/'.deps/openorbis-0.5.4/bin/windows/create-fself.exe';auth=ROOT/'native/ps4/self-authinfo.hex';oelf=out/'audio.oelf';eboot=out/'eboot.bin'
cmd=list(map(str,[tool,'-in',r['executable']['path'],'-out',oelf,'--eboot',eboot,'--paid','0x3800000000000011','--authinfo',auth.read_text().strip()]))
env=dict(os.environ);env['OO_PS4_TOOLCHAIN']=str(ROOT/'.deps/openorbis-0.5.4');env['PATH']=str(ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin')+os.pathsep+env.get('PATH','')
p=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=180);log=out/'convert.log';log.write_text(p.stdout+p.stderr);assert p.returncode==0
tls=v.validate_tls_layout(Path(r['executable']['path']),oelf)
proof=dict(schema=1,status='passed_actual_audio_tls_conversion',sourceExecutable=r['executable'],convertedOelf=binding(oelf),tls=tls,originalActualMismatchRejected=True,loaderTlsAlignment=32,compiledTlsBytes=r['compiledTlsBytes'],inputs=[binding(p) for p in [__file__,rpath,validator,bad_elf,bad_oelf,tool,auth,log]],consoleTested=False,nativePlay=False,scope='Actual public SELF conversion preserves the compiler static TLS block after32-byte input alignment/padding. The original failing ELF/OELF pair is rejected by the unchanged validator. No target execution claim.')
target=ROOT/'artifacts/gpu-audio-tls-reference-1.42.json';target.write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(dict(status=proof['status'],report=str(target))))
