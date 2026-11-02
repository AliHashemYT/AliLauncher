"""Read-only legacy server work summaries. No account/world data and no inferred speedup."""
from pathlib import Path
import json,re,sys,hashlib
root=Path(sys.argv[1]).resolve();target=Path(sys.argv[2]).resolve();assert not target.exists()
allowed={"worldTick","terrain","decorate","lightColumn","loadChunk","saveChunk","scheduledTickSaveQuery","densityNoise"}
def binding(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
reports=[]
for directory in sorted(root.iterdir()):
 if not directory.is_dir() or directory.is_symlink():continue
 logs=[p for p in directory.glob("*-minecraft.log")if re.fullmatch(r"v2[0-9]{2}-[0-9]+-minecraft\.log",p.name)]
 if not logs:continue
 assert len(logs)==1,"Ambiguous run logs"
 p=logs[0];assert p.resolve().is_relative_to(root) and not p.is_symlink();text=p.read_text(encoding="utf8",errors="replace");windows=[];previous={};warnings=[]
 for line in text.splitlines():
  if "LEGACY189_PROGRESS " not in line:continue
  elapsed=re.search(r"elapsedMs=(\d+)",line);stages={}
  for name,count,total,maximum in re.findall(r"(\w+)Count=(\d+) sumUs=(\d+) maxUs=(\d+)",line):
   if name not in allowed:continue
   row=dict(cumulativeCalls=int(count),cumulativeWallUs=int(total),maxCompletedCallWallUs=int(maximum))
   if name in previous:
    before=previous[name];n=row["cumulativeCalls"]-before["cumulativeCalls"];t=row["cumulativeWallUs"]-before["cumulativeWallUs"]
    if n<0 or t<0:warnings.append("Counter reset: "+name)
    else:row.update(intervalCompletedCalls=n,intervalWallUs=t,intervalMeanCompletedCallUs=t/n if n else None)
   previous[name]=row.copy();stages[name]=row
  if elapsed and stages:windows.append(dict(elapsedMs=int(elapsed[1]),stages=stages))
 vm=list(directory.glob("*-vm-output.log"));gc=[]
 if len(vm)==1:gc=[float(x)for x in re.findall(r"Pause [^\r\n]*? (\d+(?:\.\d+)?)ms",vm[0].read_text(encoding="utf8",errors="replace"))]
 reports.append(dict(runId=directory.name,log=binding(p),serverWorkAvailable=bool(windows),windows=windows,counterWarnings=warnings,tickBacklogMs=list(map(int,re.findall(r"Running (\d+)ms behind",text))),gcPauseMs=dict(available=bool(vm),count=len(gc),sum=sum(gc),max=max(gc)if gc else None),timingScope="Completed-call wall times; nested stages overlap; not per-thread CPU or request-to-visible chunk latency. In-flight calls may not yet appear.",speedupOrFeaturePassInferred=False))
target.write_text(json.dumps(dict(schema=1,readOnly=True,reports=reports),indent=2)+"\n",encoding="utf8");print(target)
