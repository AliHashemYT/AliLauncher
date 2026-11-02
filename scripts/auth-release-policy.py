#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Gate new configuration/package preparation; never reads tokens or installed
account storage. Historical frozen builders are not public release entry points.
"""
from pathlib import Path
import argparse,json,re,sys
ROOT=Path(__file__).resolve().parents[1]
KEYS={'publicClientId','applicationName','privateDevelopment','provider','thirdPartyClientId','thirdPartyApplicationName'}
def validate(text,policy,public=False,private_test=False):
    if len(text.encode('utf8'))>2048:raise ValueError('Public configuration exceeds its bound')
    values={}
    for line in text.splitlines():
        if not line or line.startswith('#'):continue
        key,sep,value=line.partition('=')
        if not sep or key not in KEYS or key in values:raise ValueError('Invalid, unknown or duplicate setting')
        values[key]=value
    provider=values.get('provider','own');development=values.get('privateDevelopment','false')
    if provider not in ['own','override'] or development not in ['true','false']:raise ValueError('Invalid provider/development mode')
    client=values.get('thirdPartyClientId' if provider=='override' else 'publicClientId','')
    name=values.get('thirdPartyApplicationName' if provider=='override' else 'applicationName','')
    if not re.fullmatch('[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',client) or set(client.replace('-',''))=={'0'}:raise ValueError('Authorized Microsoft public-client registration required')
    if not name or len(name)>96 or not re.fullmatch('[ -~]+',name):raise ValueError('Actual registered application name required')
    known=next((x for x in policy['thirdPartyRegistrations'] if x['clientId'].lower()==client.lower()),None)
    distribution_authorized=bool(known and known.get('enabled') and known.get('aliLauncherPermissionVerified')) or client.lower() in [x.lower() for x in policy.get('authorizedOwnClientIds',[])]
    private_exception=bool(known and policy.get('unapprovedPrivateOverrideAllowed',False) and private_test and not public and provider=='override' and development=='true')
    if known and (not known['enabled'] or not known['aliLauncherPermissionVerified']) and not private_exception:raise ValueError('Third-party registration disabled for distribution: AliLauncher permission is not verified')
    if provider=='override':
        if development!='true':raise ValueError('Override requires explicit private development mode')
        if public:raise ValueError('Public build requires an authorized AliLauncher registration')
        if not known or not known.get('aliLauncherPermissionVerified') and not private_exception:raise ValueError('Override requires reviewed registration-owner authorization or explicit private test selection')
        if name!=known['registeredApplicationName']:raise ValueError('Registered application identity does not match authorization')
    if public and not distribution_authorized:raise ValueError('Public build requires recorded registration authorization; a GUID alone is insufficient')
    return {'provider':provider,'applicationName':name,'publicBuild':public,'privateTestOnly':private_exception,
            'distributionAuthorized':distribution_authorized,'registrationOwnerPermissionVerified':bool(known and known.get('aliLauncherPermissionVerified')),
            'serverApprovalOrOwnershipProven':False}
def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--public',action='store_true');p.add_argument('--private-test',action='store_true',help='Explicit local private test only; does not authorize redistribution');a=p.parse_args()
    if a.config.is_symlink():raise ValueError('Configuration symlinks are not accepted')
    text=a.config.read_text(encoding='utf8');policy=json.loads((ROOT/'config/auth-registration-policy.json').read_text(encoding='utf8'))
    print(json.dumps(validate(text,policy,a.public,a.private_test),indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError) as e:print('AUTH_POLICY_BLOCKED: '+str(e),file=sys.stderr);sys.exit(2)
