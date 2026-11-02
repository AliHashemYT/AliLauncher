"""AliLauncher — created and maintained by AliHashemYT.

Validate the explicitly selected personal-test capsule, never production policy.
This is not evidence of upstream permission or Minecraft ownership.
"""
import sys
OWN='00000000-0000-0000-0000-000000000000'
PRISM='c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb'
REQUIRED={
    'mode':'private-personal','nonDistributable':'true','memoryOnly':'false','storage':'client-scoped-savedata',
    'explicitlySelected':'true','publicClientId':OWN,'applicationName':'AliLauncher',
    'privateDevelopment':'true','provider':'override','thirdPartyClientId':PRISM,
    'thirdPartyApplicationName':'Prism Launcher','allowedClientId':PRISM,
}
def validate_capsule(text):
    if len(text.encode('utf8'))>2048:raise ValueError('Private capsule exceeds bound')
    values={}
    for line in text.splitlines():
        if not line or line.startswith('#'):continue
        key,sep,value=line.partition('=')
        if not sep or key not in REQUIRED or key in values:raise ValueError('Invalid private capsule schema')
        values[key]=value
    if values!=REQUIRED:raise ValueError('Personal selection, client-scoped storage and registered identity must match')
    return dict(privatePersonalOnly=True,memoryOnly=False,scopedEncryptedSaveData=True,distributionPermitted=False,permissionVerified=False,ownershipVerified=False)
def selftest():
    text='\n'.join(k+'='+v for k,v in REQUIRED.items())+'\n';validate_capsule(text);rejected=0
    for key in REQUIRED:
        changed='true' if REQUIRED[key]=='false' else 'false'
        for bad in [text.replace(key+'='+REQUIRED[key]+'\n',''),text.replace(key+'='+REQUIRED[key]+'\n',key+'='+changed+'\n'),text+key+'='+REQUIRED[key]+'\n']:
            try:validate_capsule(bad)
            except ValueError:rejected+=1
            else:raise AssertionError('Unsafe private capsule accepted')
    for bad in [text+'permissionVerified=true\n',text+'access_token=synthetic\n','#'+'x'*2049,text.replace('Prism Launcher','AliLauncher')]:
        try:validate_capsule(bad)
        except ValueError:rejected+=1
        else:raise AssertionError('Unsafe private capsule accepted')
    print('PRIVATE_CAPSULE_REFERENCE_OK accepted=1 rejected='+str(rejected)+' distributionAuthorized=false noLiveCredentials=true physicalPs4=false')
if __name__=='__main__':
    if sys.argv[1:]!=['--selftest']:raise SystemExit('Use --selftest; this module does not change console configuration')
    selftest()
