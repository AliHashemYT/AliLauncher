"""Bind corrected audio discovery, integrity, real host tests and preserved run."""
from pathlib import Path
from datetime import datetime,timezone
import json,os
from build import ROOT,HERE,bind,checked

def main():
 target=ROOT/'artifacts/minecraft-c1-handoff-1.74-v1.json';assert not target.exists()
 paths=[ROOT/'artifacts'/name for name in ('minecraft-c1-build-1.74-v1.json','minecraft-c1-reference-1.74-v1.json','minecraft-c1-package-1.74-v1.json','minecraft-c1-delivery-1.74-v1.json','openal-cwd-build-1.74-v1.json','openal-cwd-reference-1.74-v1.json','minecraft-c1-1.73-outcome-v1.json')]
 b,r,p,d,a,ar,o=[json.loads(path.read_text())for path in paths]
 assert r['build']==bind(paths[0])and p['sourceSession']==bind(paths[0])
 assert b['buildId']==p['buildId']==d['buildId']and d['transferVerified']
 assert p['package']==d['package']and d['packageReadback']['sha256']==p['package']['sha256']
 for row in (b['executable'],b['activeJvmArchive'],p['package'],d['packageReadback']):checked(row)
 for report in (r,a,ar):
  for c in report['commands']:checked(c['log']);assert c['exitCode']==c.get('expectedExitCode',0)
 parent=json.loads(checked(b['baseline']).read_text());assert b['activeJvmArchive']==parent['activeJvmArchive']and b['minecraftLaunchPayloads']==parent['minecraftLaunchPayloads']
 assert ar['actualJavaHrtfQueries']==24 and ar['caseCount']==6
 assert a['variants']['orbis']['changedMembers']==['helpers.cpp.o#1']
 payloads={row['target']:row for row in p['payloads']}
 for name,expected in b['minecraftLaunchPayloads'].items():assert payloads[name]['actualBytes']==expected['bytes']and payloads[name]['actualSha256']==expected['sha256']
 out=Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.74')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 files=set(path.resolve()for path in paths)
 for folder in (HERE,Path(b['outputDirectory']),Path(p['outputDirectory']),Path(r['commands'][0]['log']['path']).parent,Path(a['outputDirectory']),Path(ar['outputDirectory'])):
  files.update(path.resolve()for path in folder.rglob('*')if path.is_file()and '__pycache__'not in path.parts)
 files.add((ROOT/'docs/native-orbiscraft-1.73-audio-abort-and-1.74.md').resolve())
 for row in [o['evidence'],o['kernelLog'],o['kernelSymbolization']]+o['rawFiles']:checked(row);files.add(Path(row['path']).resolve())
 rows=[bind(path)for path in sorted(files)];index=out/'completed-output-index.json';index.write_text(json.dumps(dict(schema=1,files=rows,ancestorHandoff=bind(ROOT/'artifacts/minecraft-c1-handoff-1.73-v1.json')),indent=2)+'\n')
 report=dict(schema=1,status='native_OpenAL_HRTF_cwd_abort_corrected_candidate_delivered_console_pending',appVersion='1.74',buildId=b['buildId'],
  remotePath=d['remotePath'],package=p['package'],fullReadbackSha256=d['packageReadback']['sha256'],build=bind(paths[0]),reference=bind(paths[1]),packageReport=bind(paths[2]),delivery=bind(paths[3]),
  nativeAudioBuild=bind(paths[4]),nativeAudioReference=bind(paths[5]),prior173Outcome=bind(paths[6]),completedOutputIndex=bind(index),
  confirmed173Cause='Uncaught filesystem_error: OpenAL HRTF optional local search invokes unsupported getcwd through throwing current_path; native abort on render thread.',
  all568JvmArchiveMembersUnchangedFrom173=True,actualBridgeAndGamePayloadsUnchangedFrom173=True,onlyOpenALHelperMemberChanged=True,
  actualWorkerChecks=78,actualHostHrtfQueries=24,actualHostAudioCases=6,normalMode='gameplay',legacyProbesDefault=False,normalGameplayTimer=False,
  console174Started=False,console174StabilityVerified=False,consoleAudioVerified=False,consoleSafeLargerHeapVerified=False,savesModified=False,consoleControlled=False,
  nextAction='Manual install1.74 and launch. Check title, Play Demo World without reset, movement/audio, Save and Quit, reload, Quit Game. On freeze leave open for FTP inspection; on crash collect.py then collect-klog.py.')
 target.write_text(json.dumps(report,indent=2)+'\n')
 for row in rows:os.chmod(row['path'],0o444)
 os.chmod(index,0o444);os.chmod(target,0o444)
 print(json.dumps(dict(report=str(target),remote=d['remotePath'],sha256=p['package']['sha256'],filesPreserved=len(rows))))

if __name__=='__main__':main()
