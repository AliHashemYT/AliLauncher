"""Exercise STB1.23 field and low-level trace gates; never synthesize a console receipt."""

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('gpu_stb122_receipt_gate', HERE/'stb_receipt.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {'path':str(path), 'bytes':path.stat().st_size, 'sha256':digest}


def marker(name, stage=0, code=0):
    return {'operation':name, 'stage':stage, 'code':code}


def grammar(fallback=False):
    """Abstract event language only: no identity, package, VM or hardware fixture."""
    rows = [marker('java-glfw-window-returned', 6), marker('java-stb-invoke'),
            marker('java-stb-phase')]
    def port(handle, register):
        rows.extend([marker('window-video-before-open'),
                     marker('window-video-open-returned', code=handle),
                     marker('window-video-open', code=handle),
                     marker('window-video-before-register'),
                     marker('window-video-register', code=register)])
    if fallback:
        port(11, -22)
        rows.append(marker('window-video-close'))
    port(12, 0)
    for phase in (1, 2, 3):
        for name in gate.GNM_CALLS:
            rows.extend([marker('before-'+name,5),marker('after-'+name,5)])
        rows.extend([marker('window-video-submit'),marker('window-video-acknowledged'),
                     marker('java-stb-phase',phase)])
    rows.extend([marker('window-video-close'),marker('java-stb-phase',4),
                 marker('java-stb-returned',4),marker('java-audio-invoke'),
                 {'javaStage':'Zero DestroyJavaVM begin'}])
    return rows


def subresult():
    """Typed field sample; not an identity-bearing receipt or execution claim."""
    value = {key:True for key in gate.STB_BOOLS}
    value.update({key:0 for key in gate.STB_INTS})
    value.update(phase=4,result=511,frames=2,pngAllocations=1,pngFrees=1,
                 packBegins=1,packEnds=1,atlasNonzero=2000,atlasPartial=300,
                 glyphs=95,checks=200,submitted=3,acknowledged=3,opened=1,closed=1,
                 handle=-1,pixels=[list(gate.PNG_PIXELS),list(gate.FONT_PIXELS)],
                 atlasSha256='a'*64,canvasSha256='b'*64,
                 renderer='zink Vulkan 1.3(PlayStation 4 Liverpool (RADV ORBIS) (RADV LIVERPOOL) (MESA_RADV))')
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/gpu-stb-receipt-reference-1.31-v2.json')
    args=parser.parse_args()
    assert not args.output.exists(), "Completed reference is immutable"
    cases=[]
    def reject(name, callback):
        try:
            callback()
        except ValueError as error:
            cases.append({'name':name,'expected':'reject','passed':True,'reason':str(error)})
        else:
            raise AssertionError('Malformed STB evidence accepted: '+name)
    def rejected_result(name,value):
        assert gate.stb_verified(value) is False, name
        cases.append({'name':name,'expected':'not_verified','passed':True})
    def mutate_summary(name, key, value):
        row=subresult();row[key]=value
        reject(name,lambda:gate.stb_summary({'workerJoined':True,'javaStb':row}))
    assert gate.stb_verified(subresult()) is True
    assert gate.stb_summary({'workerJoined':False}) is None
    assert gate.stb_summary({'workerJoined':True,'javaStb':subresult()}) == subresult()
    accepted=[{'name':'bounded_STB_field_shape','level':'subresult_schema_only'},
              {'name':'absent_unjoined_STB_result','level':'subresult_schema_only'}]
    failure=subresult();failure.update(code=5,phase=1,result=0,frames=0,
        atlasSha256='',canvasSha256='',renderer='')
    for key in gate.STB_BOOLS:failure[key]=False
    assert gate.stb_summary({'workerJoined':True,'javaStb':failure}) == failure
    assert gate.stb_verified(failure) is False
    accepted.append({'name':'well_typed_failure_preserved','level':'subresult_schema_only'})

    for key in gate.STB_BOOLS:
        for invalid in (0,1,'true',None):mutate_summary('boolean_'+key+'_'+repr(invalid),key,invalid)
        value=subresult();value[key]=False;rejected_result('false_'+key,value)
    for key in gate.STB_INTS:
        for invalid in (True,0.0,'0',None,-(2**31)-1,2**31):
            mutate_summary('integer_'+key+'_'+repr(invalid),key,invalid)
    for key in gate.STB_STRINGS:
        for invalid in (True,1,[],None):mutate_summary('string_'+key+'_'+repr(invalid),key,invalid)
    for key in ('atlasSha256','canvasSha256'):
        for invalid in ('A'*64,'g'*64,'a'*63,'a'*65,'a'*63+'\n'):
            mutate_summary('hash_'+key+'_'+repr(invalid),key,invalid)
        value=subresult();value[key]='';rejected_result('empty_success_'+key,value)
    for invalid in ('a'*257,'ok\nrenderer','ok\x00renderer','Mesaé'):
        mutate_summary('renderer_text_'+repr(invalid),'renderer',invalid)
    for invalid in (None,{},[],[[0]*16],[[0]*16]*3,[[0]*15,[0]*16],[[0]*16,[0]*17],
                    [[True]*16,[0]*16],[[256]*16,[0]*16],[[-1]*16,[0]*16]):
        mutate_summary('pixels_shape_'+repr(invalid),'pixels',invalid)
    for key in list(subresult()):
        value=subresult();del value[key]
        reject('missing_'+key,lambda value=value:gate.stb_summary({'workerJoined':True,'javaStb':value}))
    value=subresult();value['unexpected']=True
    reject('extra_summary_field',lambda:gate.stb_summary({'workerJoined':True,'javaStb':value}))
    for invalid in (None,[],{},True):
        reject('outer_'+repr(invalid),lambda invalid=invalid:gate.stb_summary(invalid))
    for invalid in (0,1,'true',None):
        reject('joined_type_'+repr(invalid),lambda invalid=invalid:gate.stb_summary({'workerJoined':invalid,'javaStb':subresult()}))
    reject('unjoined_result_claim',lambda:gate.stb_summary({'workerJoined':False,'javaStb':subresult()}))
    reject('missing_joined_result',lambda:gate.stb_summary({'workerJoined':True}))
    for key, invalid in [('code',1),('errors',1),('lastPending',1),('phase',3),
        ('result',255),('frames',1),('pngAllocations',0),('pngFrees',2),
        ('packBegins',0),('packEnds',2),('glyphs',94),('checks',199),
        ('atlasNonzero',1000),('atlasNonzero',262144),('atlasPartial',100),
        ('atlasPartial',2000),('submitted',2),('acknowledged',2),
        ('opened',0),('closed',2),('handle',0)]:
        value=subresult();value[key]=invalid;rejected_result('wrong_success_'+key+'_'+str(invalid),value)
    for renderer in ('','softpipe','zink Vulkan Liverpool MESA_RADV llvmpipe',
        'zink Vulkan Liverpool MESA_RADV lavapipe','zink Vulkan Liverpool MESA_RADV softpipe',
        'zink Vulkan Liverpool MESA_RADV SwiftShader','zink Vulkan Liverpool MESA_RADV software',
        'zink Vulkan generic MESA_RADV','zink Vulkan Liverpool generic','unknown Liverpool MESA_RADV'):
        value=subresult();value['renderer']=renderer;rejected_result('renderer_identity_'+renderer,value)
    for frame in range(2):
        for pixel in range(16):
            value=subresult();value['pixels'][frame][pixel]^=1
            rejected_result('wrong_pixel_'+str(frame)+'_'+str(pixel),value)

    for fallback in (False,True):
        rows=grammar(fallback)
        gate.validate_stb_trace(rows,opened=1+fallback,closed=1+fallback)
        accepted.append({'name':'low_level_trace_'+('fallback' if fallback else 'single_port'),
                         'level':'abstract_event_grammar_only','synthetic':True})
    baseline=grammar()
    for index in range(len(baseline)):
        rows=copy.deepcopy(baseline);del rows[index]
        # A before-register marker is useful context, not itself a proof gate.
        if baseline[index].get('operation')=='window-video-before-register':continue
        reject('deleted_trace_row_'+str(index),lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
    for name in gate.STB_OPS:
        index=next(i for i,row in enumerate(baseline) if row.get('operation')==name)
        for field,invalid in [('stage',True),('code',False),('stage',7),('code',2**31)]:
            rows=copy.deepcopy(baseline);rows[index][field]=invalid
            reject('trace_type_'+name+'_'+field+'_'+repr(invalid),lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
        rows=copy.deepcopy(baseline);rows.insert(index,copy.deepcopy(rows[index]))
        reject('duplicate_'+name,lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
    for index,row in enumerate(baseline):
        name=row.get('operation','')
        if name in gate.STB_OPS or name.startswith(('before-sceGnm','after-sceGnm','window-video-')):
            if name=='window-video-before-register':continue
            rows=copy.deepcopy(baseline);rows[index]['code']=5
            reject('failed_trace_'+str(index)+'_'+name,lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
    for phase in range(5):
        positions=[i for i,row in enumerate(baseline) if row.get('operation')=='java-stb-phase']
        index=positions[phase];rows=copy.deepcopy(baseline);rows[index]['stage']=(phase+1)%5
        reject('wrong_phase_'+str(phase),lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
        rows=copy.deepcopy(baseline);moved=rows.pop(index);rows.insert(0,moved)
        reject('phase_outside_invocation_'+str(phase),lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
    for name in ('java-glfw-window-returned','java-audio-invoke'):
        index=next(i for i,row in enumerate(baseline) if row.get('operation')==name)
        rows=copy.deepcopy(baseline);moved=rows.pop(index);rows.insert(3,moved)
        reject('wrong_boundary_'+name,lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
    rows=copy.deepcopy(baseline);rows.insert(3,marker('java-stb-unknown'))
    reject('unknown_stb_marker',lambda:gate.validate_stb_trace(rows,opened=1,closed=1))
    for name in ('window-video-submit','window-video-acknowledged'):
        rows=copy.deepcopy(baseline);rows.insert(-4,marker(name))
        reject('extra_native_flip_'+name,lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
        rows=copy.deepcopy(baseline);rows.insert(2,marker(name))
        reject('native_flip_before_phase0_'+name,lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
    for call in gate.GNM_CALLS:
        for phase in range(3):
            rows=copy.deepcopy(baseline)
            positions=[i for i,row in enumerate(rows) if row.get('operation')=='java-stb-phase']
            a,b=positions[phase:phase+2]
            indices=[i for i in range(a+1,b) if rows[i].get('operation') in ('before-'+call,'after-'+call)]
            moved=[rows[i] for i in indices]
            for i in reversed(indices):del rows[i]
            rows[0:0]=moved
            reject('borrowed_gnm_'+call+'_'+str(phase),lambda rows=rows:gate.validate_stb_trace(rows,opened=1,closed=1))
    for invalid in (True,0,3,-1):
        reject('port_count_'+repr(invalid),lambda invalid=invalid:gate.validate_stb_trace(baseline,opened=invalid,closed=invalid))
    failure=subresult();failure['guards']=False
    reject('combined_rejects_guard_failure',lambda:gate.validate_stb_success(
        {'workerJoined':True,'javaStb':failure,'renderer':failure['renderer']},baseline))
    reject('combined_rejects_renderer_mismatch',lambda:gate.validate_stb_success(
        {'workerJoined':True,'javaStb':subresult(),'renderer':'another renderer'},baseline))

    for bad in [None,{},dict(type=1,hint=0,cleared=False),dict(type='unsafe"type',hint=0,cleared=True),dict(type='x'*128,hint=0,cleared=True),dict(type='',hint=True,cleared=False),dict(type='',hint=10,cleared=True),dict(type='',hint=0,cleared=0),dict(type='java.lang.Error',hint=0,cleared=False)]:
        reject('malformed_exception_'+repr(bad),lambda bad=bad:gate.exception_summary({'workerJoined':True,'javaStbException':bad}))
    gate.exception_summary({'workerJoined':True,'javaStbException':dict(type='java.lang.InternalError',hint=1,cleared=True)})
    gate.exception_summary({'workerJoined':True,'javaStbException':dict(type='',hint=0,cleared=False)})
    gate._trace_rows([{'javaStage':'bounded'}]*65536)
    reject('trace_over_extended_bound',lambda:gate._trace_rows([{'javaStage':'bounded'}]*65537))
    reject('extended_trace_still_rejects_bad_row',lambda:gate._trace_rows([{'javaStage':'bounded'}]*19271+[{'javaStage':0}]))
    reject('extended_trace_still_rejects_bad_stb_marker',lambda:gate._trace_rows([{'javaStage':'bounded'}]*19271+[marker('java-stb-unknown')]))
    sources=[HERE/'stb_receipt.py',Path(__file__),
             ROOT/'native/gpu/stb-v123/stb_session.cpp',
             ROOT/'native/gpu/stb-v123/stb_session.h',
             ROOT/'native/gpu/stb-v122/java/org/lwjgl/stb/gpu/Ps4JavaGpuStbSession.java',
             ROOT/'native/gpu/stb-v122/java/org/lwjgl/stb/gpu/StbTextureData.java']
    inputs=[binding(path) for path in sources]
    native=sources[2].read_text(encoding='utf-8')
    java=sources[4].read_text(encoding='utf-8')
    assert '0x634ca7296429558c' in native and '0x634ca7296429558c' in java
    for operation in gate.STB_OPS:assert '"'+operation+'"' in native
    arrays=re.findall(r'expected\[2\]\[16\]=\{\{([^}]+)\},\{([^}]+)\}\}',native)
    assert len(arrays)==1
    assert tuple(map(int,arrays[0][0].split(',')))==gate.PNG_PIXELS
    assert tuple(map(int,arrays[0][1].split(',')))==gate.FONT_PIXELS
    report={'schema':1,'status':'passed_stb_summary_and_low_level_trace_reference',
            'createdAtUtc':datetime.now(timezone.utc).isoformat(),
            'appVersion':'1.23','inputs':inputs,'acceptedCases':accepted,
            'negativeChecks':len(cases),'negativeCases':cases,
            'abstractTraceGrammarAccepts':2,'fullHardwareReceiptConstructed':False,
            'fullHardwareReceiptAccepted':False,'consoleTested':False,'nativePlay':False,
            'scope':'Typed STB field parsing and malformed-result rejection, plus abstract three-flip/port/GNM event grammar. The two accepted event lists are explicitly synthetic low-level languages, not hardware receipts. No package/build/run identity is invented, and no full console success path is exercised. Production must retain independent complete GPU/Java/OpenAL/JVM and source/package identity gates.'}
    for row in inputs:assert binding(row['path'])==row
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'negativeChecks':len(cases),
                      'abstractGrammarAccepts':2,'report':str(args.output.resolve())}))


if __name__=='__main__':main()
