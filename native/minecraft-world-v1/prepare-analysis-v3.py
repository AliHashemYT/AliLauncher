"""Select and verify a real receiver run instead of assuming receipt fields."""
from pathlib import Path
HERE=Path(__file__).parent
t=(HERE/'analyze163-v2.py').read_text()
a="ap=argparse.ArgumentParser();ap.add_argument('receipt');args=ap.parse_args();path=Path(args.receipt).resolve();r=json.loads(path.read_text());assert r['appVersion']=='1.63'"
b="""ap=argparse.ArgumentParser();ap.add_argument('receipt');ap.add_argument('--run');args=ap.parse_args();path=Path(args.receipt).resolve();r=json.loads(path.read_text())
 assert binding(r['delivery']['path'])==r['delivery'];delivery=json.loads(Path(r['delivery']['path']).read_text());assert delivery['appVersion']=='1.63' and delivery['buildId']==r['buildId'] and delivery['package']['sha256']==r['packageSha256']
 runs={str(row['runId']) for row in r['runs']};assert runs and (args.run in runs if args.run else len(runs)==1),'Select --run explicitly for multiple captured runs';run=args.run or next(iter(runs))"""
assert t.count(a)==1;t=t.replace(a,b).replace("str(r['runId'])","run").replace("runId=r['runId']","runId=run")
p=HERE/'analyze163-v3.py';assert not p.exists();p.write_text(t)
print(p)
