"""Derive a strict additive ZIP-provider delta gate, keeping1.41 immutable."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
t=(ROOT/'native/audio-format-diagnostics-v141/delivery-gate-v2.py').read_text()
t=t.replace('1.40','PREVIOUS').replace('1.41','1.42').replace('v140','OLDTAG').replace('v141','v142').replace('PREVIOUS','1.41').replace('OLDTAG','v141')
t=t.replace('audio-format','zipfs').replace('audio_format','zipfs').replace('audioFormat','zipfs').replace('AudioFormat','ZIPFS')
def edit(a,b,n=1):
 global t
 assert t.count(a)==n,(a,t.count(a));t=t.replace(a,b)
edit("subset=read(image['subsetBuild'])","subset=read(image['sourceModuleBuild'])")
start=t.index('    require(image[\'status\']');end=t.index('    require(jni[',start)
t=t[:start]+'''    require(image['status']=='built_zipfs_image_with_platform_loader_and_exact_resource_audit' and image['previousRuntimeImage']==old['runtimeImage']==prior_image['runtimeImage'] and image['probeChecks']==32 and image['independentlyLinkedImagesIdentical'] and image['negativeCases']==3 and not image['hostClassesCopied'] and image['newNativeBindings']==0,'Wrong ZIP image scope/baseline')
    require(image['imageAudit']==dict(status='passed',preservedResources=9357,changedLoaderClasses=1,jlinkMetadataClasses=2,addedZipfsResources=37,actualMappingChecks=9),'Incomplete ZIP image audit')
    require(image['bootstrapModules']==prior_image['bootstrapModules'] and image['platformModules']==['jdk.zipfs'] and prior_image['platformModules']==[],'Wrong ZIP bootstrap/platform policy')
    require(image['baseJmodChangedEntries']==['classes/jdk/internal/module/ModuleLoaderMap$Modules.class'] and len(image['loaderMapClasses'])==3,'Wrong actual loader-class changes')
    for row in [image['generatedLoaderMap'],*image['loaderMapClasses'],*image['moduleArchives'].values()]:verify(row)
    require(subset['status']=='compiled_pinned_zipfs_module_and_passed_source_provider_host_reference' and len(subset['sourceFiles'])==14 and len(subset['classFiles'])==37 and subset['probeChecks']==32 and subset['actualSourceHostProviderExecuted'] and subset['missingProviderRejected'] and not subset['hostClassesCopied'] and subset['newNativeBindings']==0 and subset['intendedLoader']=='platform' and all(subset['moduleArchive'][k]==image['moduleArchives']['jdk.zipfs'][k] for k in ('bytes','sha256')) and subset['probeJar']==image['probeJar'],'Wrong source ZIP provider')
'''+t[end:]
edit("jni['probeBuild']==image['subsetBuild']","jni['probeBuild']==image['sourceModuleBuild']")
# Strip only the new module root when comparing exact bootstrap source bytes.
edit("text=text.removeprefix(","text=text.replace(',java.desktop,jdk.zipfs',',java.desktop')\n            text=text.removeprefix(")
edit("gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)","gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)")
# The historical gate runs unchanged against its real1.41 package.
edit("native/gpu/window-delivery-v141/stb_gates_options_v5.py","native/gpu/window-delivery-v141/stb_gates_audio_format_v7.py")
edit("accepted['runId']=='1692973' and accepted['socketOptionsVerifiedOnPs4']", "accepted['runId']=='2087140' and accepted['audioFormatMetadataVerifiedOnPs4']")
p=ROOT/'native/zipfs-diagnostics-v142/delivery-gate.py';assert not p.exists();p.write_text(t);print(p)
