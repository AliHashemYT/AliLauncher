#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Prepare ONLY nonsecret package defaults for an isolated candidate. Never touches
installed account storage. Private Prism selection does not authorize a release.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--private-test',action='store_true');a=p.parse_args()
    spec=importlib.util.spec_from_file_location('policy',ROOT/'scripts/auth-release-policy.py');policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)
    if a.config.is_symlink():raise ValueError('Configuration symlink refused')
    text=a.config.read_text(encoding='utf8');rules=json.loads((ROOT/'config/auth-registration-policy.json').read_text(encoding='utf8'))
    result=policy.validate(text,rules,private_test=a.private_test)
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    (out/'account-default.ini').write_text(text,encoding='utf8',newline='\n')
    (out/'network-default.ini').write_bytes((ROOT/'config/network-default.ini').read_bytes())
    result.update(schema=1,creator='AliHashemYT',accountDefaultSha256=hashlib.sha256((out/'account-default.ini').read_bytes()).hexdigest(),
                  freshPs4SignInVerified=False,alphaReleaseAllowed=False)
    (out/'configuration-policy.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps(result))
if __name__=='__main__':main()
