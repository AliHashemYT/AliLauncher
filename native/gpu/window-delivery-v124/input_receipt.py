"""Bounded lifecycle evidence; physical key/mouse actions are not required."""
BOOLEANS={'configured','attempted','active','pendingClose','quarantined'}
INTEGERS={'openCode','installCode','closeCode','starts','stops','padOpened','padClosed','keyboardOpened','keyboardClosed','mouseOpened','mouseClosed','padHandle','keyboardHandle','mouseHandle','keyboardReads','mouseReads','padReads','keyboardErrors','mouseErrors','characterErrors','padErrors'}
OPS={'gpu-input-'+n for n in ('configured','user-module','user-init','user-query','pad-module','pad-init','keyboard-module','keyboard-init','mouse-module','mouse-init','pad-open','keyboard-open','mouse-open','mouse-close','keyboard-close','pad-close')}
def require(good,why):
 if not good:raise ValueError('GPU input: '+why)
def summary(row):
 if row.get('workerJoined') is False:
  require('gpuInput' not in row,'unjoined result');return
 v=row.get('gpuInput');require(type(v) is dict and set(v)==BOOLEANS|INTEGERS,'fields')
 for k in BOOLEANS:require(type(v[k]) is bool,'boolean '+k)
 for k in INTEGERS:require(type(v[k]) is int and -2**31<=v[k]<2**31,'integer '+k)
 for k in INTEGERS-{'openCode','installCode','closeCode','padHandle','keyboardHandle','mouseHandle'}:require(v[k]>=0,'negative '+k)
def verified(v):
 return (v['configured'] and v['attempted'] and not any(v[k] for k in ('active','pendingClose','quarantined')) and
         all(v[k]==0 for k in ('openCode','installCode','closeCode','keyboardErrors','mouseErrors','characterErrors','padErrors')) and
         2<=v['starts']==v['stops']<=16 and all(v[k]==v['starts'] for k in ('padOpened','padClosed','keyboardOpened','keyboardClosed','mouseOpened','mouseClosed')) and
         all(v[k]==-1 for k in ('padHandle','keyboardHandle','mouseHandle')) and all(v[k]>0 for k in ('keyboardReads','mouseReads','padReads')))
def validate_success(row,operations):
 summary(row);v=row['gpuInput'];require(verified(v),'incomplete lifecycle')
 events=[x for x in operations if x.get('operation') in OPS]
 require(events and events[0]==dict(operation='gpu-input-configured',stage=0,code=0),'configuration')
 init=['user-module','user-init','user-query','pad-module','pad-init','keyboard-module','keyboard-init','mouse-module','mouse-init']
 require(len(events)==1+len(init)+6*v['starts'],'event count')
 for name,event in zip(init,events[1:]):
  require(event.get('operation')=='gpu-input-'+name and type(event.get('stage')) is int and event['stage']==0 and type(event.get('code')) is int,'prepare order/types')
  if name!='user-init':require(event['code']==0,'prepare failure')
 tail=events[1+len(init):]
 names=['pad-open','keyboard-open','mouse-open','mouse-close','keyboard-close','pad-close']
 for i,event in enumerate(tail):
  n=i%6;require(set(event)=={'operation','stage','code'} and event['operation']=='gpu-input-'+names[n] and type(event['stage']) is int and event['stage']==0 and type(event['code']) is int,'handle order/types')
  require(event['code']>=0 if n<3 else event['code']==0,'handle result')
