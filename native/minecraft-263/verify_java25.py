"""Real Java25 bytecode smoke test on PC; explicitly reject Java17."""
from common import *
import struct,subprocess
out=output('java25-reference');commands=[]
def checked(c,label):
    r=run(c,out,label);commands.append(r);assert r['exitCode']==0,r['log']['path']
checked([JDK/'javac.exe','--release','25','-d',out,HERE/'Runtime25Smoke.java'],'compile-real-java25-bytecode')
data=(out/'Runtime25Smoke.class').read_bytes();assert data[:4]==b'\xca\xfe\xba\xbe' and struct.unpack('>H',data[6:8])[0]==69
checked([JDK/'java.exe','-Xms64m','-Xmx128m','-Xint','-cp',out,'Runtime25Smoke'],'execute-java25-interpreter-reference')
c1log=out/'c1.xml'
checked([JDK/'java.exe','-Xms64m','-Xmx128m','-XX:TieredStopAtLevel=1','-Xbatch','-XX:CompileThreshold=100','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(c1log),'-cp',out,'Runtime25Smoke'],'execute-java25-c1-reference')
import re
text=c1log.read_text(encoding='utf8')
assert any('compiler=\'c1\'' in m and "method='Runtime25Smoke arithmetic (I)I'" in m for m in re.findall(r'<nmethod\b[^>]*>',text)), 'C1 arithmetic compilation not observed'
old=ROOT/'.deps/jdk-17.0.16+8/bin/java.exe';p=subprocess.run([str(old),'-cp',str(out),'Runtime25Smoke'],capture_output=True,text=True,encoding='utf8',timeout=30)
log=out/'java17-rejection.log';log.write_text(p.stdout+p.stderr,encoding='utf8');assert p.returncode!=0 and 'UnsupportedClassVersionError' in p.stderr
report('java25-reference-v1.json',dict(schema=1,status='PC_Java25_smoke_and_Java17_rejection_passed',commands=commands,
    classFile=bind(out/'Runtime25Smoke.class'),classFileMajor=69,java17Rejection=bind(log),hostC1CompilationLog=bind(c1log),
    nativePS4RuntimeExecuted=False,ps4C1Java25Verified=False,workingJava17Changed=False))
