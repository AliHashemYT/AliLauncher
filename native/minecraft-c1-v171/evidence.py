"""Preserve game C1 gates and independently validate the real Netty preflight."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'native/minecraft-c1-v170/evidence.py'
text=source.read_text().replace('v170','v171').replace('1.70','1.71')
exec(compile(text,str(source),'exec'))
inherited_evaluate=evaluate
def netty_record(row):
    return type(row)is dict and set(row)=={'roundtrip','distinctChannelIds','enumeration','interfaces','addresses','syntheticInterfaces'} and row.get('roundtrip')is True and row.get('distinctChannelIds')is True and row.get('syntheticInterfaces')is False and row.get('enumeration')in ('native_enumeration_returned','SocketException_native_enumeration_unavailable') and all(type(row.get(k))is int and row[k]>=0 for k in ('interfaces','addresses'))
def evaluate(raw,delivery,run):
    result=inherited_evaluate(raw,delivery,run);log=raw.get('v171-'+run+'-minecraft.log',b'').decode('utf-8',errors='replace')
    parsed={}
    for label in ('NETTY','CPU_SCALING','LOADING_PROGRESS'):
        rows=[];prefix='REAL_MINECRAFT_'+label+' '
        for line in log.splitlines():
            if line.startswith(prefix):
                try:rows.append(strict(line[len(prefix):]))
                except ValueError:result['errors'].append('malformed '+prefix)
        parsed[label]=rows
    result['nettyWorldChannelVerified']=len(parsed['NETTY'])==1 and netty_record(parsed['NETTY'][0])
    result['nettyWorldRecords']=parsed['NETTY'];result['cpuScalingRecords']=parsed['CPU_SCALING'];result['loadingProgressRecords']=parsed['LOADING_PROGRESS']
    if not result['nettyWorldChannelVerified']:
        result['worldAndPlayerObserved']=False
        result['errors'].append('real original-Netty local roundtrip missing or failed')
    if result['errors']:
        for key in ('expandedSuiteVerified','actualGameC1MethodObserved','titleObserved','worldAndPlayerObserved','normalExitEvidence'):result[key]=False
    return result
