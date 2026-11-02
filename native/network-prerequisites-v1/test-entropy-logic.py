"""Run the unchanged Java entropy method with explicit host-only supplied SPI.

The deterministic provider checks fixture validation/cleanup, not randomness.
It is never packaged in the runtime or offered as an authentication fallback.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
    p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    target=ROOT/'artifacts/network-prerequisites-entropy-logic-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/network-prerequisites-entropy-logic-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    refp=ROOT/'artifacts/network-prerequisites-reference-v1.json';ref=json.loads(refp.read_text());assert binding(ref['source']['path'])==ref['source'] and binding(ref['probeJar']['path'])==ref['probeJar']
    driver=out/'EntropyLogicReference.java';driver.write_text('''import java.security.*;
import java.util.*;
public class EntropyLogicReference {
 static String mode; static int counter=0; static List<byte[]> seen=new ArrayList<>();
 public static class FixtureProvider extends Provider {
  public FixtureProvider(){super("SUN","0.0","Supplied deterministic fixture ONLY");put("SecureRandom.NativePRNGNonBlocking",SourceSpi.class.getName());}}
 public static class SourceSpi extends SecureRandomSpi {
  protected void engineSetSeed(byte[] seed){}
  protected void engineNextBytes(byte[] data){if(data==null)throw new NullPointerException();seen.add(data);if(mode.equals("no-fill"))return;Arrays.fill(data,(byte)(mode.equals("repeat")?108:++counter));}
  protected byte[] engineGenerateSeed(int n){if(n<0)throw new IllegalArgumentException();byte[] b=new byte[mode.equals("wrong-seed")&&n==32?1:n];if(!mode.equals("zero-seed"))Arrays.fill(b,(byte)77);seen.add(b);return b;}}
 public static void main(String[] args)throws Exception{
  mode=args[0];Security.removeProvider("SUN");Security.insertProviderAt(new FixtureProvider(),1);
  boolean passed=false;int count=0;try{count=NetworkPrerequisitesProbe.entropy();passed=count==12;}catch(IllegalStateException expected){}
  if(passed!=mode.equals("valid"))throw new AssertionError("Wrong validation outcome");
  for(byte[] b:seen)for(byte v:b)if(v!=0)throw new AssertionError("Production finally did not clear sample arrays");
  System.out.println("ENTROPY_LOGIC_RESULT "+mode+" "+passed+" "+count+" arraysCleared "+seen.size());}}
''')
    env=dict(os.environ)
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    commands=[]
    def run(c,n):
        c=list(map(str,c));p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=40);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=binding(log)));assert p.returncode==0,str(log);return p.stdout
    run([JDK/'bin/javac.exe','-cp',ref['probeJar']['path'],'-d',out/'driver',driver],'compile-supplied-driver');cases=[]
    for mode in ('valid','no-fill','repeat','zero-seed','wrong-seed'):
        text=run([JDK/'bin/java.exe','-Xms8m','-Xmx128m','-cp',str(out/'driver')+os.pathsep+ref['probeJar']['path'],'EntropyLogicReference',mode],'execute-'+mode);assert 'ENTROPY_LOGIC_RESULT '+mode in text;cases.append(dict(name=mode,output=text.strip()))
    value=dict(schema=1,status='passed_actual_entropy_fixture_with_supplied_host_spi',checks=5,cases=cases,productionJavaMethodUnchanged=True,sampleArraysClearedOnSuccessAndFailure=True,deterministicProviderInjected=True,providerIncludedInTargetJar=False,secureEntropyEstablished=False,consoleTested=False,nativePrngExecuted=False,inputs=[binding(__file__),binding(driver),binding(refp),ref['source'],ref['probeJar'],binding(JDK/'bin/java.exe'),binding(JDK/'bin/javac.exe')],commands=commands,scope='Actual production entropy method validation and finally cleanup only, with a supplied deterministic host provider. No crypto/randomness, Unix native provider, target entropy or TLS success.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],checks=5,report=str(target))))
if __name__=='__main__':main()
