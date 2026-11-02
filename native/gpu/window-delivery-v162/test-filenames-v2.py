"""Actual156 filename regression applied to157 reader expressions."""
from pathlib import Path
import ast,hashlib,json,re
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-console-filename-reference-1.62-v2.json';assert not target.exists()
 session=json.loads((ROOT/'artifacts/gpu-java-window-build-1.62.json').read_text());p=HERE/'record-v2.py';tree=ast.parse(p.read_text());patterns={}
 for node in ast.walk(tree):
  if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('pattern','class_pattern') for t in node.targets):
   key=node.targets[0].id;patterns[key]=eval(compile(ast.Expression(node.value),str(p),'eval'),{'re':re,'delivery':{'buildId':session['buildId']}})
 prefix='v162-'+session['buildId']+'-2115413-';checks=0
 for suffix,expected in [('class-load.log',True),('classes.log',False),('class-loadXlog',False),('class-load.log/extra',False)]:assert bool(patterns['class_pattern'].fullmatch(prefix+suffix))==expected;checks+=1
 assert patterns['pattern'].fullmatch('v162-2115413-memory.jsonl');checks+=1
 assert not patterns['class_pattern'].fullmatch('v162-wrong-2115413-class-load.log');checks+=1
 assert not patterns['class_pattern'].fullmatch('v162-'+session['buildId']+'-'+'9'*21+'-class-load.log');checks+=1
 target.write_text(json.dumps(dict(schema=1,status='actual_class_load_suffix_and_memory_filename_regression_passed',checks=checks,reader=binding(p),test=binding(__file__),consoleTested=False,nativePlay=False),indent=2)+'\n');print(json.dumps(dict(report=str(target),checks=checks)))
if __name__=='__main__':main()
