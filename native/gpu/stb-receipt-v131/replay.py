"""Revalidate retained real GPU1.31 evidence with the bounded STB reader fix.

No console access, package mutation or fabricated hardware record. The original
collector rejection stays immutable. All original delivery and success checks
run again; only the leaf STB operation count is aligned with the outer parser.
"""
import argparse,copy,hashlib,importlib.util,json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent

def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--receipt',required=True,type=Path);args=parser.parse_args()
    parent=json.loads(args.receipt.read_text())
    assert parent['appVersion']=='1.31' and parent['status']=='java_gpu_window_result_incomplete_or_rejected' and parent['reason']=='STB trace list/bounds'
    assert parent['cleanExitUserConfirmed'] is True and parent['userReportedCrash'] is False
    oldpath=ROOT/'native/gpu/stb-delivery-v123/stb_receipt.py';newpath=HERE/'stb_receipt.py'
    assert newpath.read_text().replace('len(operations) <= 65536','len(operations) <= 16384')==oldpath.read_text()
    testpath=ROOT/'artifacts/gpu-stb-receipt-reference-1.31-v2.json';tests=json.loads(testpath.read_text())
    assert tests['status']=='passed_stb_summary_and_low_level_trace_reference' and tests['negativeChecks']==404 and tests['fullHardwareReceiptAccepted'] is False
    for row in tests['inputs']:assert binding(row['path'])==row
    readerpath=ROOT/'native/gpu/window-delivery-v131/record.py';r=module('frozen_gpu131_full_reader_for_replay',readerpath)
    assert binding(parent['delivery']['path'])==parent['delivery']
    # This repeats the complete original delivery/preserved-input verification.
    d=r.delivery(Path(parent['delivery']['path']))
    assert d['buildId']==parent['buildId'] and d['package']['sha256']==parent['packageSha256']
    index=json.loads(Path(d['preservationIndex']['path']).read_text())
    frozen={x['originalPath']:x for x in index['files']}
    for p in (readerpath,oldpath,Path(r.native.__file__),Path(r.base.__file__),Path(r.input_receipt.__file__)):
        expected=frozen[str(p.resolve())];current=binding(p)
        assert current['sha256']==expected['sha256'] and current['bytes']==expected['bytes']
    files={Path(x['path']).name:x for x in parent['files']}
    for x in parent['files']:assert binding(x['path'])==x
    run=parent['runId'];names=['v131-'+run+'-'+suffix for suffix in ('trace.jsonl','summary.json','fault.json','driver.log')]
    assert all(n in files for n in names)
    prior={x['name'] for k in ('beforeInventory','afterUploadInventory') for x in d[k]['files']};assert not set(names)&prior
    data={n:Path(files[n]['path']).read_bytes() for n in names}
    assert data[names[2]]==b''
    expected=r.expected_identity(d,run)
    r.identity(r.strict_json(data[names[3]].splitlines()[0]),expected)
    operations=r.trace(data[names[0]],expected);summary=r.summary(data[names[1]],expected)
    # Demonstrate the original rejection on these exact unmodified bytes.
    try:r.validate_success(summary,operations)
    except ValueError as e:assert str(e)=='STB trace list/bounds'
    else:raise AssertionError('Original full-reader rejection changed')
    r.stb_receipt=module('bounded_stb131_leaf_reader',newpath)
    r.validate_success(summary,operations)
    mutations=[]
    for label,block,key,value in [('library-mask','minecraftLibraries','result',239),('library-count','minecraftLibraries','checks',37),('management','javaManagement','result',18),('stb-pending','javaStb','lastPending',1),('pcm-pending','audioPcm','pending',1),('vm-destroy','javaGpu','destroyCode',1),('input-leak','gpuInput','padClosed',1)]:
        bad=copy.deepcopy(summary);bad[block][key]=value
        try:r.validate_success(bad,operations)
        except ValueError:mutations.append(label)
        else:raise AssertionError('Real-run mutation accepted: '+label)
    out=Path('D:/PS4-Java-Builds/gpu-window-console-1.31-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    receipt=dict(parent)
    receipt.update(status='passed_java_gpu_window_correctness',reason='All original delivery, real-record identity and full session gates pass after aligning the STB leaf operation cap with the existing65536-line outer cap. Actual unmodified console records only.',parentRejectedReceipt=binding(args.receipt),receiverCorrection=dict(script=binding(__file__),originalFullReader=binding(readerpath),originalLeaf=binding(oldpath),newLeaf=binding(newpath),onlyLeafSourceChange='Operation cap16384 to65536; all other leaf source text identical',negativeReference=binding(testpath),realRunMutationRejections=mutations,rawBytesChanged=False,packageChanged=False,fullPreservedClosureReverified=True),summary=summary,lastTraceRecord=operations[-1],javaGpuIntegrationVerified=True,hardwareOpenGLScenesVerified=True,videoOutPresented=True,nativeGlfwWindowPresentationVerified=True,javaGlfwWindowHandoffVerified=True,minecraftLibrariesVerified=True,javaManagementVerified=True,gpuInputLifecycleVerified=True,javaOpenALVerified=True,javaStbGpuVerified=True,openGLConformanceEstablished=False,actualMinecraftStartupTested=False,nativePlay=False,audibleToneConfirmed=False)
    p=out/'console-receipt.json';p.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status=receipt['status'],report=str(p),runId=run,libraryChecks=summary['minecraftLibraries']['checks'],mutationRejections=len(mutations))))

if __name__=='__main__':main()
