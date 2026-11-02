"""Retain game/suite rules and add mandatory compiled dispatch regression."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'native/minecraft-c1-v169/evidence.py'
text=source.read_text(encoding='utf-8').replace('v169-','v170-').replace("'1.69'","'1.70'").replace('hs_err_gpu1.69','hs_err_gpu1.70')
exec(compile(text,str(source),'exec'))
prior_evaluate=evaluate
def dispatch(rows,delivery,run):
    if type(rows)is not list or len(rows)!=2 or not all(type(r)is dict for r in rows):return False
    head,result=rows;identity=dict(appVersion='1.70',buildId=delivery['buildId'],runId=run,event='begin')
    if any(type(head.get(k))is not str or head[k]!=v for k,v in identity.items()):return False
    expected=dict(event='result',code=0,result=1,checks=16392,nullChecks=3,checksum=2503898681344,methodStatuses=[31,31,31],exception=False)
    if set(result)!=set(expected):return False
    for key,value in expected.items():
        if type(result[key])is not type(value)or result[key]!=value:return False
    return all(type(n)is int for n in result['methodStatuses'])
def evaluate(raw,delivery,run):
    result=prior_evaluate(raw,delivery,run)
    data=raw.get('v170-'+run+'-c1-dispatch.jsonl',b'')
    try:rows=[strict(l)for l in data.splitlines()if l.strip()]
    except (ValueError,UnicodeError):rows=[]
    passed=dispatch(rows,delivery,run);result['compiledDispatchRegressionVerified']=passed
    result['compiledDispatchRecords']=rows
    if not passed:
        result['actualGameC1MethodObserved']=False
        result['errors'].append('compiled virtual/interface/HashSet/null regression missing or failed')
    return result
