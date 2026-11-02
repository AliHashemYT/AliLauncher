"""Create a source-bound research record; never runs Mesa, Vulkan or GL."""
from pathlib import Path
import ast,hashlib,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
fetch_path=ROOT/'artifacts/gpu-source-fetch.json'
fetch=json.loads(fetch_path.read_text())
mesa=next(row for row in fetch['sources'] if row['name']=='mesa-ps4')
assert mesa['revision']=='1a59cc147b54e3970814b37313e2f27357672e9d'
base=Path(mesa['directory'])
def bind(path):
    path=Path(path).resolve()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
relative=['src/egl/drivers/dri2/platform_orbis.c','include/EGL/eglmesaext.h',
    'src/egl/main/egldisplay.c','src/egl/drivers/dri2/egl_dri2.c',
    'src/egl/main/eglapi.c','src/gallium/drivers/zink/zink_screen.c',
    'src/gallium/drivers/zink/zink_device_info.py',
    'src/gallium/drivers/zink/VP_ZINK_requirements.json',
    'src/amd/vulkan/radv_physical_device.c','src/amd/common/ac_orbis_drm.c',
    'src/mesa/main/version.c']
required=[]
tree=ast.parse((base/relative[6]).read_text(encoding='utf8'))
for node in ast.walk(tree):
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='Extension':
        if any(k.arg=='required' and isinstance(k.value,ast.Constant) and k.value.value is True for k in node.keywords):
            required.append(ast.literal_eval(node.args[0]))
assert set(required)=={'VK_KHR_maintenance1','VK_KHR_maintenance5',
    'VK_KHR_create_renderpass2','VK_KHR_dynamic_rendering','VK_KHR_descriptor_update_template'}
profiles=json.loads((base/relative[7]).read_text())
profile=profiles['profiles']['VP_ZINK_gl32_baseline']
names=[]
for capability in profile['capabilities']:
    names.extend(capability if isinstance(capability,list) else [capability])
screen=(base/relative[5]).read_text(encoding='utf8')
assert 'if (!screen->info.rb2_feats.nullDescriptor)' in screen
assert '!screen->info.have_KHR_timeline_semaphore && !screen->info.feats12.timelineSemaphore' in screen
radv=(base/relative[8]).read_text(encoding='utf8')
assert '.EXT_border_color_swizzle = pdev->info.gfx_level >= GFX10' in radv
platform=(base/relative[0]).read_text(encoding='utf8')
assert 'driver_name = strdup("zink")' in platform and 'dri2_setup_device(disp, EGL_TRUE)' in platform
report={'schema':1,'status':'source_review_only','mesaRevision':mesa['revision'],
    'consoleTested':False,'realDriverCalled':False,'openGL32Verified':False,
    'gpuOpenGLVerified':False,'nativePlay':False,'performanceMeasured':False,
    'eglPlatform':{'publicConstant':'EGL_PLATFORM_ORBIS_MESA','value':0x31E0,
        'nativeDisplayMustBeNull':True,'deviceSoftwareLabelIsHardwareEvidence':False,
        'pbufferReadbackIsVideoOutPresentation':False},
    'generatedRequiredExtensions':required,
    'additionalScreenCreationRequirements':['robustness2 nullDescriptor',
        'KHR_timeline_semaphore or Vulkan12 timelineSemaphore'],
    'openGL32Profile':profile,
    'referencedCapabilities':{name:profiles['capabilities'][name] for name in names},
    'profileDiscrepancy':{'extension':'VK_EXT_border_color_swizzle',
        'radvCondition':'gfx_level >= GFX10','runtimeAvailabilityMeasured':False,
        'smallSceneSuccessEstablishesProfileCompliance':False},
    'inputs':[bind(__file__),bind(HERE/'README.md'),bind(fetch_path)]+[bind(base/r) for r in relative],
    'scope':'Bound static-source expectations and preserved profile alternatives only. No capability query, GL context, GPU draw, renderer measurement or benchmark.'}
out=HERE/'source-review.json';out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'report':str(out),
    'requiredExtensions':len(required),'profileCapabilityGroups':len(profile['capabilities'])}))
