"""Create a separate1.39 recipe from the immutable1.38 source; no prior edits."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 source=ROOT/'native/selector-diagnostics-v138/build-session.py';target=Path(__file__).with_name('build-session.py');assert not target.exists()
 text=source.read_text().replace('1.38','@NEW_VERSION@').replace('1.37','1.38').replace('@NEW_VERSION@','1.39').replace('v138','@NEW_TAG@').replace('v137','v138').replace('@NEW_TAG@','v139')
 text=text.replace('selector','tcp').replace('Selector','Tcp')
 def edit(a,b,count=1):
  nonlocal text
  assert text.count(a)==count,(a,text.count(a));text=text.replace(a,b)
 edit("probe=read('nio-tcp-java-probe-v2.json');ref=read('nio-tcp-java-session-reference-v2.json');wake=read('nio-tcp-wakeup-deadlines-v2.json')","probe=read('nio-tcp-java-probe-v1.json');ref=read('nio-tcp-java-session-reference-v1.json')")
 edit("runtime['staticBindings']==4398 and runtime['preservedBindings']==4378","runtime['staticBindings']==4415 and runtime['preservedBindings']==4398")
 edit("probe['expectedChecks']==ref['expectedChecks']==40","probe['expectedChecks']==ref['expectedChecks']==32")
 edit("bind(ROOT/'artifacts/nio-tcp-java-probe-v2.json')","bind(ROOT/'artifacts/nio-tcp-java-probe-v1.json')",count=2)
 edit(" and len(wake['cases'])==2 and wake['productionSourceUnchanged']","")
 edit("(old,runtime,probe,ref,wake)","(old,runtime,probe,ref)")
 edit("native/nio-tcp-probe-v2/session.cpp","native/nio-tcp-probe-v1/session.cpp")
 edit("a='extern void ps4java_gpu_java_xml_json(FILE*);'","a='extern void ps4java_gpu_java_selector_json(FILE*);'")
 edit("a='ps4java_gpu_java_xml_json(out);'","a='ps4java_gpu_java_selector_json(out);'")
 edit("""text=replace(text,':/app0/runtime/ps4-xml-runtime-probe.jar"',':/app0/runtime/ps4-xml-runtime-probe.jar:/app0/runtime/ps4-tcp-runtime-probe.jar"')""","""text=replace(text,':/app0/runtime/ps4-selector-runtime-probe.jar"',':/app0/runtime/ps4-selector-runtime-probe.jar:/app0/runtime/ps4-tcp-runtime-probe.jar"')""")
 edit("c[c.index(old['activeJvmArchive']['path']):c.index(old['activeJvmArchive']['path'])]=[str(obj),runtime['nativeArchives'][0]['path']]","assert c.count(runtime['replacedArchive']['path'])==1;c[c.index(runtime['replacedArchive']['path'])]=runtime['nativeArchives'][0]['path']\n    c.insert(c.index(old['activeJvmArchive']['path']),str(obj))")
 text=text.replace('staticBindings=4398,baselineBindingsPreserved=4378','staticBindings=4415,baselineBindingsPreserved=4398').replace('staticBindings=4398,','staticBindings=4415,')
 edit("tcpWakeupReference=bind(ROOT/'artifacts/nio-tcp-wakeup-deadlines-v2.json'),","")
 edit("bind(ROOT/'artifacts/nio-tcp-java-session-reference-v2.json')","bind(ROOT/'artifacts/nio-tcp-java-session-reference-v1.json')")
 edit('tcpExpectedChecks=40','tcpExpectedChecks=32')
 edit('Adds20 real BSD tcp/pipe/Net initializer natives and one bounded40-check Java local readiness/wakeup/cleanup fixture.','Adds17 real IPv4 TCP/channel natives and one bounded32-check local connection/data/EOF/cleanup fixture.')
 edit('and GPU/input/audio/NIO/XML.','and GPU/input/audio/NIO/XML/selector.')
 target.write_text(text);print(target)
if __name__=='__main__':main()

