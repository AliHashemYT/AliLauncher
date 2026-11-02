"""Complete mutable entry docs after immutable output checks already passed."""
from pathlib import Path
import ast,hashlib,json,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
receipt=ROOT/'artifacts/c1-performance-handoff-1.65-v1.json';report=json.loads(receipt.read_text(encoding='utf-8'));index=Path(report['newBuildIndex']['path']);data=index.read_bytes();assert hashlib.sha256(data).hexdigest()==report['newBuildIndex']['sha256']
ancestor=Path('D:/PS4-Java-Builds/gpu-window-delivery-1.64/run-20261021T212804938839Z/preservation-index.json');frozen=json.loads(ancestor.read_text(encoding='utf-8'))
def all_paths(value):
 result=set()
 if isinstance(value,dict):
  for k,v in value.items():
   if isinstance(v,str) and (v.startswith('H:') or v.startswith('D:')):result.add(str(Path(v).resolve()))
   elif isinstance(v,(dict,list)):result.update(all_paths(v))
 elif isinstance(value,list):
  for v in value:result.update(all_paths(v))
 return result
locked=all_paths(frozen)|all_paths(json.loads(data))
tree=ast.parse((HERE/'finalize.py').read_text(encoding='utf-8'));assignment=next(n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='notice' for t in n.targets));notice=ast.literal_eval(assignment.value)
for relative in ['README.md','docs/agent-handoff.md']:
 path=ROOT/relative;assert str(path.resolve()) not in locked
 text=path.read_text(encoding='utf-8');assert notice.splitlines()[0] not in text
 lines=text.splitlines(keepends=True);lines.insert(1 if lines and lines[0].startswith('# ') else 0,'\n'+notice);path.write_text(''.join(lines),encoding='utf-8',newline='\n')
for row in json.loads(data)['files']:os.chmod(row['path'],0o444)
for path in [receipt,index,HERE/'finalize-entry-docs.py']:os.chmod(path,0o444)
print(json.dumps(dict(status='handoff_entry_docs_completed_outputs_preserved',handoff=str(receipt),protectedFiles=len(json.loads(data)['files']))))
