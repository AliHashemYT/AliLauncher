"""Prepare a separate official-client host observation with source ZIP classes."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'native/minecraft-main-help-reference-v1/run-source-zipfs-v4.py';assert not p.exists()
t=(ROOT/'native/minecraft-main-help-reference-v1/run-v3.py').read_text()
t=t.replace('host-reference-v3','host-reference-v4')
def edit(a,b):
 global t
 assert t.count(a)==1,(a,t.count(a));t=t.replace(a,b)
edit("subset=read('java-audio-format-subset-v2.json');", "subset=read('java-audio-format-subset-v2.json');zipfs=read('java-zipfs-source-v1.json');")
edit("java=JDK/'bin/java.exe';", "zipdir=Path(zipfs['outputDirectory'])/'classes'\n    for row in zipfs['emittedResources']:assert binding(row['path'])==row;inputs.append(row)\n    java=JDK/'bin/java.exe';")
edit("'--patch-module','java.desktop='+str(desktop),", "'--patch-module','java.desktop='+str(desktop),'--patch-module','jdk.zipfs='+str(zipdir),'-Xlog:class+load=info:file=source-provider-classes.log::filecount=0',")
edit("passed=code==0 and", "loadlog=out/'source-provider-classes.log';assert loadlog.is_file() and loadlog.stat().st_size<2*1024*1024\n    loaded=[line for line in loadlog.read_text().splitlines() if 'jdk.nio.zipfs.ZipFileSystemProvider source:' in line]\n    source_provider_loaded=len(loaded)==1 and zipdir.as_uri() in loaded[0]\n    assert source_provider_loaded,loaded\n    passed=code==0 and")
edit("hostJdk=True,sourceSubsetPatchedIntoHostVm=True,", "hostJdk=True,sourceSubsetPatchedIntoHostVm=True,sourceZipfsPatchedIntoHostVm=True,sourceZipfsProviderLoaded=source_provider_loaded,sourceZipfsClassLoadLines=loaded,sourceZipfsBuild=binding(ROOT/'artifacts/java-zipfs-source-v1.json'),sourceZipfsClassLog=binding(loadlog),")
edit("Only the small source desktop subset is patched; other host modules/native APIs are desktop implementations.", "The source desktop subset and unchanged source ZIP module classes are patched; class-load evidence identifies the actual provider path. Other host modules/native APIs are desktop implementations.")
p.write_text(t);print(p)
