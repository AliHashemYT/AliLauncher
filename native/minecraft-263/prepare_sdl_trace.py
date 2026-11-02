"""Low-frequency stage observations in real SDL startup; preserve every call."""
from common import *
import importlib.util
spec=importlib.util.spec_from_file_location('sdl_trace_helpers',ROOT/'native/openjdk/prepare-source.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
def instrument(source,text):
    groups={
        'SDL.c':{
            'void SDL_InitMainThread(void)':['SDL_InitTLSData();','SDL_InitEnvironment();','SDL_InitTicks();','SDL_InitFilesystem();',
                'value = SDL_GetAppMetadataProperty(SDL_PROP_APP_METADATA_NAME_STRING);',
                'SDL_LogInfo(SDL_LOG_CATEGORY_SYSTEM, "App name: %s", value ? value : "<unspecified>");'],
            'bool SDL_InitSubSystem(SDL_InitFlags flags)':['SDL_InitMainThread();'],
        },
        'SDL_events.c':{
            'bool SDL_InitEvents(void)':['SDL_InitMainThreadCallbacks();','SDL_InitQuit();'],
        },
    }
    changed=False
    for signature,anchors in groups.get(source.name,{}).items():
        original=h.extract_function(text,signature);body=original
        for anchor in anchors:
            assert body.count(anchor)==1,(source.name,anchor)
            label=source.name+':'+anchor.replace('"','').replace('\\','')
            body=body.replace(anchor,'ps4java_gpu_trace("SDL-init-enter '+label+'",100,0); '+anchor+' ps4java_gpu_trace("SDL-init-leave '+label+'",100,0);',1)
        text=text.replace(original,body,1);changed=True
    if changed:text='/* AliLauncher startup observations; original operations retained. */\nextern void ps4java_gpu_trace(const char*,int,int);\n'+text
    return text
