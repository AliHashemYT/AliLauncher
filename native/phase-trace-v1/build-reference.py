"""Exercise actual diagnostic sampler, including real152/153 trace replay."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, subprocess

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=digest)

def main():
    target=ROOT/'artifacts/phase-trace-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/phase-trace-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs=[binding(__file__),binding(HERE/'phase_trace.c'),binding(HERE/'reference.c')];commands=[]
    def run(command,name):
        command=list(map(str,command));result=subprocess.run(command,capture_output=True,text=True,timeout=60)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr);commands.append(dict(command=command,exitCode=result.returncode,log=binding(log)))
        assert result.returncode==0,result.stdout+result.stderr
        return result.stdout,result.stderr
    executable=out/'reference.exe';run([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror',HERE/'reference.c','-o',executable],'compile-actual-sampler-reference')
    text,_=run([executable,'edges'],'edge-and-saturation-cases');edge=int(re.fullmatch(r'EDGE_CHECKS ([0-9]+)\s*',text)[1])
    text,_=run([executable,'concurrent'],'eight-thread-atomic-accounting');concurrent=re.fullmatch(r'CONCURRENT_CALLS 80000 KEPT ([0-9]+) CHECKS ([0-9]+)\s*',text);assert concurrent
    observations=[]
    for version,runid,path in [
        ('1.52','2098680','D:/PS4-Java-Builds/gpu-window-console-1.52-preflight/run-20261020T192633590416Z'),
        ('1.53','2093572','D:/PS4-Java-Builds/gpu-window-console-1.53-preflight/run-20261020T204334511839Z')]:
        trace=Path(path)/('v'+version.replace('.','')+'-'+runid+'-trace.jsonl');inputs.append(binding(trace))
        records=[json.loads(line) for line in trace.read_text().splitlines()];stages=[r['javaStage'] for r in records if 'javaStage' in r]
        fixture=out/('stages-'+version+'.txt');fixture.write_text('\n'.join(stages)+'\n');inputs.append(binding(fixture))
        text,err=run([executable,'replay',fixture],'replay-actual-'+version);actual=text.splitlines();counts={};expected=[]
        for stage in stages:
            match=re.fullmatch(r'Zero VM phase (0|[1-9][0-9]*)',stage)
            if match and int(match[1])<4096:
                key=int(match[1]);n=counts[key]=counts.get(key,0)+1
                if n<=4 or n&(n-1)==0:expected.append(stage)
            else:expected.append(stage)
        assert actual==expected
        critical=lambda values:[s for s in values if not re.fullmatch(r'Zero VM phase (0|[1-9][0-9]*)',s)]
        assert critical(actual)==critical(stages)
        assert len(actual)<len(stages)//10
        m=re.fullmatch(r'REPLAY_TOTAL ([0-9]+) KEPT ([0-9]+)\s*',err);assert m and (int(m[1]),int(m[2]))==(len(stages),len(actual))
        observations.append(dict(appVersion=version,runId=runid,sourceTrace=binding(trace),originalJavaStageEvents=len(stages),sampledJavaStageEvents=len(actual),omittedRepeatedPhaseSamples=len(stages)-len(actual),allNonPhaseCheckpointsPreservedInOrder=True,fullPhaseCounts=counts))
    inputs.extend([binding(LLVM/'clang.exe'),binding(executable)])
    for row in inputs:assert binding(row['path'])==row
    value=dict(schema=1,status='passed_actual_phase_sampler_edges_concurrency_and_console_trace_replay',outputDirectory=str(out),source=binding(HERE/'phase_trace.c'),edgeChecks=edge,concurrentChecks=int(concurrent[2]),concurrentCalls=80000,concurrentKept=int(concurrent[1]),replays=observations,firstOccurrencesRetained=4,laterPowerOfTwoSamples=True,phaseSlots=4096,counterBytes=32768,unknownAndNoncanonicalMessagesAlwaysRetained=True,counterSaturationVisible=True,allNonPhaseCheckpointsPreservedInOrder=True,deadlineChanged=False,vmOrJavaCodeChanged=False,consoleTested=False,elapsedTimeImprovementMeasured=False,nativePlay=False,inputs=inputs,commands=commands,scope='Actual C observer tested on host and against exact real152/153 Java-stage streams. Only repeated canonical VM phase diagnostics sampled; all functional/lifecycle/TLS and unknown checkpoints remain durable. Predicts fewer synchronous diagnostic writes, not measured target speedup or a153 success.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],edgeChecks=edge,replays=[{k:v for k,v in x.items() if k in ('appVersion','originalJavaStageEvents','sampledJavaStageEvents')}for x in observations])))

if __name__=='__main__':main()
