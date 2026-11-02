"""Read-only 1.28 ZIP receipt rejection checks using frozen production inputs."""
import copy
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('zip_console_recorder',ROOT/'scripts/record-zero-bootstrap-console.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

def main():
    artifacts=ROOT/'artifacts'
    receipts=list(artifacts.glob('console-launch-1.2*.json'))+list(artifacts.glob('openjdk-zero-bootstrap-console-1.2*.json'))
    receipts += [artifacts/'openjdk-zero-bootstrap-console.json']
    before={str(p):r.digest(p) for p in receipts}
    delivery=r.read_json(artifacts/'diagnostic-1.28-delivery.json')
    build_path=Path(delivery['buildEvidence']['path']);build=r.read_json(build_path)
    saved=r.read_json(artifacts/'openjdk-zero-bootstrap-console-1.28.json')
    history=r.HistoricalInputs(saved['preservationIndex'],saved['preservationIndexSha256'],build_path,delivery['packageSha256'],'1.28')
    source=history.verify(build['zeroInputs']['source'],build['zeroInputs']['sourceSha256']).read_text()
    result=saved['result'];log=(Path(saved['sourceDirectory'])/'diagnostic.log').read_text()
    r.validate_success_result(result,log,'1.28')
    proof=r.bind_zip_compression(build,history,result,source)
    assert proof==saved['zipCompressionEvidence'] and proof['completedChecks']==7
    checks=1
    for key,value in (('zipAttempted',False),('zipReturned',False),('zipCode',78),('zipCode',False),
        ('zipResult',63),('zipResult',127.0),('zipCompressionProven',False),('zipCompressionProven',1),
        ('javaJarClasspathVerified',True),('javaNioMetadataVerified',True),('jniVmCreated',False),
        ('createReturnCode',True),('destroyReturned',False)):
        altered=copy.deepcopy(result);altered[key]=value
        try:r.validate_success_result(altered,log,'1.28')
        except (ValueError,TypeError):checks+=1
        else:raise AssertionError('Accepted invalid ZIP/VM result '+key)
    mutations=[lambda x:x['zeroBuild']['builtinTable'].update(symbolCount=218),
        lambda x:x['zeroBuild']['builtinTable']['zipSymbols'].pop(),
        lambda x:x['zeroBuild']['zipIntegration'].update(staticOnLoad='JNI_OnLoad_fake'),
        lambda x:x['probeBytecode']['methods'].update(runZipRoundTrip='()J'),
        lambda x:x['probeBytecode']['zipProofPolicy'].update(jarClasspathLoaded=True),
        lambda x:x['zeroAddedReferences'].pop()]
    for mutate in mutations:
        altered=copy.deepcopy(build);mutate(altered)
        try:r.bind_zip_compression(altered,history,result,source)
        except ValueError:checks+=1
        else:raise AssertionError('Accepted stale ZIP registry/contract/reference')
    for marker in ('r->zip_result!=127','exception(env,r,19)','r->zip_attempted=1;'):
        try:r.bind_zip_compression(build,history,result,source.replace(marker,'/* omitted */',1))
        except ValueError:checks+=1
        else:raise AssertionError('Accepted missing source ZIP gate '+marker)
    zip_path=history.verify(build['zeroBuild']['zipBuildReport']['path'],build['zeroBuild']['zipBuildReport']['sha256'])
    zip_build=r.read_json(zip_path);original_read=r.read_json
    for mutate in (lambda x:x['runtimeBuildReportOrigin'].update(sha256='0'*64),
                   lambda x:x.update(consoleTested=True),
                   lambda x:x['units'][0].update(bodyPreserved=False),
                   lambda x:x['jniExports'].pop()):
        altered=copy.deepcopy(zip_build);mutate(altered)
        with patch.object(r,'read_json',lambda path:altered if Path(path)==zip_path else original_read(path)):
            try:r.bind_zip_compression(build,history,result,source)
            except ValueError:checks+=1
            else:raise AssertionError('Accepted changed libzip provenance/body/coverage')
    assert {str(p):r.digest(p) for p in receipts}==before,'Immutable history changed during checks'
    report={'schema':1,'status':'passed','casesPassed':checks,'testScript':{'path':str(Path(__file__).resolve()),'sha256':r.digest(__file__)},
        'hardwareReceipt':{'path':str(artifacts/'openjdk-zero-bootstrap-console-1.28.json'),'sha256':r.digest(artifacts/'openjdk-zero-bootstrap-console-1.28.json')},
        'immutableReceiptsUnchanged':True,'scope':'PC read-only success/rejection validation of actual saved 1.28 array ZIP evidence; does not execute code on PS4'}
    (artifacts/'openjdk-zero-zip-console-reference.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS:',checks,'ZIP/VM, table, source gate and provenance checks; immutable console history unchanged')

if __name__=='__main__':main()
