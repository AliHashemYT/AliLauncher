"""Use actual new adapter with original signed game in diagnostic mode on PC."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
t=(ROOT/'native/minecraft-launch-v4/test-native-session.py').read_text().replace('minecraft-real-native-session-reference-v1','minecraft-interactive-native-reference-v1').replace('minecraft-real-native-session-v1','minecraft-interactive-native-reference-v1').replace('minecraft-real-launch-reference-v4','minecraft-interactive-java-reference-v2')
a="old=Path(host['outputDirectory']);config=old/'launch.properties';jdk="
b="old=Path(host['outputDirectory']);config=out/'launch.properties';game=out/'game';game.mkdir();(game/'options.txt').write_text('onboardAccessibility:false\\nrenderDistance:4\\nsimulationDistance:5\\nmaxFps:30\\n');cfg=(old/'launch.properties').read_text();oldgame=next(l.split('=',1)[1] for l in cfg.splitlines() if l.startswith('gameDir='));config.write_text(cfg.replace(oldgame,str(game).replace('\\\\','/')));jdk="
assert t.count(a)==1;t=t.replace(a,b).replace("inputs=[host['originalClient'],host['hostConfiguration']","inputs=[host['originalClient'],binding(config)")
t=t.replace('static void stage(const char* s)', 'extern "C" unsigned long long ps4java_mc_now_us(void){return GetTickCount64()*1000ULL+1;}\nstatic void stage(const char* s)')
t=t.replace("exe=out/'native-session.exe';compile=", "policyobj=out/'policy.o';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');q=subprocess.run(list(map(str,[llvm/'clang.exe','-std=c11','-O2','-I',HERE,'-c',HERE/'session_policy_v2.c','-o',policyobj])),env=env,capture_output=True,text=True,timeout=60);(out/'compile-policy.log').write_text(q.stdout+q.stderr);assert q.returncode==0\n    exe=out/'native-session.exe';compile=")
t=t.replace("'-I',out,'-I',ROOT/'native/minecraft-entry-probe-v2'", "'-I',out,'-I',HERE,'-I',ROOT/'native/minecraft-entry-probe-v2'")
t=t.replace("HERE/'session.cpp',source,'-o',exe", "HERE/'session.cpp',source,policyobj,'-o',exe")
p=HERE/'test-native-reference.py';assert not p.exists();p.write_text(t)
