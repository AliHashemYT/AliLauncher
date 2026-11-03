"""AliLauncher by AliHashemYT. Actual26.3 bootstrap repair, separate revision."""
import json,runpy,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'game237'))
previous=runpy.run_path(str(here.parent/'game237/build.py'),run_name='derive238')
text=previous['text'].replace('dev237','dev238').replace('v237','v238').replace('2.37','2.38').replace("replace('0.15','0.17')","replace('0.15','0.18')")
def once(a,b):
    global text
    assert text.count(a)==1,a;text=text.replace(a,b,1)
once('from verifier import prepare','from native238 import prepare')
once("    verifier=prepare(gd,game);commands.extend(verifier['commands']);sources.extend(verifier['sources'])\n",'')
once("    oldGameDir=Path(game['outputDirectory']);", "    verifier=prepare(gd,game);commands.extend(verifier['commands']);sources.extend(verifier['sources'])\n    oldGameDir=Path(game['outputDirectory']);")
once("    (fd/'identity.h').write_text(","""    identity=gd/'java25_identity.h';prefix=identity.read_text(encoding='utf8').split('struct GameInput{')[0]
    identity.write_text(prefix+'struct GameInput{const char*path;unsigned long long bytes;const char*sha;};\\nstatic const GameInput game_inputs[]={\\n'+''.join('{'+json.dumps(r['target'])+','+str(r['file']['bytes'])+'ULL,"'+r['file']['sha256']+'"},\\n' for r in verifier['preflight'])+'};\\n',encoding='utf8')
    (fd/'identity.h').write_text(""")
once("    mainSource=gd/'game_main.cpp';", "    assert text.count(verifier['originalGLClasspath'])==1;text=text.replace(verifier['originalGLClasspath'],'/app0/game263/'+Path(next(r['file']['path'] for r in verifier['packaged'] if Path(r['target']).name.startswith('lwjgl-opengl-'))).name)\n    mainSource=gd/'game_main.cpp';")
once("('transaction.o',HERE/'game236/transaction.cpp'),('handoff.o',handoff)","('transaction.o',HERE/'game236/transaction.cpp'),('handoff.o',handoff),('builtin-table.o',Path(verifier['builtinTableSource']['path']))")
once("    command(link,'link-game236-with-unchanged-Java25-runtime')", "    old=verifier['scopeReplacement']['old']['path'];assert link.count(old)==1;link[link.index(old)]=verifier['scopeReplacement']['new']['path']\n    pos=link.index('--end-group');link[pos:pos]=[verifier['glArchive']['path'],*[r['path'] for r in verifier['mesaArchives']]]\n    link[1:1]=[s for s in verifier['extraLinkFlags'] if s not in link]\n    command(link,'link-game238-with-real-GL-and-filesystem')")
text=text.replace("HERE/'game237/build.py'","HERE/'game238/build.py'")
once("verifierProvider=bind(ROOT/'artifacts/minecraft263-verifier-v238.json'),nativeImageAndPreflightUnchanged=True", "verifierProvider=bind(ROOT/'artifacts/minecraft263-verifier-v237.json'),bootstrapProvider=bind(ROOT/'artifacts/minecraft263-bootstrap-v238.json'),packaged=verifier['packaged'],preflight=verifier['preflight'],classpath=verifier['classpath'],nativeImageAndPreflightUnchanged=False")
exec(compile(text,str(here/'build.py')+'-derived','exec'))
