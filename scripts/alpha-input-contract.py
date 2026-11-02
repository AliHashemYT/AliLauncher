#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Generate/verify the immutable native input table from actual staged bytes. Never
disable integrity checking to accept a rebuilt Java bridge (the old error92).
No game/account data, prior build receipt or historical directory is consulted.
"""
from pathlib import Path
import argparse, hashlib, json, re
ROOT=Path(__file__).resolve().parents[1]

def binding(path):
    with path.open('rb')as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'bytes':path.stat().st_size,'sha256':sha}

def collect(stage,paths):
    stage=stage.resolve();rows=[]
    if not stage.is_dir() or len(paths)!=15 or len(set(paths))!=len(paths):raise ValueError('Complete preserved preflight set required')
    for name in paths:
        if not re.fullmatch(r'runtime/[A-Za-z0-9_./$-]+',name) or any(p in ['.','..',''] for p in name.split('/')):raise ValueError('Unsafe package runtime path')
        candidate=stage/name
        if not candidate.is_file() or any(p.is_symlink()for p in [candidate,*candidate.parents]) or not candidate.resolve().is_relative_to(stage):raise ValueError('Missing or linked immutable runtime input: '+name)
        rows.append({'path':'/app0/'+name,**binding(candidate)})
    return rows

def render(rows):
    header='// AliLauncher — created and maintained by AliHashemYT. Generated from actual package inputs.\n#include "launch_profile.h"\n#define MC_CONFIG_PATH PS4JAVA_MC_CONFIG_PATH\nstruct McInput{const char* path;unsigned long long bytes;const char* sha256;};\nstatic const McInput mc_inputs[]={\n'
    return header+''.join('{"'+r['path']+'",'+str(r['bytes'])+'ULL,"'+r['sha256']+'"},\n'for r in rows)+'};\n'

def verify(stage,paths,header):
    if render(collect(stage,paths))!=header:raise ValueError('Native preflight contract differs from actual staged runtime')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--output',type=Path);p.add_argument('--verify',type=Path);a=p.parse_args()
    paths=json.loads((ROOT/'native/alpha/bridge/preflight-paths.json').read_text(encoding='utf8'))['paths']
    if bool(a.output)==bool(a.verify):raise ValueError('Select output generation or verification')
    rows=collect(a.stage,paths)
    if a.verify:verify(a.stage,paths,a.verify.read_text(encoding='utf8'))
    else:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with a.output.open('x',encoding='utf8',newline='\n')as f:f.write(render(rows))
    print(json.dumps({'inputs':len(rows),'bridge':next(r for r in rows if r['path'].endswith('/ps4-real-minecraft-launch.jar')),'integrityChecksDisabled':False,'physicalPs4Tested':False}))
if __name__=='__main__':main()
