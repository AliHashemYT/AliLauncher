/* AliLauncher by AliHashemYT: new SDL3 Orbis driver; SDL upstream untouched.
 * This component requires a complete SDL3 build and physical WSI verification.
 * It is not a replacement DLL for existing Minecraft/GLFW versions.
 */
#include "SDL_internal.h"
#include "video/SDL_sysvideo.h"
#include "video/SDL_vulkan_internal.h"
#include "events/SDL_mouse_c.h"
#include "events/SDL_keyboard_c.h"
#include "events/SDL_windowevents_c.h"
#include <orbis/Sysmodule.h>
#include <vulkan/vulkan.h>
#include <stdlib.h>
#include "SDL_orbisenvironment.h"

extern void AliSDL_PumpInput(SDL_Window *window);
extern void AliSDL_CloseInput(void);
extern bool AliSDL_WarpMouse(SDL_Window*,float,float);
static bool relative_mode(bool enabled){
    // SDL owns the mode flag. PumpInput already emits genuine raw HID deltas
    // in relative mode, so no unsupported desktop cursor warp is required.
    (void)enabled;return true;
}
extern PFN_vkVoidFunction vkGetInstanceProcAddr(VkInstance,const char*);
static SDL_Window *orbis_window;
static int output_w=1280,output_h=720;
static const char *const extensions[]={VK_KHR_SURFACE_EXTENSION_NAME,VK_EXT_HEADLESS_SURFACE_EXTENSION_NAME};
static bool mode(int w,int h){return (w==1280&&h==720)||(w==1600&&h==900)||(w==1920&&h==1080);}
static bool init(SDL_VideoDevice *device){
    (void)device;
    const OrbisSysModuleInternal modules[]={ORBIS_SYSMODULE_INTERNAL_VIDEO_OUT,ORBIS_SYSMODULE_INTERNAL_USER_SERVICE,ORBIS_SYSMODULE_INTERNAL_PAD};
    for(unsigned n=0;n<SDL_arraysize(modules);++n){
        int code=(int)sceSysmoduleLoadModuleInternal(modules[n]);
        if(code)return SDL_SetError("Orbis display/input service initialization failed: %d",code);
    }
    SDL_Mouse* mouse=SDL_GetMouse();mouse->SetRelativeMouseMode=relative_mode;mouse->WarpMouse=AliSDL_WarpMouse;
    SDL_DisplayMode m;SDL_zero(m);m.format=SDL_PIXELFORMAT_XRGB8888;m.w=output_w;m.h=output_h;m.refresh_rate=60.0f;
    return SDL_AddBasicVideoDisplay(&m)!=0;
}
static bool create(SDL_VideoDevice *device,SDL_Window *window,SDL_PropertiesID props){
    (void)device;(void)props;
    if(orbis_window)return SDL_SetError("Orbis supports one native game window");
    if(!(window->flags&SDL_WINDOW_VULKAN))return SDL_SetError("Orbis SDL OpenGL backend is not ported yet");
    if(!mode(window->w,window->h))return SDL_SetError("Unsupported Orbis render dimensions");
    char text[32];SDL_snprintf(text,sizeof(text),"%dx%d",window->w,window->h);
    int env_code=AliSDL_SetProcessEnvironment("ORBIS_EGL_MODE",text);
    if(env_code)return SDL_SetError("Cannot synchronize Orbis WSI extent: %d",env_code);
    output_w=window->w;output_h=window->h;orbis_window=window;
    SDL_SetKeyboardFocus(window);SDL_SetMouseFocus(window);return true;
}
static void destroy(SDL_VideoDevice *device,SDL_Window *window){
    (void)device;if(window==orbis_window){AliSDL_CloseInput();orbis_window=NULL;}
}
static void size(SDL_VideoDevice *device,SDL_Window *window){
    (void)device;
    // Do not acknowledge a resize before a PS4-safe swapchain transaction exists.
    // Keep the last extent rather than reporting a desktop resize that never happened.
    if(window->pending.w!=output_w||window->pending.h!=output_h)SDL_SetError("Live Orbis SDL resize pending swapchain validation");
    SDL_SendWindowEvent(window,SDL_EVENT_WINDOW_RESIZED,output_w,output_h);
}
static SDL_FullscreenResult fullscreen(SDL_VideoDevice *d,SDL_Window *w,SDL_VideoDisplay *display,SDL_FullscreenOp op){
    (void)d;(void)display;(void)op;
    if(w!=orbis_window)return SDL_FULLSCREEN_FAILED;
    // Console window state does not imply a desktop display-mode change.
    return SDL_FULLSCREEN_SUCCEEDED;
}
static void pump(SDL_VideoDevice *d){(void)d;if(orbis_window)AliSDL_PumpInput(orbis_window);}
static void quit(SDL_VideoDevice *d){(void)d;AliSDL_CloseInput();orbis_window=NULL;}
static bool load(SDL_VideoDevice *d,const char *path){
    if(path&&*path)return SDL_SetError("Desktop Vulkan loader paths are unavailable on Orbis");
    if(d->vulkan_config.loader_handle)return true;
    PFN_vkEnumerateInstanceExtensionProperties enumerate=(PFN_vkEnumerateInstanceExtensionProperties)vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceExtensionProperties");
    if(!enumerate)return SDL_SetError("Static Orbis Vulkan entrypoint unavailable");
    uint32_t count=0;if(enumerate(NULL,&count,NULL)!=VK_SUCCESS||count>1024)return SDL_SetError("Orbis Vulkan extension query failed");
    VkExtensionProperties *items=SDL_calloc(count?count:1,sizeof(*items));if(!items)return false;
    VkResult result=enumerate(NULL,&count,items);bool surface=false,headless=false;
    for(uint32_t n=0;n<count&&result==VK_SUCCESS;n++){
        surface|=!SDL_strcmp(items[n].extensionName,extensions[0]);headless|=!SDL_strcmp(items[n].extensionName,extensions[1]);
    }
    SDL_free(items);if(result!=VK_SUCCESS||!surface||!headless)return SDL_SetError("Required Orbis WSI extensions unavailable");
    // Static loader ownership marker. Unload never calls SDL_UnloadObject on it.
    d->vulkan_config.loader_handle=(SDL_SharedObject*)d;
    d->vulkan_config.vkGetInstanceProcAddr=(SDL_FunctionPointer)vkGetInstanceProcAddr;
    d->vulkan_config.vkEnumerateInstanceExtensionProperties=(SDL_FunctionPointer)enumerate;
    return true;
}
static void unload(SDL_VideoDevice *d){d->vulkan_config.loader_handle=NULL;d->vulkan_config.vkGetInstanceProcAddr=NULL;}
static const char *const *instance_extensions(SDL_VideoDevice *d,Uint32 *count){(void)d;if(count)*count=SDL_arraysize(extensions);return extensions;}
static bool surface(SDL_VideoDevice *d,SDL_Window *w,VkInstance instance,const VkAllocationCallbacks *allocator,VkSurfaceKHR *out){
    (void)d;if(w!=orbis_window||!out)return SDL_SetError("No Orbis Vulkan window");
    *out=VK_NULL_HANDLE;PFN_vkCreateHeadlessSurfaceEXT create_surface=(PFN_vkCreateHeadlessSurfaceEXT)vkGetInstanceProcAddr(instance,"vkCreateHeadlessSurfaceEXT");
    if(!create_surface)return SDL_SetError("Orbis surface dispatch unavailable");
    VkHeadlessSurfaceCreateInfoEXT info={.sType=VK_STRUCTURE_TYPE_HEADLESS_SURFACE_CREATE_INFO_EXT};
    VkResult r=create_surface(instance,&info,allocator,out);
    // This surface is wired to VideoOut by our Mesa WSI. A returned handle alone
    // is NOT evidence of HDMI presentation; the separate native probe checks it.
    return r==VK_SUCCESS?true:SDL_SetError("Orbis Vulkan surface failed: %d",r);
}
static void destroy_surface(SDL_VideoDevice *d,VkInstance i,VkSurfaceKHR s,const VkAllocationCallbacks *a){
    (void)d;PFN_vkDestroySurfaceKHR f=(PFN_vkDestroySurfaceKHR)vkGetInstanceProcAddr(i,"vkDestroySurfaceKHR");if(f&&s)f(i,s,a);
}
static void free_device(SDL_VideoDevice *d){SDL_free(d);}
static SDL_VideoDevice *device(void){
    SDL_VideoDevice *d=SDL_calloc(1,sizeof(*d));if(!d)return NULL;
    d->VideoInit=init;d->VideoQuit=quit;d->CreateSDLWindow=create;d->DestroyWindow=destroy;
    d->SetWindowSize=size;d->SetWindowFullscreen=fullscreen;d->PumpEvents=pump;d->free=free_device;
    d->Vulkan_LoadLibrary=load;d->Vulkan_UnloadLibrary=unload;d->Vulkan_GetInstanceExtensions=instance_extensions;
    d->Vulkan_CreateSurface=surface;d->Vulkan_DestroySurface=destroy_surface;return d;
}
VideoBootStrap ORBIS_bootstrap={"orbis","AliLauncher native PS4 VideoOut / RADV",device,NULL,false};
