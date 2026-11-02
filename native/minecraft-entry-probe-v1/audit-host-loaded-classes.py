"""Compare PC entry-path class observations to the actual target module archives."""
from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[2]

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/minecraft-entry-host-loaded-classes-v1.json';assert not target.exists()
    inputs=[binding(__file__)]
    def read(name):
        p=ROOT/'artifacts'/name;inputs.append(binding(p));return json.loads(p.read_text())
    ref=read('minecraft-entry-probe-reference-v1.json');image=read('java-zipfs-image-v2.json')
    row=ref['classLoadLog'];assert binding(row['path'])==row;inputs.append(row)
    modules={};available=set()
    for p in sorted((Path(image['outputDirectory'])/'jmods').glob('*.jmod')):
        inputs.append(binding(p))
        with zipfile.ZipFile(p) as z:classes={n[8:-6].replace('/','.') for n in z.namelist() if n.startswith('classes/') and n.endswith('.class')}
        modules[p.stem]=len(classes);available.update(classes)
    observed={};generated=[]
    for line in Path(row['path']).read_text().splitlines():
        found=re.search(r'\[class,load\] ([^ ]+) source: ([^ ]+)',line)
        if not found:continue
        name,source=found.groups()
        if source.startswith('jrt:/') or source=='shared':
            if '/0x' in name or name.startswith(('java.lang.invoke.LambdaForm$','jdk.internal.reflect.Generated')):generated.append(name)
            else:observed[name]=source
    missing=[dict(className=name,hostSource=source,windowsSpecific=bool(re.match(r'sun\.(?:nio\.(?:fs|ch)|net)\.Windows',name))) for name,source in sorted(observed.items()) if name not in available]
    result=dict(schema=1,status='host_entry_class_observation_compared_to_target_archives',reference=binding(ROOT/'artifacts/minecraft-entry-probe-reference-v1.json'),targetImage=binding(ROOT/'artifacts/java-zipfs-image-v2.json'),targetModuleClassCounts=modules,observedHostJdkClasses=len(observed),observedPresentInTarget=sum(name in available for name in observed),generatedRuntimeClassesExcluded=len(generated),missingTargetHostClassObservations=missing,hostOnly=True,exhaustiveCallGraph=False,consoleTested=False,nativeMethodsAudited=False,nativePlay=False,inputs=inputs,scope='Observed PC classes are prioritization evidence. Windows-specific and optional desktop provider classes are not proof of an Orbis requirement, and classes present in target archives do not establish method/native compatibility.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],observed=len(observed),missing=missing,report=str(target))))
if __name__=='__main__':main()
