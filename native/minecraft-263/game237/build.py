"""AliLauncher by AliHashemYT. Isolated genuine verifier integration over2.36.

Reuse the frozen incremental recipe; retain its no-follow and error-return
repairs. Only the Java25 private registry gains the real upstream verifier.
"""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game236/build.py'
text=source.read_text(encoding='utf8').replace('dev236','dev237').replace('v236','v237').replace('2.36','2.37').replace("replace('0.15','0.16')","replace('0.15','0.17')")
def once(a,b):
    global text
    assert text.count(a)==1,a;text=text.replace(a,b,1)
once('from common import *','from common import *\nfrom verifier import prepare')
once("    mainSource=gd/'game_main.cpp';",'''    text+='\nextern "C" void ali237_verifier_marker(int stage,int value){event(stage==1?"legacy-verifier-enter-major":"legacy-verifier-return",value);}\n'
    mainSource=gd/'game_main.cpp';'''.replace("text+='\n", "text+='\\n").replace(';}\n\'', ';}\\n\''))
once('    replacement={};gameObjects=list(game[\'objects\'])',"    verifier=prepare(gd,game);commands.extend(verifier['commands']);sources.extend(verifier['sources'])\n    replacement={};gameObjects=list(game['objects'])")
once("    link=list(game['linkCommand']);elf=gd/'game263.elf';", "    gameObjects=[next(x for x in verifier['objects'] if Path(x['path']).name=='orbis_zero_builtin_java.o') if Path(r['path']).name=='orbis_zero_builtin_java.o' else r for r in gameObjects]\n    link=list(game['linkCommand']);oldArchive=verifier['baselineArchive']['path'];assert link.count(oldArchive)==1;link[link.index(oldArchive)]=verifier['archive']['path'];elf=gd/'game263.elf';")
text=text.replace("HERE/'game236/build.py'","HERE/'game237/build.py'")
once('baseline235=bind(gamePath),nativeImageAndPreflightUnchanged=True',"baseline235=bind(gamePath),baselineRecipe=bind(HERE/'game236/build.py'),verifierProvider=bind(ROOT/'artifacts/minecraft263-verifier-v237.json'),nativeImageAndPreflightUnchanged=True")
exec(compile(text,str(source)+'-derived237','exec'))
