"""Isolate1.36 tools from the immutable1.35 delivery implementation."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def edit(p,old,new,count=1):
    s=p.read_text();assert s.count(old)==count,(str(p),old,s.count(old));p.write_text(s.replace(old,new))
def main():
    for n in ('window-delivery','audio','elf-fast','stb-runtime'):
        src=ROOT/('native/gpu/'+n+'-v135');dst=ROOT/('native/gpu/'+n+'-v136');assert not dst.exists();dst.mkdir()
        for p in src.iterdir():
            if p.is_file():
                if p.suffix in ('.py','.md'):(dst/p.name).write_text(p.read_text().replace('1.35','1.36').replace('v135','v136'))
                else:shutil.copyfile(p,dst/p.name)
    folder=ROOT/'native/gpu/window-delivery-v136'
    fields="'xmlImageBuild','xmlVmBuild','xmlSessionReference','xmlSessionSource','xmlSessionObject','xmlPayloads','xmlExpectedChecks','xmlPreviousSession','xmlPatch'"
    edit(folder/'package.py',"'bsdProviderReference')","'bsdProviderReference',"+fields+")")
    edit(folder/'package.py',"('native/nio-diagnostics-v136'","('native/xml-image-v1','native/xml-diagnostics-v136','native/nio-diagnostics-v135'")
    edit(folder/'package.py',"'runtimeFileCount':51","'runtimeFileCount':52")
    edit(folder/'package.py',"files.update(self.session['nioPayloads'])","files.update(self.session['nioPayloads'])\n        require(len(self.session['xmlPayloads'])==1 and not set(files)&set(self.session['xmlPayloads']),'XML payload overlap/count')\n        files.update(self.session['xmlPayloads'])")
    edit(folder/'stb_gates.py',"report['runtimeLayout']['runtimeFileCount']==51","report['runtimeLayout']['runtimeFileCount']==52")
    # Historical image/JNI reference proofs remain pinned to their own image.
    edit(folder/'stb_gates.py',"session['runtimeImageBuild']==binding(ROOT/'artifacts/java-logging-image-v1.json') and session['runtimeImage']==logging_image['runtimeImage']","session['runtimeImageBuild']==binding(ROOT/'artifacts/java-xml-image-v1.json') and session['runtimeImage']==read('java-xml-image-v1.json')['runtimeImage']")
    edit(folder/'stb_gates.py',"library_session['imageBuild']==session['runtimeImageBuild']","library_session['imageBuild']==binding(ROOT/'artifacts/java-logging-image-v1.json')")
    edit(folder/'stb_gates.py',"feature=read('hotspot-legacy-verifier-v1.json')","feature=read('hotspot-xml-vm-v1.json')")
    edit(folder/'stb_gates.py',"feature['imageBuild']==binding(ROOT/'artifacts/java-logging-image-v1.json')","feature['imageBuild']==binding(ROOT/'artifacts/java-xml-image-v1.json')")
    edit(folder/'stb_gates.py',"session['managementFeatureBuild']==binding(ROOT/'artifacts/hotspot-legacy-verifier-v1.json')","session['managementFeatureBuild']==binding(ROOT/'artifacts/hotspot-xml-vm-v1.json')")
    edit(folder/'stb_gates.py',"if k!='share-classfile-verifier.o'","if k not in ('share-classfile-verifier.o','zero-hotspot-primitives.o')")
    # XML gate below checks that the additional changed member is exactly the
    # image-size constant and all other509 archive objects are identical.
    edit(folder/'stb_gates.py',"logging_image['runtimeImage']['sha256']","session['runtimeImage']['sha256']",1)
    edit(folder/'stb_gates.py',"str(logging_image['runtimeImage']['bytes'])","str(session['runtimeImage']['bytes'])")
    edit(folder/'stb_gates.py',"['originalCompiledBinding']==logging_image['runtimeImage']","['originalCompiledBinding']==session['runtimeImage']")
    edit(folder/'stb_gates.py',"('activeJvmArchive','runtimeImage','supportReference'","('supportReference'")
    edit(folder/'stb_gates.py',"native/nio-diagnostics-v136/delivery-gate.py","native/xml-diagnostics-v136/delivery-gate.py")
    edit(ROOT/'native/gpu/audio-v136/build.py','native/nio-diagnostics-v136/build-session.py','native/xml-diagnostics-v136/build-session.py')
    # Current receiver adds a mandatory XML result; all old gates stay intact.
    edit(folder/'record.py',"'bsdProviderReference','managementImageBuild'","'bsdProviderReference',"+fields+",'managementImageBuild'")
    edit(folder/'record.py',"    nio = nio_summary(value.pop('nioFilesystem', None))","    xml = management_summary(value.pop('javaXml', None))\n    nio = nio_summary(value.pop('nioFilesystem', None))")
    edit(folder/'record.py',"    result['nioFilesystem'] = nio","    result['nioFilesystem'] = nio\n    result['javaXml'] = xml")
    edit(folder/'record.py',"    validate_nio_success(row,operations)","    validate_nio_success(row,operations)\n    validate_xml_success(row,operations)")
    # A run-specific log keeps the original first-failure trace of every run.
    for p in (folder/'record.py',folder/'stb_gates.py'):
        edit(p,"+'-class-load.log'","+'-{run}-class-load.log'")
    edit(folder/'record.py',"    diagnostic_name=Path(d['classLoadLogPath']).name","    diagnostic_path=d['classLoadLogPath'].replace('{run}',run)\n    diagnostic_name=Path(diagnostic_path).name")
    edit(folder/'record.py',"ftp.size(d['classLoadLogPath'])","ftp.size(diagnostic_path)")
    edit(folder/'record.py',"'RETR '+d['classLoadLogPath']","'RETR '+diagnostic_path")
    edit(folder/'stb_gates.py',"bootstrap.count('\"'+log_option+'\"')==1","bootstrap.count('\"'+log_option.replace('{run}','%llu')+'\"')==1 and 'snprintf(run_log_option' in bootstrap")
    link=ROOT/'native/xml-link-checks-v136';link.mkdir()
    source=(ROOT/'native/nio-link-checks-v135/test-verifier-link.py').read_text().replace('1.35','1.36').replace('v135','v136').replace("vm=read('hotspot-legacy-verifier-v1.json')","vm=read('hotspot-xml-vm-v1.json')")
    source=source.replace('len(same)==507','len(same)==506')
    (link/'test-verifier-link.py').write_text(source)
    print('Created isolated1.36 tools; delivery gate and XML source changes still require implementation.')
if __name__=='__main__':main()
