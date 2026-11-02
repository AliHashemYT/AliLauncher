"""Combined host workload only; no target execution or console receipt."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/xml-combined-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/xml-combined-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        inputs[value['path']]=value;return value
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);session=read('gpu-java-window-build-1.36.json');image=read('java-xml-image-v1.json');nio=read('nio-java-probe-reference-v1.json')
    jars=list({r['path']:r for group in ('minecraftPayloads','supportPayloads','nioPayloads','xmlPayloads') for n,r in session[group].items() if n.endswith('.jar')}.values())
    for r in jars:bind(r['path'],r)
    for r in nio['cases'][0]['stagedFiles'].values():bind(r['path'],r)
    command=next(c['command'] for c in image['commands'] if c['log']['path'].endswith('actual-source-xml-logging-reference.log'));options=command[1:command.index('-cp')]
    assert '-Xmx32m' in options
    source=out/'CombinedXmlReference.java';source.write_text('''public class CombinedXmlReference {
 public static void main(String[] args) throws Exception {
  int libraries=MinecraftLibrariesProbe.run(),lc=MinecraftLibrariesProbe.checks;
  int support=MinecraftSupportProbe.run(),sc=MinecraftSupportProbe.checks;
  int nio=NioFilesystemProbe.run(args[0],args[1]);
  int xml=XmlRuntimeProbe.run();
  if(libraries!=255||lc!=41||support!=63||sc!=35||nio!=7||NioFilesystemProbe.count(0)!=7||NioFilesystemProbe.count(1)!=20||NioFilesystemProbe.count(2)!=8||xml!=16)throw new AssertionError("Combined workload");
  System.out.println("COMBINED_XML_RESULT 127");
 }
}''');bind(source)
    env=dict(os.environ)
    for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
    def run(c,n):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    cp=os.pathsep.join(r['path'] for r in jars);classes=out/'classes';run([JDK/'bin/javac.exe','-source','17','-target','17','-cp',cp,'-d',classes,source],'compile-driver')
    temporary=out/'own-temporary.dat';home=nio['cases'][0]['javaHome'];text=run([JDK/'bin/java.exe',*options,'-Djava.home='+home,'-cp',str(classes)+os.pathsep+cp,'CombinedXmlReference',home,temporary],'execute-combined');assert 'COMBINED_XML_RESULT 127' in text and not temporary.exists()
    result=dict(schema=1,status='passed_combined_127_assertion_xml_library_nio_host_workload',sourceSession=bind(ROOT/'artifacts/gpu-java-window-build-1.36.json'),xmlImageBuild=bind(ROOT/'artifacts/java-xml-image-v1.json'),libraryChecks=76,nioChecks=35,xmlChecks=16,totalChecks=127,heapBytes=33554432,temporaryRemoved=True,sourceXmlPatchedIntoHostVm=True,hostHasItsOwnDesktopModuleGraph=True,consoleTested=False,hardwarePositiveAccepted=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Actual unchanged official dependency fixtures, NIO/fixed-vector crypto fixture and new source XML/Log4j lifecycle share one32MiB host VM. Host OS/natives and its own module graph remain; no GPU or console execution, actual Minecraft startup, entropy/TLS or performance claim.')
    for r in inputs.values():assert binding(r['path'])==r
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],checks=127,report=str(target))))
if __name__=='__main__':main()
