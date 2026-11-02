"""Preserve every available 1.79 session separately, one FTP connection at a time."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json,re,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]

def main():
 out=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.79')/datetime.now(timezone.utc).strftime('all-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 with FTP(timeout=20)as f:
  f.connect('192.168.1.18',2121);f.login();f.cwd('/data/ps4java/gpu-probe')
  rows=[]
  for n in f.nlst():
   name=Path(n).name;m=re.fullmatch(r'v179-([0-9]{1,20})-trace.jsonl',name)
   if m:rows.append(dict(runId=m[1],trace=name,mdtm=f.sendcmd('MDTM '+name)))
 assert rows and len(rows)<=64
 rows.sort(key=lambda r:r['mdtm']);(out/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
 receipts=[]
 for row in rows:
  r=subprocess.run([sys.executable,'-u',str(ROOT/'native/minecraft-c1-v179/collect_v3.py'),'--run',row['runId']],cwd=ROOT,capture_output=True,text=True,timeout=330)
  (out/(row['runId']+'-collector.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
  result=json.loads(r.stdout.splitlines()[-1]);receipts.append(result);print(json.dumps(result),flush=True)
 (out/'receipt.json').write_text(json.dumps(dict(schema=1,inventory=rows,sessions=receipts),indent=2)+'\n');print(str(out/'receipt.json'))

if __name__=='__main__':main()
