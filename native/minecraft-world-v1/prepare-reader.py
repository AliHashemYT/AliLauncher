from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;old=ROOT/'native/gpu/window-delivery-v162';new=ROOT/'native/gpu/window-delivery-v163'
t=(old/'record-v3.py').read_text().replace('1.62','1.63').replace('v162','v163');t=t.replace("binding(Path(__file__).with_name('record-v2.py'))","binding(__file__)")
anchor='def callback_verified(value):';assert t.count(anchor)==1
helper='''def world_io_verified(value):
    fields={'code','result','invoked','returned','localFramePushed','localFramePopped','exceptionType'}
    return type(value) is dict and set(value)==fields and type(value['code']) is int and value['code']==0 and type(value['result']) is int and value['result']==57 and all(value[k] is True for k in ('invoked','returned','localFramePushed','localFramePopped')) and value['exceptionType']==''

'''
t=t.replace(anchor,helper+anchor);t=t.replace("native_title=durability_verified(value.get('javaDurability'))","native_title=world_io_verified(value.get('javaWorldIo')) and durability_verified(value.get('javaDurability'))")
t=t.replace("durabilityVerified=durability_verified(value.get('javaDurability'))","worldIoVerified=world_io_verified(value.get('javaWorldIo')),javaWorldIo=value.get('javaWorldIo'),profileCpuWallCalls=value.get('profileCpuWallCalls'),executionPermissionProbe=value.get('executionPermissionProbe'),durabilityVerified=durability_verified(value.get('javaDurability'))")
p=new/'record.py';assert not p.exists();p.write_text(t)
t=(old/'test-reader-v2.py').read_text().replace('1.62-v2','1.63').replace('record-v2.py','record.py');anchor='    result=dict(schema=1,status=';assert t.count(anchor)==1
extra='''    good=dict(code=0,result=57,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
    assert m.world_io_verified(good);checks+=1
    for key in good:
        row=dict(good);del row[key];assert not m.world_io_verified(row);checks+=1
        for bad in (None,False,{},'bad'):
            row=dict(good);row[key]=bad;assert not m.world_io_verified(row);checks+=1
    assert not m.world_io_verified(dict(good,result=56));checks+=1
'''
t=t.replace(anchor,extra+anchor);p=new/'test-reader.py';assert not p.exists();p.write_text(t)
t=(old/'test-filenames-v2.py').read_text().replace('1.62-v2','1.63').replace('v162','v163').replace('record-v2.py','record.py');p=new/'test-filenames.py';assert not p.exists();p.write_text(t)
