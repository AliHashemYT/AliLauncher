"""Create isolated1.40 option integration from the accepted TCP session."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];target=Path(__file__).with_name('build-session.py');assert not target.exists()
text=(ROOT/'native/tcp-diagnostics-v139/build-session.py').read_text().replace('1.39','@NEW@').replace('1.38','1.39').replace('@NEW@','1.40').replace('v139','@NEW_TAG@').replace('v138','v139').replace('@NEW_TAG@','v140')
text=text.replace('tcp','options').replace('Tcp','Options')
def edit(a,b,count=1):
 global text
 assert text.count(a)==count,(a,text.count(a));text=text.replace(a,b)
edit("runtime['staticBindings']==4415 and runtime['preservedBindings']==4398","runtime['staticBindings']==4417 and runtime['preservedBindings']==4415")
edit("probe['expectedChecks']==ref['expectedChecks']==32","probe['expectedChecks']==ref['expectedChecks']==41")
text=text.replace('nio-options-java-probe-v1.json','nio-options-java-probe-v2.json').replace('nio-options-java-session-reference-v1.json','nio-options-java-session-reference-v2.json')
edit("a='extern void ps4java_gpu_java_selector_json(FILE*);'","a='extern void ps4java_gpu_java_tcp_json(FILE*);'")
edit("a='ps4java_gpu_java_selector_json(out);'","a='ps4java_gpu_java_tcp_json(out);'")
edit("text=replace(text,':/app0/runtime/ps4-selector-runtime-probe.jar\"',':/app0/runtime/ps4-selector-runtime-probe.jar:/app0/runtime/ps4-options-runtime-probe.jar\"')","text=replace(text,':/app0/runtime/ps4-tcp-runtime-probe.jar\"',':/app0/runtime/ps4-tcp-runtime-probe.jar:/app0/runtime/ps4-options-runtime-probe.jar\"')")
edit("assert c.count(runtime['replacedArchive']['path'])==1;c[c.index(runtime['replacedArchive']['path'])]=runtime['nativeArchives'][0]['path']\n    c.insert(c.index(old['activeJvmArchive']['path']),str(obj))","index=c.index(old['activeJvmArchive']['path']);c[index:index]=[str(obj),runtime['nativeArchives'][0]['path']]")
text=text.replace('staticBindings=4415,baselineBindingsPreserved=4398','staticBindings=4417,baselineBindingsPreserved=4415').replace('staticBindings=4415,','staticBindings=4417,').replace('optionsExpectedChecks=32','optionsExpectedChecks=41')
text=text.replace('add a bounded Java BSD options/pipe workload','add bounded Java socket-option checks')
text=text.replace('GPU/input/audio/NIO/XML/selector. Adds17 real IPv4 TCP/channel natives and one bounded32-check local connection/data/EOF/cleanup fixture.','GPU/input/audio/NIO/XML/selector/TCP. Adds2 actual socket-option JNI methods and one41-check local option/validation/cleanup fixture.')
text=text.replace('Target options/TCP/TLS/Minecraft remain unverified.','Target socket options/DNS/TLS/Minecraft remain unverified.')
target.write_text(text);print(target)
