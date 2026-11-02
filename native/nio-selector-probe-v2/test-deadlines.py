"""Prove false wakeups cannot pass merely because a timed select expires."""
from datetime import datetime,timezone
from pathlib import Path
import json,os,subprocess
from build import ROOT,HERE,JDK,binding

def main():
    target=ROOT/'artifacts/nio-selector-wakeup-deadlines-v2.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-selector-wakeup-deadlines-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs=[];commands=[];cases=[];p=ROOT/'artifacts/nio-selector-java-probe-v2.json';build=json.loads(p.read_text());inputs+=[binding(p),binding(__file__),binding(HERE/'build.py')]
    source=HERE/'SelectorRuntimeProbe.java';assert binding(source)==build['source'];inputs.append(binding(source));original=source.read_text()
    env=dict(os.environ)
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    for name,anchor in [('lost-preselect','                    selector.wakeup();'),('lost-worker','            selector.wakeup();\n            selector.wakeup();')]:
        assert original.count(anchor)==1
        folder=out/name;folder.mkdir();src=folder/source.name;src.write_text(original.replace(anchor,'/* test-only suppressed wakeup */'));inputs.append(binding(src))
        for c,expected in [([JDK/'bin/javac.exe','-d',folder,src],0),([JDK/'bin/java.exe','-Xms32m','-Xmx32m','-Dps4java.selector.requireKqueue=false','-cp',folder,'SelectorRuntimeProbe'],1)]:
            c=list(map(str,c));inputs.append(binding(c[0]));r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=20);log=folder/('compile.log' if expected==0 else 'rejected.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,expectedFailure=bool(expected),log=binding(log)))
            assert (r.returncode==0)==(expected==0),str(log)
            if expected:assert 'selector check ' in r.stderr;cases.append(dict(name=name,rejected=True,log=binding(log)))
    result=dict(schema=1,status='rejected_lost_wakeups_before_select_and_in_worker',probeBuild=binding(p),cases=cases,productionSourceUnchanged=binding(source)==build['source'],
                commands=commands,inputs=inputs,consoleTested=False,scope='Two temporary test-only source mutations remove real wakeups; both fail the shorter completion deadline. Canonical fixture/JAR unchanged. PC fixture-logic proof, not a BSD target result.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],cases=2,report=str(target))))
if __name__=='__main__':main()
