"""Strictly bind physical port-check evidence to the delivered native binary."""
from common import *
def verify(summary,caps,build):
    assert summary['buildId']==build['buildId'] and summary['driverArchiveSha256']==build['driver']['sha256']
    assert summary['code']==0 and summary['stage']==6
    for k in ['workerCreated','workerJoined','nativeBuild','deviceSelected','drawSubmitted','drawCompleted','readbackVerified','cleanupComplete']:assert summary[k] is True,k
    assert summary['softwareRejected'] is False and summary['vendorId']==0x1002 and 'Liverpool' in summary['deviceName']
    assert summary['sampledRgba']==[4278190335]*4
    assert summary['stackQueryCode']==0 and summary['measuredStackBytes']>=8388608
    assert caps['apiVersion']==summary['apiVersion'] and caps['vendorId']==summary['vendorId'] and caps['deviceId']==summary['deviceId']
    assert caps['extensionQueryCode']==0 and len(caps['extensions'])==len(set(caps['extensions']))
    assert caps['videoOutPresented'] is False and caps['java25Executed'] is False and caps['sdlExecuted'] is False
if __name__=='__main__':
    root=Path('G:/OrbisCraft-Builds/minecraft263-console/run-20261101T123234266414Z');runid='1441589'
    s=root/('p263-'+runid+'-summary.json');c=root/('p263-'+runid+'-capabilities.json');f=root/('p263-'+runid+'-fault.json')
    summary=json.loads(s.read_text());caps=json.loads(c.read_text());build=json.loads((ROOT/'artifacts/minecraft263-vulkan-build-v1.json').read_text());verify(summary,caps,build)
    assert f.stat().st_size==0
    import copy
    for key,value in [('code',1),('readbackVerified',False),('buildId','stale'),('drawCompleted',False),('sampledRgba',[0]*4)]:
        bad=copy.deepcopy(summary);bad[key]=value
        try:verify(bad,caps,build)
        except AssertionError:pass
        else:raise AssertionError('Malformed/stale/failure evidence accepted: '+key)
    v=caps['apiVersion'];version=f'{v>>22}.{(v>>12)&1023}.{v&4095}'
    report('minecraft263-console-v1.json',dict(schema=1,status='physical_PS4_direct_Vulkan_offscreen_draw_readback_passed',
        runId=runid,summary=bind(s),capabilities=bind(c),fault=bind(f),collection=bind(root/'receipt.json'),
        package=bind(ROOT/'artifacts/minecraft263-portcheck-package-v1.json'),build=bind(ROOT/'artifacts/minecraft263-vulkan-build-v1.json'),
        apiVersion=version,advertisedFeatures=caps['features'],reportedMemoryHeaps=caps['memoryHeaps'],
        nativeDrawAndReadbackVerified=True,zinkUsed=False,malformedEvidenceRejected=True,
        advertisedFeaturesIndividuallyExecuted=False,heapsAreFreeMemory=False,videoOutPresented=False,
        java25Executed=False,sdlExecuted=False,minecraft263Executed=False))
