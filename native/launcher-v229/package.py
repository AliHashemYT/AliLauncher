"""Private Minecraft C1 integration package; strict conversion, crypto and extraction."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,shutil,subprocess,sys,os,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;SDK=ROOT/'.deps/openorbis-0.5.4'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def checked(row):
 assert bind(row['path'])==row,'Changed input '+row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/native-launcher-package-2.27-v8.json';assert not target.exists()
 sourceReport=ROOT/'artifacts/native-launcher-build-2.27-v8.json';session=json.loads(sourceReport.read_text(encoding='utf-8'))
 baselineReport=ROOT/'artifacts/gpu-java-package-1.64.json';baseline=json.loads(baselineReport.read_text(encoding='utf-8'))
 for name in ['c1-policy-reference-1.66-v1.json','c1-codecache-reference-v1.json','c1-jni-error-reference-v8.json','hotspot-c1-validation-v8.json','hotspot-c1-orbis-fpe-v9.json']:
  assert (ROOT/'artifacts'/name).exists()
 out=Path('G:/OrbisCraft-Builds/native-launcher-package-2.27')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);stage=out/'package';commands=[];env=dict(os.environ);env['OO_PS4_TOOLCHAIN']=str(SDK);env['DOTNET_ROLL_FORWARD']='Major'
 def run(c,label,cwd=None,timeout=240):
  c=list(map(str,c));r=subprocess.run(c,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True);return r.stdout+r.stderr
 # The prior staged files were validated byte-for-byte against its package.
 # Copy to a fresh output, then check every inherited payload against that
 # preserved extraction receipt. Never mutate the original stage or package.
 oldstage=Path(baseline['outputDirectory'])/'package'
 skipped={'eboot.bin','gpu-probe.gp4','gpu-probe-metadata.json','gpu-probe-build-manifest.json'}
 shutil.copytree(oldstage,stage,ignore=lambda directory,names:[n for n in names if Path(directory)==oldstage and n in skipped])
 for row in baseline['packageValidation']['files']:
  relative=row['target']
  if relative in skipped or relative=='sce_sys/param.sfo':continue
  assert bind(stage/relative)['sha256']==row['staged']['sha256'],'Inherited payload changed '+relative
 
 for relative,row in session['minecraftLaunchPayloads'].items():
  origin=checked(row);(stage/relative).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(origin,stage/relative)
 # Carry corresponding public source for the newly added OpenJDK API modules and resolver patch.
 moduleSources=stage/'sources/c1-development/added-openjdk-modules-2.27';moduleSources.mkdir(parents=True)
 for revision in ['v1','v2','v3']:
  receipt=ROOT/('artifacts/launcher-modules-1.89-'+revision+'.json');report=json.loads(receipt.read_text())
  shutil.copytree(Path(report['outputDirectory'])/'source',moduleSources/revision)
  shutil.copyfile(receipt,moduleSources/(revision+'-receipt.json'))
 for name in ['LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO']:shutil.copyfile(ROOT/'.deps/openjdk17-bsd'/name,moduleSources/name)
 # Remove proprietary payload inherited from the private staging baseline.
 for relative in ['runtime/fabric/minecraft-1.20.1-orbis-official.jar','runtime/minecraft-libs/authlib-4.0.43.jar']:
  item=stage/relative
  if item.exists():item.unlink()
 legacyReviewPath=ROOT/'artifacts/launcher-legacy-integration-2.27-v8.json';legacyReview=json.loads(legacyReviewPath.read_text());assert legacyReview['build']==bind(sourceReport) and legacyReview['modernMainBodyPreserved'] and legacyReview['hostVanillaActualTitlePassed'] and legacyReview['hostVanillaWorldSaveReopenPassed'] and not legacyReview['physical218RepairVerified']
 joypad=json.loads(checked(legacyReview['joypadReference']).read_text());assert joypad['build']==bind(sourceReport) and joypad['hostNormalSaveReloadExit'] and joypad['busyWorldPendingQuitCheckpointPass'] and not joypad['physicalPS4Verified']
 shutil.copytree(ROOT/'native/legacy-controller-v227',stage/'sources/c1-development/legacy-controller-2.27',ignore=shutil.ignore_patterns('__pycache__'))
 shutil.copyfile(checked(legacyReview['joypadReference']),stage/'sources/c1-development/launcher-joypad-integration-2.27-v8.json')
 namingPath=ROOT/'artifacts/launcher-forge-naming-reference-2.27-v1.json';naming=json.loads(namingPath.read_text(encoding='utf8'));assert naming['oldFailureReproduced'] and naming['realMojangNettyInitialized'] and naming['mojangBlockerInstalled'] and not naming['physicalPS4Verified']
 shutil.copyfile(namingPath,stage/'sources/c1-development'/namingPath.name)
 controllerProof=ROOT/'artifacts/launcher-controller-contract-2.27-v8.json';controllerReport=json.loads(controllerProof.read_text(encoding='utf8'));assert controllerReport['build']==bind(sourceReport) and controllerReport['oldIdleAttackAndCalibrationFailureReproduced'] and controllerReport['newZeroRestIndependentTriggersAndDisconnectPass']
 shutil.copyfile(controllerProof,stage/'sources/c1-development'/controllerProof.name)
 stopProof=ROOT/'artifacts/launcher-forge-stop-reference-2.27-v8.json';stop=json.loads(stopProof.read_text(encoding='utf8'));assert stop['build']==bind(sourceReport) and stop['noForeignThreadWorkWhileOwnerLive'] and stop['originalTaskCompletedExactlyOnce'] and stop['cooperativeBoundaryOriginalTaskOnOwnerPass']
 shutil.copyfile(stopProof,stage/'sources/c1-development'/stopProof.name)
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.24-outcome-v2.json',stage/'sources/c1-development/native-launcher-2.24-outcome-v2.json')
 for name in ['native-launcher-2.26-outcome-v1.json','launcher-focused-delta-2.27-v8.json','launcher-server-work-reference-2.27-v8.json','launcher-rejected-candidate-2.27-v1.json','launcher-rejected-fixture-2.27-v1.json','launcher-rejected-checkpoint-2.27-v1.json']:
  shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)
 geometry=json.loads(checked(legacyReview['headlessGeometry']).read_text());assert geometry['build']==bind(sourceReport) and geometry['legacyOnlyNativeGate'] and geometry['realSettingsAndWorldReferencePassed'] and not geometry['physicalSettingsVerified']
 failure=json.loads(checked(legacyReview['failureReference']).read_text());assert failure['build']==bind(sourceReport) and failure['vanillaTransformationByteIdentical'] and failure['originalExceptionPreserved'] and failure['reportWithoutGLContextWritten'] and failure['confirmedPs4DimensionToolkitFailure']
 gameplay=json.loads(checked(legacyReview['legacyGameplay']).read_text());assert gameplay['build']==bind(sourceReport) and gameplay['originalStopRaceReproduced'] and gameplay['actualVboUploadsObserved'] and not gameplay['physicalGeometryFixed']
 geometryPolicy=json.loads(checked(geometry['policy']).read_text());geometrySources=stage/'sources/c1-development/headless-geometry-2.27';shutil.copytree(Path(geometryPolicy['outputDirectory'])/'source',geometrySources/'source');shutil.copytree(Path(geometryPolicy['outputDirectory'])/'legal',geometrySources/'legal');shutil.copyfile(checked(geometry['policy']),geometrySources/'policy.json');shutil.copyfile(ROOT/'artifacts/launcher-geometry-integration-2.27-v8.json',geometrySources/'integration.json');shutil.copyfile(ROOT/'artifacts/native-launcher-2.21-outcome-v1.json',geometrySources/'physical221.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.20-outcome-v1.json',stage/'sources/c1-development/native-launcher-2.20-outcome-v1.json')
 for name,row in json.loads(checked(session['legacyPolicy']).read_text())['payloads'].items():assert bind(stage/name)['sha256']==row['sha256']
 review=json.loads((ROOT/'artifacts/native-launcher-review-2.27-v8.json').read_text())
 assert review['oneJvmPerProcess']is True and review['build']==bind(sourceReport),'Review must bind this exact final native build'
 bootReview=json.loads((ROOT/'artifacts/launcher-boot-integration-2.27-v8.json').read_text())
 assert bootReview['build']==bind(sourceReport) and bootReview['workingImageBytePreserved'] and bootReview['vmOnlyPolicyMemberChanged'] and bootReview['frontendFaultCaptureBeforeVm']
 fsReview=json.loads((ROOT/'artifacts/launcher-fs-copy-1.98-v1.json').read_text());assert session['filesystemPolicy']==bind(ROOT/'artifacts/launcher-fs-copy-1.98-v1.json')
 archiveReview=json.loads((ROOT/'artifacts/launcher-archive-integration-2.27-v8.json').read_text());assert archiveReview['build']==bind(sourceReport)
 archivePool=json.loads(checked(session['archivePool']).read_text());assert archivePool['maximumRetainedArchiveDescriptors']==8
 for name,row in archivePool['payloads'].items():assert session['minecraftLaunchPayloads'][name]==row and bind(stage/name)['sha256']==row['sha256']
 archiveSources=stage/'sources/c1-development/archive-pool-2.27';shutil.copytree(Path(archivePool['outputDirectory'])/'source',archiveSources/'source');shutil.copytree(Path(archivePool['outputDirectory'])/'legal',archiveSources/'legal');shutil.copyfile(checked(archivePool['upstream']),archiveSources/'ZipFile-upstream.java');shutil.copyfile(checked(session['archivePool']),archiveSources/'receipt.json')

 loadingReview=json.loads((ROOT/'artifacts/launcher-loading-reference-2.27-v8.json').read_text());assert loadingReview['build']==bind(sourceReport) and loadingReview['gameOpenRequiresSuccessfulLoadingRelease'] and loadingReview['noPercentageInvented']
 fileBudget=json.loads((ROOT/'artifacts/launcher-file-budget-reference-2.27-v8.json').read_text());assert fileBudget['nativeSource']==bind(HERE/'core/file_budget.cpp')
 directoryReview=json.loads((ROOT/'artifacts/launcher-directory-reference-2.27-v8.json').read_text());assert directoryReview['build']==bind(sourceReport) and directoryReview['nativeSource']==bind(HERE/'core/directory_policy.cpp')
 metadataReview=json.loads((ROOT/'artifacts/launcher-metadata-reference-2.27-v8.json').read_text());assert metadataReview['build']==bind(sourceReport) and metadataReview['heapMiBUnchanged']==2048 and metadataReview['fabricClassSpaceMiB']==64 and metadataReview['fabricMaxMetaspaceMiB']==192
 uiReview=json.loads((ROOT/'artifacts/launcher-core-actions-reference-2.27-v8.json').read_text());assert uiReview['build']==bind(sourceReport)
 templatePath=ROOT/'artifacts/launcher-standard-template-2.15-v1.json';template=json.loads(templatePath.read_text());assert session['standardTemplatePolicy']==bind(templatePath)
 defaultPath=ROOT/'artifacts/launcher-standard-default-reference-2.27-v8.json';default=json.loads(defaultPath.read_text());assert default['build']==bind(sourceReport) and default['template']==bind(templatePath) and default['preferredExistingInstance']=='i-bench204-fo' and default['freshInstancesContainNoBenchmarkPlayerData'] and default['separateProcessPersistencePass']
 for row in template['files']:assert bind(stage/row['packagePath'])['sha256']==row['sha256']
 for evidence in [templatePath,defaultPath,ROOT/'artifacts/native-launcher-2.14-outcome-v1.json']:shutil.copyfile(evidence,stage/'sources/c1-development'/evidence.name)
 fabricReview=json.loads((ROOT/'artifacts/native-fabric-combined-reference-2.27-v8.json').read_text());assert fabricReview['finalBuild']==bind(sourceReport) and fabricReview['fo49ModReferencePassed'] and not fabricReview['fullGameStarted']
 controlifyReview=json.loads((ROOT/'artifacts/launcher-controlify-integration-2.27-v8.json').read_text());assert controlifyReview['build']==bind(sourceReport) and controlifyReview['safeModeRemoved'] and controlifyReview['automaticModExclusionRemoved'] and controlifyReview['installedPackJarsUnchanged']==49
 colorReview=json.loads((ROOT/'artifacts/launcher-headless-color-integration-2.27-v8.json').read_text());assert colorReview['build']==bind(sourceReport) and colorReview['controllerMigrationByteIdentical']
 color=json.loads((ROOT/'artifacts/launcher-headless-color-2.01-v1.json').read_text());colorSources=stage/'sources/c1-development/headless-color-2.27';shutil.copytree(Path(color['outputDirectory'])/'source',colorSources/'source');shutil.copytree(Path(color['outputDirectory'])/'legal',colorSources/'legal');shutil.copyfile(checked(color['upstream']),colorSources/'Color-upstream.java')
 packSeed=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());assert len(packSeed['mods'])==49 and packSeed['upstreamVersion']['id']=='LpdvzsNf'
 assert any(m['modId']=='controlify' and not m['disabled'] and m['version']=='1.6.0+1.20' for m in packSeed['mods'])
 for row in packSeed['files']:
  origin=checked({k:row[k] for k in ['path','bytes','sha256']});relative=row['packagePath'];assert session['minecraftLaunchPayloads'][relative]==bind(origin) and bind(stage/relative)['sha256']==row['sha256']
 resourcePool=json.loads((ROOT/'artifacts/launcher-mod-compat-2.02-v1.json').read_text());resourceReference=json.loads((ROOT/'artifacts/fabric-resource-pool-reference-1.94-v1.json').read_text());assert resourceReference['poolBuild']==resourcePool['baseline'] and resourceReference['pooledMaximumRetainedChannels']==8
 for name,row in resourcePool['payloads'].items():assert session['minecraftLaunchPayloads'][name]==row
 poolSources=stage/'sources/c1-development/fabric-resource-pool-1.94';shutil.copytree(Path(json.loads(Path(resourcePool['baseline']['path']).read_text())['outputDirectory'])/'source',poolSources/'source');shutil.copytree(Path(json.loads(Path(resourcePool['baseline']['path']).read_text())['outputDirectory'])/'legal',poolSources/'legal');shutil.copyfile(ROOT/'artifacts/fabric-resource-pool-1.94-v1.json',poolSources/'source-receipt.json')
 shutil.copyfile(checked(resourcePool['upstreamZipFsSource']),poolSources/'ZipFileSystem-upstream.java')
 shared=json.loads((ROOT/'artifacts/native-account-shared-reference-2.27-v8.json').read_text())
 for row in shared['source']:checked(row)
 (stage/'sources/c1-development').mkdir(parents=True,exist_ok=True)
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.91-outcome-v1.json',stage/'sources/c1-development/native-launcher-1.91-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.92-outcome-v1.json',stage/'sources/c1-development/native-launcher-1.92-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.93-outcome-v1.json',stage/'sources/c1-development/native-launcher-1.93-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.95-outcome-v1.json',stage/'sources/c1-development/native-launcher-1.95-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.96-outcome-v1.json',stage/'sources/c1-development/native-launcher-1.96-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.97-outcome-v1.json',stage/'sources/c1-development/native-launcher-1.97-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.98-outcome-v1.json',stage/'sources/c1-development/native-launcher-1.98-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.99-outcome-v2.json',stage/'sources/c1-development/native-launcher-1.99-outcome-v2.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.01-outcome-v1.json',stage/'sources/c1-development/native-launcher-2.01-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.02-outcome-v1.json',stage/'sources/c1-development/native-launcher-2.02-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.00-outcome-v1.json',stage/'sources/c1-development/native-launcher-2.00-outcome-v1.json')
 shutil.copytree(ROOT/'native/nio-fs-v1',stage/'sources/c1-development/nio-fs-original',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 adapterReview=json.loads((ROOT/'artifacts/launcher-mod-compat-integration-2.27-v8.json').read_text());assert adapterReview['build']==bind(sourceReport) and adapterReview['finalDriverIdentityMatchesActualArchive']
 cachePath=ROOT/'artifacts/launcher-zink-cache-2.07-v1.json';cache=json.loads(cachePath.read_text());assert session['zinkCachePolicy']==bind(cachePath) and cache['originalObjectReproducedByteIdentically'] and cache['changedMembers']==['zink_bo.c.o']
 shutil.copyfile(cachePath,stage/'sources/c1-development/launcher-zink-cache-2.07-v1.json')
 graphicsPath=ROOT/'artifacts/launcher-graphics-reference-2.27-v8.json';graphics=json.loads(graphicsPath.read_text());assert graphics['build']==bind(sourceReport) and graphics['oldMeshBufferAndOffsetsRetainedOnFailure'] and graphics['framebufferReplacementValidatedBeforeDeletingOld'] and not graphics['physicalPs4Verified']
 growthPath=ROOT/'artifacts/launcher-mesh-growth-reference-2.27-v8.json';growth=json.loads(growthPath.read_text());assert growth['build']==bind(sourceReport) and growth['graphics']==bind(graphicsPath) and growth['nativePolicy']==bind(cachePath) and growth['physical206ResolutionAdapterByteIdentical'] and growth['speculativePaddingFailureRetriesMinimum'] and not growth['physical207Verified']
 for row in growth['source']:checked(row)
 alignmentReferencePath=ROOT/'artifacts/launcher-mesh-alignment-reference-2.27-v8.json';alignmentReference=json.loads(alignmentReferencePath.read_text());assert alignmentReference['build']==bind(sourceReport) and alignmentReference['growthReference']==bind(growthPath) and alignmentReference['meshHelpersByteIdenticalTo208'] and alignmentReference['nativeArchivesByteIdenticalTo216'] and alignmentReference['modernGameBodyRetained'] and alignmentReference['onlyRuntimeJavaBodyChangesBeyondVersionStrings']==['LegacyClassMapping.java','LegacyDiagnostics.java','LegacyForgeShutdown.java']
 placementPath=ROOT/'artifacts/launcher-gpu-placement-2.09-v2.json';placement=json.loads(placementPath.read_text());placementTest=json.loads((ROOT/'artifacts/launcher-gpu-placement-reference-2.09-v2.json').read_text());assert session['gpuPlacementPolicy']==bind(placementPath) and placementTest['policy']==bind(placementPath) and placement['originalObjectReproducedByteIdentically'] and not placement['physicalMemoryOrArenaCapacityChanged']
 ringPath=ROOT/'artifacts/launcher-upload-ring-reference-2.27-v8.json';ring=json.loads(ringPath.read_text());assert ring['build']==bind(sourceReport) and ring['genuineRingWrappedWithSentinelBytes'] and ring['originalFenceWaitsAndCopiesRetained'] and not ring['physicalPs4Verified']
 screenshotPath=ROOT/'artifacts/launcher-screenshot-reference-2.27-v8.json';screenshot=json.loads(screenshotPath.read_text());assert screenshot['build']==bind(sourceReport) and screenshot['genuineCaptureClassPatched'] and screenshot['firstResizeOnly'] and screenshot['upstreamWriterAndRestoreRetained']
 demandPath=ROOT/'artifacts/launcher-gpu-demand-2.14-v1.json';demand=json.loads(checked(session['gpuDemandPolicy']).read_text());assert session['gpuDemandPolicy']==bind(demandPath) and demand['baselineArchive']==json.loads((ROOT/'artifacts/launcher-gpu-demand-2.13-v1.json').read_text())['archive'] and demand['changedMembers']==['ac_orbis_drm.c.o'] and demand['originalObjectReproducedByteIdentically']
 demandTestPath=ROOT/'artifacts/launcher-gpu-demand-reference-2.14-v1.json';demandTest=json.loads(demandTestPath.read_text());assert demandTest['policy']==session['gpuDemandPolicy'] and demandTest['failureInjectionAndOwnershipPass'] and demandTest['exactProductionRetirementAndUnmapPass'] and not demandTest['physicalPs4Verified']
 guardPath=ROOT/'artifacts/launcher-guard-alias-reference-2.14-v1.json';guard=json.loads(guardPath.read_text());assert guard['baseline212Reproduced'] and guard['candidate214Pass'] and guard['exactRadvFlagTranslation'] and guard['exactRadvCreateMappingSequence'] and demandTest['guardMappingsIncludedInProductionRetirement']
 shutil.copyfile(guardPath,stage/'sources/c1-development/launcher-guard-alias-reference-2.14-v1.json')
 assert demandTest['splitPhysicalBackingIncludedInProductionRetirement']
 fragmentPath=ROOT/'artifacts/launcher-fragment-backing-reference-2.14-v2.json';fragment=json.loads(fragmentPath.read_text());assert fragment['baseline213SingleSpanFailureReproduced'] and fragment['allBufferBytesAndFirstPageAliasSentinelsVerified'] and fragment['physicalTotalShortageStillFails'] and fragment['failedRevokeAndPartialReleaseRetainOwnership'] and fragment['policy']['sha256']==bind(HERE/'gpu_demand_memory.h')['sha256']
 censusPath=ROOT/'artifacts/launcher-census-reference-2.14-v1.json';census=json.loads(censusPath.read_text());assert census['source']['sha256']==bind(HERE/'memory_census.cpp')['sha256'] and census['noRegistryOverflow'] and census['failedOperationsDoNotAlterLedger']
 assert (Path(session['outputDirectory'])/'memory_census.cpp').read_bytes()==(HERE/'memory_census.cpp').read_bytes()
 assert '--wrap=sceKernelReserveVirtualRange'in next(c['command']for c in session['commands']if '-pie'in c['command'])
 shutil.copyfile(fragmentPath,stage/'sources/c1-development/launcher-fragment-backing-reference-2.14-v2.json')
 shutil.copyfile(censusPath,stage/'sources/c1-development/launcher-census-reference-2.14-v1.json')
 assert all(demand[k]['sha256']==bind(HERE/n)['sha256'] for k,n in [('source','ac_orbis_drm.c'),('demandPolicy','gpu_demand_memory.h')])
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.13-outcome-v1.json',stage/'sources/c1-development/native-launcher-2.13-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.08-outcome-v1.json',stage/'sources/c1-development/native-launcher-2.08-outcome-v1.json')
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.09-outcome-v2.json',stage/'sources/c1-development/native-launcher-2.09-outcome-v2.json')
 shutil.copyfile(ringPath,stage/'sources/c1-development/launcher-upload-ring-reference-2.27-v8.json')
 checked(alignmentReference['source']);checked(alignmentReference['reproductionLog'])
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.07-outcome-v1.json',stage/'sources/c1-development/native-launcher-2.07-outcome-v1.json')
 shutil.copyfile(alignmentReferencePath,stage/'sources/c1-development/launcher-mesh-alignment-reference-2.27-v8.json')
 shutil.copyfile(growthPath,stage/'sources/c1-development/launcher-mesh-growth-reference-2.27-v8.json')
 shutil.copyfile(ROOT/'docs/native-launcher-2.27.md',stage/'sources/c1-development/native-launcher-2.27.md')
 streamingPath=ROOT/'artifacts/launcher-streaming-reference-2.27-v8.json';streaming=json.loads(streamingPath.read_text());assert streaming['build']==bind(sourceReport) and streaming['vmAlignmentPolicyRetained'] and streaming['gpuPlacementPolicy']==session['gpuPlacementPolicy'] and streaming['controllerFpsBatchingBodyUnchanged']
 logBatchPath=ROOT/'artifacts/launcher-log-batch-reference-2.27-v8.json';logBatch=json.loads(logBatchPath.read_text());assert streaming['logBatch']==bind(logBatchPath)
 assert bind(Path(session['outputDirectory'])/'java-source/AuthLogGuard.java') in logBatch['sources'] or (Path(session['outputDirectory'])/'java-source/AuthLogGuard.java').read_bytes()==(HERE/'auth/AuthLogGuard.java').read_bytes()
 shutil.copyfile(ROOT/'artifacts/native-launcher-2.03-outcome-v1.json',stage/'sources/c1-development/native-launcher-2.03-outcome-v1.json')
 # Bind the new GPU and mod compatibility changes separately from retained runtime evidence.
 gpuVa=json.loads(checked(session['gpuVaPolicy']).read_text());gpuTest=json.loads((ROOT/'artifacts/launcher-gpu-va-reference-2.02-v1.json').read_text());assert gpuTest['policyBuild']==session['gpuVaPolicy']
 alignment=json.loads(checked(session['vmAlignmentPolicy']).read_text());alignmentTest=json.loads((ROOT/'artifacts/launcher-vm-align-reference-2.03-v1.json').read_text())
 assert alignment['baselineArchive']==gpuVa['archive'] and alignmentTest['policy']==session['vmAlignmentPolicy'] and adapterReview['vmAlignment']==session['vmAlignmentPolicy']
 assert json.loads(checked(session['gpuDemandPolicy']).read_text())['archive']['sha256'] in (Path(session['outputDirectory'])/'identity.h').read_text()
 assert adapterReview['pipelinePlan']==session['pipelineProfilePolicy'] and adapterReview['provenBatchingMethodSourceUnchanged'] and adapterReview['calibrationMigrationByteIdentical']
 compat=json.loads(checked(session['modCompatibilityPolicy']).read_text());assert compat['derivedLoader']==session['minecraftLaunchPayloads']['runtime/fabric/fabric-loader-0.16.14-orbis.3.jar']
 assert any('MOD_COMPAT_REFERENCE_PASS' in Path(c['log']['path']).read_text(errors='replace')for c in fabricReview['commands'])
 assert 'if(Boolean.getBoolean("ps4java.developer"))HeapExperiment.run();' in (Path(session['outputDirectory'])/'java-source/RealMinecraftStart.java').read_text()
 shutil.copytree(ROOT/'native/network-interface-v1',stage/'sources/c1-development/network-interface-v1')
 shutil.copyfile(ROOT/'artifacts/minecraft-c1-1.71-outcome-v1.json',stage/'sources/c1-development/minecraft-c1-1.71-outcome-v1.json')
 generated=Path(session['outputDirectory'])
 consumed=stage/'sources/c1-development/actual-game-v203';consumed.mkdir(parents=True)
 for row in session['sources']+session['javaSources']:
  origin=checked(row);shutil.copyfile(origin,consumed/origin.name)

 policy=json.loads(checked(session['externalModules']).read_text());vmPolicy=json.loads(checked(session['vmPolicy']).read_text());assert session['activeJvmArchive']==vmPolicy['activeJvmArchive'] and vmPolicy['originalArchive']==policy['bootJvmArchive']
 httpSources=stage/'sources/c1-development/public-http-module-2.27'
 shutil.copytree(Path(policy['outputDirectory'])/'source',httpSources/'source')
 shutil.copytree(Path(policy['outputDirectory'])/'legal',httpSources/'legal')
 httpReference=json.loads((ROOT/'artifacts/launcher-modulepath-reference-1.95-v1.json').read_text())
 assert httpReference['modulePolicy']==bind(ROOT/'artifacts/launcher-modulepath-1.95-v1.json')
 assert session['minecraftLaunchPayloads']['runtime/launcher-modules/java.net.http.jar']==policy['httpModule']
 shutil.copyfile(ROOT/'artifacts/native-launcher-1.94-outcome-v1.json',httpSources/'physical-1.94-outcome.json')
 shutil.copyfile(checked(session['primitivesSource']),consumed/'zero-hotspot-primitives-current-policy.cpp')
 shutil.copyfile(checked(vmPolicy['header']),consumed/'vm_metadata_policy.h')
 shutil.copyfile(checked(session['vmPolicy']),consumed/'vm-policy-receipt.json')
 shutil.copyfile(checked(policy['bootPrimitivesSource']),consumed/'zero-hotspot-primitives-before-policy-repair.cpp')
 shutil.copyfile(checked(policy['loaderPolicySource']),consumed/'ModuleLoaderMap.java')
 shutil.copyfile(checked(session['externalModules']),consumed/'external-source-module-policy.json')
 openal=json.loads(checked(session['openalCwdBuild']).read_text())
 for name in ['COPYING','LICENSE-pffft']:
  shutil.copyfile(Path(openal['outputDirectory'])/name,consumed/('OPENAL-'+name))

 failed=stage/'sources/c1-development/minecraft-c1-v176';failed.mkdir(parents=True);shutil.copyfile(ROOT/'native/minecraft-c1-v176/native_alloc.c',failed/'native_alloc.c')
 for folder in sorted((ROOT/'native').glob('hotspot-c1-*'))+[HERE,ROOT/'native/legacy189',ROOT/'native/legacy-lwjgl2',ROOT/'native/legacy-runtime-v227',ROOT/'native/legacy-display-v219',ROOT/'native/forge189']:
  if folder.is_dir():shutil.copytree(folder,stage/'sources/c1-development'/folder.name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 process=json.loads((ROOT/'artifacts/process-compat-1.79-v1.json').read_text(encoding='utf-8'))
 process_dir=stage/'sources/c1-development/process-compat-1.79';process_dir.mkdir(parents=True)
 shutil.copyfile(checked(process['source']),process_dir/'ProcessBuilder.java')
 shutil.copytree(Path(process['outputDirectory'])/'legal',process_dir/'legal')
 for evidence in ['process-compat-1.79-v1.json','minecraft-c1-1.77-outcome-v1.json','minecraft-c1-1.77-preserved-v1.json','minecraft-heap-host-1.78-v1.json','minecraft-c1-1.78-outcome-v1.json','bootstrap-directory-reference-1.79-v1.json']:
  shutil.copyfile(ROOT/'artifacts'/evidence,stage/'sources/c1-development'/evidence)
 shutil.copytree(ROOT/'native/world-loading-v180',stage/'sources/c1-development/world-loading-v180',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 shutil.copyfile(ROOT/'artifacts/minecraft-c1-1.79-outcome-v2.json',stage/'sources/c1-development/minecraft-c1-1.79-outcome-v2.json')
 shutil.copyfile(ROOT/'artifacts/game-performance-reference-1.81-v1.json',stage/'sources/c1-development/game-performance-reference-1.81-v1.json')
 shutil.copytree(ROOT/'native/performance-v181',stage/'sources/c1-development/performance-v185',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 for name in ['minecraft-c1-1.80-outcome-v1.json','minecraft-c1-1.80-preserved-v1.json']:shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)
 for evidence in sorted((ROOT/'artifacts').glob('chunk-profile-*.json')):
  shutil.copyfile(evidence,stage/'sources/c1-development'/evidence.name)
 for name in ['minecraft-c1-1.82-outcome-v1.json','native-launcher-reference-1.85-v3.json','heap2048-reference-1.82-v2.json','heap2048-cardtable-reuse-1.82-v1.json','heap2048-profile-1.82-v1.json','heap2048-final-equivalence-1.82-v1.json','pc-reference-log-isolation-correction-1.82-v1.json','game-exact-target-reference-1.82-v1.json','minecraft-c1-1.81-outcome-v1.json','minecraft-c1-1.81-preserved-v1.json']:shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)
 for name in ['native-launcher-candidates-1.85-v1.json', 'minecraft-c1-1.83-outcome-v1.json', 'minecraft-c1-1.83-preserved-v1.json']:shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)
 shutil.copytree(ROOT/'native/launcher-v185/assets',stage/'launcher',dirs_exist_ok=True)
 shutil.copyfile(ROOT/'native/launcher-v185/assets/icon0.png',stage/'sce_sys/icon0.png')
 (stage/'launcher/catalog').mkdir();shutil.copyfile(HERE/'services/catalog-bootstrap/mojang-manifest-v2.json',stage/'launcher/catalog/mojang-manifest-v2.json')
 shutil.copyfile(sourceReport,stage/'sources/c1-development/linked-session.json')
 for evidence in sorted((ROOT/'artifacts').glob('*2.27*.json')):
  shutil.copyfile(evidence,stage/'sources/c1-development'/evidence.name)
 # Public certificate-source attribution accompanies the deterministic CA store.
 trust=json.loads((ROOT/'artifacts/launcher-trust-1.87-v1.json').read_text())
 shutil.copyfile(ROOT/'artifacts/launcher-trust-1.87-v1.json',stage/'sources/c1-development/launcher-trust-1.87-v1.json')
 (stage/'runtime/lib/security/CA-SOURCE.txt').write_text('Public Mozilla CA export via https://curl.se/ca/cacert-2026-10-20.pem\nSHA256 '+trust['sourceSha256']+'\nLicense: MPL-2.0; https://www.mozilla.org/MPL/2.0/\nNo host/user certificates or private keys. Java PKIX and HTTPS hostname validation remain enabled.\n')
 # The unchanged VM archive and output-hook object are consumed from 1.66.
 # Preserve their exact generated sources alongside the new harness sources.
 oldSessionPath=ROOT/'artifacts/c1-standalone-build-1.66-v1.json'
 oldSession=json.loads(oldSessionPath.read_text(encoding='utf-8'))
 carried=stage/'sources/c1-development/consumed-c1-v166';carried.mkdir(parents=True)
 for row in [oldSession['primitivesSource']]+[r for r in oldSession['sources'] if Path(r['path']).name=='vm_output.cpp']:
  path=checked(row);shutil.copyfile(path,carried/path.name)
 shutil.copyfile(oldSessionPath,carried/'linked-source-receipt.json')

 # Carry the exact consumed native fix sources and public reference with its
 # original copyright/license, rather than only machine-specific path refs.
 fixPath=ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json';fix=json.loads(fixPath.read_text(encoding='utf-8'))
 fixed=stage/'sources/c1-development/consumed-native-fpe-v9';fixed.mkdir(parents=True)
 for key in ['header','publicReference','osSource','diagnosticSource']:
  origin=checked(fix[key]);shutil.copyfile(origin,fixed/origin.name)
 (fixed/'PUBLIC-REFERENCE.txt').write_text(fix['publicReferenceUrl']+'\nThe retained reference contains its original copyright and redistribution terms.\n',encoding='utf-8')

 for name in ['minecraft-c1-1.73-outcome-v1.json','openal-cwd-build-1.74-v1.json','openal-cwd-reference-1.74-v1.json','minecraft-c1-1.72-outcome-v1.json','c1-console-1.68-success-v1.json','native-launcher-reference-1.85-v3.json','minecraft-c1-1.69-crash-v1.json','hotspot-c1-orbis-core-v5.json','hotspot-c1-orbis-link-v7.json','hotspot-c1-validation-v8.json','c1-policy-reference-1.66-v1.json','c1-codecache-reference-v1.json','c1-jni-error-reference-v8.json','hotspot-c1-orbis-fpe-v9.json']:
  shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)
 for name in ['minecraft-c1-1.74-outcome-v1.json','minecraft-c1-1.74-preserved-v1.json','lan-native-build-1.75-v3.json','lan-native-reference-1.75-v2.json','display-native-1.76-v3.json','fps-gl-reference-1.75-v1.json','minecraft-c1-evidence-reference-1.75-v1.json','video-generation-reference-1.75-v2.json','minecraft-c1-1.75-outcome-v1.json','minecraft-c1-1.75-preserved-v1.json','wsi-native-1.76-v2.json','minecraft-c1-1.76-outcome-v1.json']:
  shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)
 shutil.copyfile(ROOT/'docs/native-launcher-2.27.md',stage/'sources/c1-development/2.27-notes.md')
 checked(baseline['privateValidator']);validator=HERE/'verify_package_structure.py';spec=importlib.util.spec_from_file_location('preserved_structure_validator',validator);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 elf=checked(session['executable']);auth=(ROOT/'native/ps4/self-authinfo.hex').read_text(encoding='utf-8').strip();assert re.fullmatch('[a-fA-F0-9]{272}',auth)
 oelf=out/'c1.oelf';eboot=stage/'eboot.bin'
 run([SDK/'bin/windows/create-fself.exe','-in',elf,'-out',oelf,'--eboot',eboot,'--paid','0x3800000000000011','--authinfo',auth],'convert-c1-self')
 lifecycle=v.validate_lifecycle(elf);tls=v.validate_tls_layout(elf,oelf);converted=v.validate_oelf(oelf);self_result=v.validate_self(eboot,oelf,True,bytes.fromhex(auth))
 content='IV0000-PSJV00004_00-ORBISCRAFT000000';tool=SDK/'bin/windows/PkgTool.Core.exe';sfo=stage/'sce_sys/param.sfo'
 run([tool,'sfo_setentry',sfo,'TITLE_ID','--type','Utf8','--maxsize','12','--value','PSJV00004'],'sfo-launcher-title-id')
 run([tool,'sfo_setentry',sfo,'CONTENT_ID','--type','Utf8','--maxsize','48','--value',content],'sfo-launcher-content-id')
 # This is the new output copy; the prior SFO stays immutable.
 run([tool,'sfo_setentry',sfo,'APP_VER','--type','Utf8','--maxsize','8','--value','2.27'],'sfo-app-version')
 run([tool,'sfo_setentry',sfo,'VERSION','--type','Utf8','--maxsize','8','--value','2.27'],'sfo-version')
 run([tool,'sfo_setentry',sfo,'TITLE','--type','Utf8','--maxsize','128','--value','OrbisCraft Launcher'],'sfo-title')
 sfo_values=v.parse_sfo(sfo.read_bytes());assert sfo_values['APP_VER']=='2.27' and sfo_values['TITLE_ID']=='PSJV00004'
 metadata=dict(schema=1,appVersion='2.27',buildId=session['buildId'],purpose='Legacy Forge integrated-server shutdown checkpoints and indexed scheduled-tick save queries; physical227 repair and performance pending.',sourceSession=bind(sourceReport),sourceElf=session['executable'],validationJar=session['probeJar'],deadlineSeconds=None,codecachePolicyGate='64MiB actual code-cache mapping/protection gates retained',nativeSignalFix=bind(ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json'),expandedSuiteReference=bind(ROOT/'artifacts/hotspot-c1-validation-v8.json'),requiredNativeMethodStatus=31,javaHeapExecutable=False,gameplayVerified=False,priorC1ConsoleExecutionVerified=True,candidateC1ConsoleExecutionVerified=False,originalMinecraftPackagePreserved=bind(baselineReport),workingGameFilesModified=False,runtimeClassTimingWrappersEnabled=True,terrainMethodBodiesUnchanged=False,terrainArithmeticAndSeedStatePreserved=True,worldSaveDurabilityPreserved=True,sourceProvenanceStatus='partial_historical_builder_divergence_inherited; new source/object receipts retained; not claimed whole-binary reproducible',privateDevelopmentPackage=True,publicRedistributionReady=False)
 (stage/'c1-test-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
 (stage/'C1-TEST-README.txt').write_text((HERE/'TEST-NOTES-DELIVERY.txt').read_text(encoding='utf-8'),encoding='utf-8')
 # Audit actual staged JAR contents, not only names.
 import zipfile
 auditedJars=[]
 for item in stage.rglob('*.jar'):
  with zipfile.ZipFile(item) as archive:
   names=set(archive.namelist());assert 'net/minecraft/client/main/Main.class' not in names,'Proprietary game client in package';assert 'com/mojang/authlib/GameProfile.class' not in names,'Authlib belongs in official downloader';assert 'optifine/OptiFineClassTransformer.class' not in names and 'Config.class' not in names,'OptiFine belongs in explicit official download, never the PKG'
  assert item.name not in ['orbiscraft-native-controller-0.1.0.jar','JoypadMod-1.8.9-11.15.1.1722.jar'],'Unwanted substitute controller mod'
  auditedJars.append(item.relative_to(stage).as_posix())
 assert not any('/assets/objects/' in p.as_posix() for p in stage.rglob('*'))
 metadata['proprietaryMinecraftClientInPackage']=False;metadata['proprietaryGameAssetsInPackage']=False;metadata['newCustomControllerModIncluded']=False;metadata['auditedJars']=auditedJars
 (stage/'c1-test-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
 payload={p.relative_to(stage).as_posix():bind(p) for p in sorted(stage.rglob('*')) if p.is_file()}
 (stage/'c1-payload-manifest.json').write_text(json.dumps(dict(schema=1,buildId=session['buildId'],payloads=payload,manifestHashOutsidePackage=True),indent=2)+'\n',encoding='utf-8')
 # Upstream FO resource-pack filenames contain spaces. They are XML attribute
 # values below, never shell arguments; preserve the upstream names/options.
 targets=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file())
 assert all(not n.startswith('/') and '\\' not in n and not any(c in n for c in ['\x00','\r','\n']) and all(part not in ['', '.', '..'] for part in n.split('/')) for n in targets)
 gp4=stage/'c1-test.gp4';run([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files','sce_sys/param.sfo'],'create-gp4-template',cwd=stage)
 tree=ET.parse(gp4);filesnode=tree.getroot().find('files');assert filesnode is not None;template_file=filesnode.find('file');assert template_file is not None;attributes=dict(template_file.attrib);filesnode.clear();filesnode.set("img_no","0")
 for relative in targets:
  attrs=dict(attributes);attrs.update(targ_path=relative,orig_path=relative);ET.SubElement(filesnode,'file',attrs)
 rootdir=tree.getroot().find('rootdir');assert rootdir is not None;rootdir.clear();directories={'':rootdir}
 for name in targets:
  parts=name.split('/')[:-1]
  for i in range(1,len(parts)+1):
   relative='/'.join(parts[:i])
   if relative not in directories:directories[relative]=ET.SubElement(directories['/'.join(parts[:i-1])],'dir',{'targ_name':parts[i-1]})
 tree.write(gp4,encoding='utf-8',xml_declaration=True)
 run([tool,'pkg_build',gp4.name,out],'build-package',cwd=stage);package=out/(content+'.pkg');text=run([tool,'pkg_validate',package],'validate-crypto');assert not re.search(r'\[(FAIL|ERROR|BAD)\]',text)
 extract=out/'extracted';run([tool,'pkg_extract',package,extract],'extract-package')
 raw,entries=v.package_metadata(package,content,sfo_values,(stage/'sce_sys/icon0.png').read_bytes())
 verified=[]
 for name in targets:
  expected=(stage/name).read_bytes();path=extract/'uroot'/name
  if path.is_file():actual=path.read_bytes();source='extracted PFS'
  else:
   entry={'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}.get(name);assert entry is not None,'Missing payload '+name;actual=entries[entry];source='package system entry'
  if name=='sce_sys/param.sfo':assert all(v.parse_sfo(actual).get(k)==value for k,value in sfo_values.items())
  else:assert actual==expected,'Extracted bytes differ '+name
  verified.append(dict(target=name,staged=bind(stage/name),actualSha256=hashlib.sha256(actual).hexdigest(),actualBytes=len(actual),extractedSource=source))
 result=dict(schema=1,status='private_c1_test_package_structurally_cryptographically_and_payload_validated',appVersion='2.27',title='OrbisCraft Launcher',buildId=session['buildId'],sourceSession=bind(sourceReport),baseline=bind(baselineReport),package=bind(package),oelf=bind(oelf),eboot=bind(eboot),lifecycle=lifecycle,tls=tls,oelfStructure=converted,selfStructure=self_result,outputDirectory=str(out),sfo=sfo_values,payloads=verified,metadata=metadata,builder=bind(__file__),validator=bind(validator),commands=commands,consoleTested=False,uploaded=False,sourceProvenanceStatus=metadata['sourceProvenanceStatus'],publicRedistributionReady=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),package=str(package),sha256=result['package']['sha256'],files=len(verified))))
if __name__=='__main__':main()
