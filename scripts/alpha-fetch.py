#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Download only reviewed public build inputs. No receipt paths, accounts or game
content. This fetch stage alone is NOT a complete native runtime build.
"""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys, urllib.parse
ROOT=Path(__file__).resolve().parents[1]

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def validate(row):
    if not row['id'].replace('-','').isalnum():raise ValueError('Invalid dependency identifier')
    if Path(row['filename']).name!=row['filename'] or any(c in row['filename'] for c in '/\\:'):raise ValueError('Unsafe dependency filename')
    if len(row['sha256'])!=64 or any(c not in '0123456789abcdef' for c in row['sha256']):raise ValueError('Dependency checksum required')
    u=urllib.parse.urlsplit(row['url'])
    if u.scheme!='https' or not u.hostname or u.username or u.password or u.fragment:raise ValueError('Public HTTPS source required')
    if not row.get('license') or not row.get('licenseReview'):raise ValueError('License provenance required')

def fetch(row,cache,offline=False):
    validate(row);cache.mkdir(parents=True,exist_ok=True);target=cache/row['filename']
    if target.is_symlink():raise ValueError('Dependency symlinks refused')
    if target.exists():
        if not target.is_file() or digest(target)!=row['sha256']:raise ValueError('Cached dependency checksum mismatch: '+row['id'])
        return target
    if offline:raise ValueError('Dependency not cached: '+row['id'])
    partial=target.with_name(target.name+'.partial')
    if partial.exists() or partial.is_symlink():raise ValueError('Incomplete dependency preserved; inspect/remove only that partial before retry: '+row['id'])
    curl='curl.exe' if os.name=='nt' else 'curl'
    args=[curl,'--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https',
          '--connect-timeout','20','--max-time','600','--max-filesize',str(row.get('maxBytes',1024*1024*1024)),
          '--output',str(partial),row['url']]
    subprocess.run(args,check=True,timeout=620)
    if partial.is_symlink() or digest(partial)!=row['sha256']:raise ValueError('Downloaded dependency checksum mismatch: '+row['id'])
    partial.replace(target);return target

def fetch_source(row,cache,offline=False):
    import re
    if not re.fullmatch('[a-z0-9-]+',row['id']) or not re.fullmatch('[0-9a-f]{40}',row['commit']):raise ValueError('Exact source identifier/commit required')
    u=urllib.parse.urlsplit(row['url'])
    if u.scheme!='https' or u.hostname!='github.com' or u.username or u.password or u.query or u.fragment:raise ValueError('Pinned public GitHub source required')
    target=(cache/(row['id']+'-'+row['commit'])).resolve()
    if cache.is_symlink() or target.parent!=cache.resolve():raise ValueError('Source checkout escaped cache')
    def git(*args):
        command=['git','-c','safe.directory='+str(target),'-c','core.autocrlf=false','-c','credential.helper=',*args]
        return subprocess.run(command,cwd=target,check=True,capture_output=True,text=True,timeout=600).stdout.strip()
    if not target.exists():
        if offline:raise ValueError('Pinned source not cached: '+row['id'])
        target.mkdir(parents=True)
        git('init');git('remote','add','origin',row['url'])
        git('fetch','--depth=1','origin',row['commit']);git('checkout','--detach',row['commit'])
    if not (target/'.git').is_dir() or git('remote','get-url','origin')!=row['url']:raise ValueError('Unrecognized source cache preserved')
    if git('rev-parse','HEAD')!=row['commit'] or git('status','--porcelain','--untracked-files=all'):raise ValueError('Pinned source changed; existing work preserved')
    if row.get('tree') and git('rev-parse','HEAD^{tree}')!=row['tree']:raise ValueError('Pinned source tree differs')
    return target

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cache',type=Path,default=ROOT/'.deps/alpha-downloads')
    p.add_argument('--only',action='append',default=[]);p.add_argument('--source',action='append',default=[],help='Fetch/verify an exact Git source commit')
    p.add_argument('--offline',action='store_true');p.add_argument('--list',action='store_true');a=p.parse_args()
    lock=json.loads((ROOT/'release/dependencies.lock.json').read_text(encoding='utf8'));rows=lock['downloads']
    if set(a.only)-{r['id'] for r in rows}:raise ValueError('Unknown dependency selection')
    sources=lock['gitSources']
    if set(a.source)-{r['id'] for r in sources}:raise ValueError('Unknown source selection')
    sources=[r for r in sources if r['id'] in a.source or not a.only and not a.source]
    rows=[r for r in rows if r['id'] in a.only or not a.only and not a.source]
    for row in rows:
        validate(row)
        if a.list:print(row['id']+' '+row['version']+' '+row['sha256']);continue
        target=fetch(row,a.cache.resolve(),a.offline)
        print(json.dumps({'dependency':row['id'],'bytes':target.stat().st_size,'sha256':digest(target),'verified':True}))
    for source in sources:
        if a.list:print(source['id']+' git '+source['commit']);continue
        fetch_source(source,a.cache.resolve(),a.offline)
        print(json.dumps({'source':source['id'],'commit':source['commit'],'cleanCheckoutVerified':True}))
    if not a.list:print('Verified public inputs only. Native C1/Mesa build and alpha acceptance remain separate gates.')
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,subprocess.SubprocessError) as e:print('DEPENDENCY_BLOCKED: '+str(e),file=sys.stderr);sys.exit(2)
