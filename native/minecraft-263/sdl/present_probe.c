/* AliLauncher by AliHashemYT. Actual SDL3 + direct RADV WSI, not Minecraft. */
#define SDL_MAIN_HANDLED 1
#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>
#include <SDL3/SDL_vulkan.h>
#include <vulkan/vulkan.h>
#include <orbis/libkernel.h>
#include <orbis/SystemService.h>
#include <orbis/Sysmodule.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include "sdl_probe_identity.h"
#include "video_trace.h"
#include "fault.h"
#include "fault_stack.h"
#include "SDL_orbisenvironment.h"
extern int ps4java_gpu_submission_resolve(void);
static FILE *trace,*driver;
static pthread_mutex_t log_lock=PTHREAD_MUTEX_INITIALIZER;
static uint64_t start,run;
static char prefix[256];
static int stack_fd=-1;
static unsigned sdl_log_calls;
static atomic_int done;
static struct {
    int code,stage,sdl_version,thread_ok,event_ok,window_ok,cleanup,presented;
    int width,height,device_vendor,gamepads,gamepad_type,gamepad_vendor,gamepad_product;
    int key_events,text_events,mouse_events,pad_events;
    uint64_t stack_bytes,elapsed;
    Ps4JavaGpuVideoStats video;
    char error[512];
} result;
void ps4java_gpu_trace(const char* operation,int stage,int code){
    // Submission forwarding still happens; repetitive successful trace flushes
    // are excluded. Actual counters and errors are retained separately.
    if(!code&&(stage==5||!strcmp(operation,"window-video-submit")||!strcmp(operation,"window-video-acknowledged")))return;
    pthread_mutex_lock(&log_lock);
    if(trace){fprintf(trace,"{\"elapsedUs\":%llu,\"stage\":\"%s\",\"value\":%d,\"code\":%d}\n",
        (unsigned long long)(sceKernelGetProcessTime()-start),operation,stage,code);fflush(trace);fsync(fileno(trace));}
    pthread_mutex_unlock(&log_lock);
}
void ps4java_gpu_driver_log(int level,const char* tag,const char* format,va_list args){
    (void)level;(void)tag;char text[2048];int n=vsnprintf(text,sizeof(text),format,args);if(n<0)return;
    pthread_mutex_lock(&log_lock);
    if(driver&&ftell(driver)<1024*1024){fwrite(text,1,(size_t)n<sizeof(text)?(size_t)n:sizeof(text)-1,driver);fputc('\n',driver);fflush(driver);}
    pthread_mutex_unlock(&log_lock);
}
static void capture_sdl_error(void){SDL_strlcpy(result.error,SDL_GetError(),sizeof(result.error));}
static void SDLCALL sdl_log(void* userdata,int category,SDL_LogPriority priority,const char* message){
    // SDL's default logger writes to inherited stderr. Use this probe's own
    // verified file instead, as with the established driver log integration.
    (void)userdata;pthread_mutex_lock(&log_lock);++sdl_log_calls;
    if(driver&&ftell(driver)<1024*1024){fprintf(driver,"SDL category=%d priority=%d %.1800s\n",category,(int)priority,message?message:"");fflush(driver);}
    pthread_mutex_unlock(&log_lock);
}
static int SDLCALL thread_probe(void* data){SDL_SignalSemaphore((SDL_Semaphore*)data);return 263;}
static int sdl_thread_check(void){
    SDL_LockRWLockForReading(NULL);SDL_UnlockRWLock(NULL);
    SDL_RWLock* rw=SDL_CreateRWLock();if(!rw)return EIO;
    SDL_LockRWLockForReading(rw);int exclusive=SDL_TryLockRWLockForWriting(rw);
    if(exclusive){SDL_UnlockRWLock(rw);SDL_UnlockRWLock(rw);SDL_DestroyRWLock(rw);return EPROTO;}
    int shared=SDL_TryLockRWLockForReading(rw);if(shared)SDL_UnlockRWLock(rw);SDL_UnlockRWLock(rw);
    if(!shared){SDL_DestroyRWLock(rw);return EPROTO;}
    SDL_LockRWLockForWriting(rw);SDL_UnlockRWLock(rw);SDL_DestroyRWLock(rw);
    ps4java_gpu_trace("SDL-generic-reader-writer-lock",1,0);
    SDL_Mutex* m=SDL_CreateMutex();if(!m)return EIO;
    SDL_LockMutex(m);SDL_LockMutex(m);SDL_UnlockMutex(m);SDL_UnlockMutex(m);SDL_DestroyMutex(m);
    SDL_Semaphore* semaphore=SDL_CreateSemaphore(0);if(!semaphore)return EIO;
    SDL_Thread* t=SDL_CreateThread(thread_probe,"Ali-SDL-thread",semaphore);
    if(!t){SDL_DestroySemaphore(semaphore);return EIO;}
    if(!SDL_WaitSemaphoreTimeout(semaphore,2000))return ETIMEDOUT; // Do not free a live worker's semaphore.
    int status=0;SDL_WaitThread(t,&status);SDL_DestroySemaphore(semaphore);return status==263?0:EPROTO;
}
static void events(void){
    SDL_Event e;
    while(SDL_PollEvent(&e)){
        if(e.type==SDL_EVENT_KEY_DOWN||e.type==SDL_EVENT_KEY_UP)++result.key_events;
        else if(e.type==SDL_EVENT_TEXT_INPUT)++result.text_events;
        else if(e.type==SDL_EVENT_MOUSE_MOTION||e.type==SDL_EVENT_MOUSE_BUTTON_DOWN||e.type==SDL_EVENT_MOUSE_BUTTON_UP||e.type==SDL_EVENT_MOUSE_WHEEL)++result.mouse_events;
        else if(e.type>=SDL_EVENT_GAMEPAD_AXIS_MOTION&&e.type<=SDL_EVENT_GAMEPAD_SENSOR_UPDATE)++result.pad_events;
    }
}
#define VK_CALL(expr) do{VkResult rc=(expr);if(rc!=VK_SUCCESS){code=(int)rc;ps4java_gpu_trace(#expr,result.stage,code);goto cleanup;}}while(0)
static int present(void){
    int code=0,initialized=0,inflight=0;SDL_Window* window=NULL;
    VkInstance instance=VK_NULL_HANDLE;VkSurfaceKHR surface=VK_NULL_HANDLE;
    VkDevice device=VK_NULL_HANDLE;VkQueue queue=VK_NULL_HANDLE;VkSwapchainKHR swap=VK_NULL_HANDLE;
    VkCommandPool pool=VK_NULL_HANDLE;VkCommandBuffer commands=VK_NULL_HANDLE;
    VkRenderPass pass=VK_NULL_HANDLE;VkSemaphore acquire=VK_NULL_HANDLE,rendered=VK_NULL_HANDLE;VkFence fence=VK_NULL_HANDLE;
    VkImage images[8];VkImageView views[8]={0};VkFramebuffer frames[8]={0};uint32_t image_count=0;
    ps4java_gpu_video_reset();SDL_SetMainReady();result.stage=1;
    // Do not silently mask upstream table corruption or a broken allocator.
    void* zero=SDL_calloc(1,64);if(!zero)return ENOMEM;
    unsigned nonzero=0;for(unsigned n=0;n<64;n++)nonzero|=((unsigned char*)zero)[n];SDL_free(zero);
    ps4java_gpu_trace("SDL-calloc-zero-check",result.stage,nonzero?EPROTO:0);if(nonzero)return EPROTO;
    ps4java_gpu_trace("before-SDL-native-mutexattr-ABI",result.stage,0);
    SDL_Mutex *abi_mutex=SDL_CreateMutex();
    if(!abi_mutex){capture_sdl_error();ps4java_gpu_trace("after-SDL-native-mutexattr-ABI",result.stage,EIO);return EIO;}
    SDL_LockMutex(abi_mutex);int abi_recursive=SDL_TryLockMutex(abi_mutex);
    if(abi_recursive)SDL_UnlockMutex(abi_mutex);SDL_UnlockMutex(abi_mutex);SDL_DestroyMutex(abi_mutex);
    ps4java_gpu_trace("after-SDL-native-mutexattr-ABI",result.stage,abi_recursive?0:EPROTO);
    if(!abi_recursive){capture_sdl_error();return EPROTO;}
    ps4java_gpu_trace("before-SDL-environment-read",result.stage,0);
    const char *native_mode=getenv("ORBIS_EGL_MODE");
    const char *unsafe_mode=SDL_getenv_unsafe("ORBIS_EGL_MODE");
    const char *cached_mode=SDL_getenv("ORBIS_EGL_MODE");
    int env_mask=(native_mode&&!strcmp(native_mode,"1280x720")?1:0)
        |(unsafe_mode&&!strcmp(unsafe_mode,"1280x720")?2:0)
        |(cached_mode&&!strcmp(cached_mode,"1280x720")?4:0)|(cached_mode?8:0);
    ps4java_gpu_trace("SDL-environment-before-sync-mask",env_mask,0);
    if(!(env_mask&1)){capture_sdl_error();return EPROTO;}
    // SDL caches a snapshot. Plain setenv cannot promise to update it.
    // Copy actual native values through SDL's real setters, then verify both.
    const char *names[]={"ORBIS_EGL_MODE","ORBIS_WSI_NO_DEFER","ORBIS_DRM_TRACE","ORBIS_TRACE_SUBMITS","MESA_LOG"};
    for(unsigned n=0;n<sizeof(names)/sizeof(names[0]);n++){
        code=AliSDL_SyncProcessEnvironment(names[n]);
        ps4java_gpu_trace("SDL-environment-sync-entry",(int)n,code);
        if(code){capture_sdl_error();return code;}
    }
    const char* mode=SDL_getenv("ORBIS_EGL_MODE");
    if(!mode||strcmp(mode,"1280x720")){ps4java_gpu_trace("after-SDL-environment-read",result.stage,EPROTO);capture_sdl_error();return EPROTO;}
    ps4java_gpu_trace("after-SDL-environment-read",result.stage,0);
    SDL_SetLogOutputFunction(sdl_log,NULL);
    ps4java_gpu_trace("before-dedicated-SDL-log",result.stage,0);
    SDL_Log("AliLauncher native SDL initialization; dedicated log sink");
    ps4java_gpu_trace("after-dedicated-SDL-log",result.stage,sdl_log_calls?0:EPROTO);
    if(!sdl_log_calls){code=EPROTO;goto cleanup;}
    SDL_SetHint(SDL_HINT_VIDEO_DRIVER,"orbis");
    ps4java_gpu_trace("before-SDL-Init",result.stage,0);
    if(!SDL_Init(SDL_INIT_VIDEO|SDL_INIT_GAMEPAD)){code=EIO;capture_sdl_error();goto cleanup;}initialized=1;
    ps4java_gpu_trace("after-SDL-Init",result.stage,0);
    result.sdl_version=SDL_GetVersion();if(result.sdl_version!=SDL_VERSION){code=EPROTO;goto cleanup;}
    code=sdl_thread_check();ps4java_gpu_trace("SDL-native-thread-and-recursive-mutex",result.stage,code);if(code)goto cleanup;result.thread_ok=1;
    Uint32 user_event=SDL_RegisterEvents(1);SDL_Event test={0};test.type=user_event;test.user.code=263;
    if(!user_event||user_event==(Uint32)-1||!SDL_PushEvent(&test)){code=EIO;goto cleanup;}
    SDL_Event e;while(SDL_PollEvent(&e))if(e.type==user_event&&e.user.code==263)result.event_ok=1;
    if(!result.event_ok){code=EPROTO;goto cleanup;}
    result.stage=2;ps4java_gpu_trace("before-SDL-CreateWindow",result.stage,0);window=SDL_CreateWindow("AliLauncher by AliHashemYT - SDL3 / native Vulkan",1280,720,SDL_WINDOW_VULKAN);
    if(!window){code=EIO;capture_sdl_error();goto cleanup;}result.window_ok=1;
    if(!SDL_GetWindowSizeInPixels(window,&result.width,&result.height)||result.width!=1280||result.height!=720){code=EPROTO;goto cleanup;}
    SDL_StartTextInput(window);ps4java_gpu_trace("SDL-real-window-created",result.stage,0);
    Uint32 extension_count=0;const char*const* extensions=SDL_Vulkan_GetInstanceExtensions(&extension_count);
    if(!extensions||extension_count<2||extension_count>16||!SDL_Vulkan_GetVkGetInstanceProcAddr()){code=ENOTSUP;capture_sdl_error();goto cleanup;}
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="AliLauncher SDL3 direct Vulkan",.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app,.enabledExtensionCount=extension_count,.ppEnabledExtensionNames=extensions};
    ps4java_gpu_trace("before-SDL-Vulkan-instance-and-surface",result.stage,0);
    VK_CALL(vkCreateInstance(&ci,NULL,&instance));
    if(!SDL_Vulkan_CreateSurface(window,instance,NULL,&surface)){code=EIO;capture_sdl_error();goto cleanup;}
    uint32_t count=0;VK_CALL(vkEnumeratePhysicalDevices(instance,&count,NULL));if(!count||count>8){code=ENODEV;goto cleanup;}
    VkPhysicalDevice choices[8],physical=VK_NULL_HANDLE;VK_CALL(vkEnumeratePhysicalDevices(instance,&count,choices));
    for(uint32_t n=0;n<count;n++){VkPhysicalDeviceProperties p;vkGetPhysicalDeviceProperties(choices[n],&p);
        if(p.vendorID==0x1002&&p.deviceType==VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU&&strstr(p.deviceName,"Liverpool")){physical=choices[n];result.device_vendor=p.vendorID;break;}}
    if(!physical){code=ENODEV;goto cleanup;}
    uint32_t qcount=0,family=UINT32_MAX;vkGetPhysicalDeviceQueueFamilyProperties(physical,&qcount,NULL);if(!qcount||qcount>32){code=EPROTO;goto cleanup;}
    VkQueueFamilyProperties qp[32];vkGetPhysicalDeviceQueueFamilyProperties(physical,&qcount,qp);
    for(uint32_t n=0;n<qcount;n++){VkBool32 supported=VK_FALSE;VK_CALL(vkGetPhysicalDeviceSurfaceSupportKHR(physical,n,surface,&supported));if((qp[n].queueFlags&VK_QUEUE_GRAPHICS_BIT)&&supported){family=n;break;}}
    if(family==UINT32_MAX){code=ENOTSUP;goto cleanup;}
    float priority=1.0f;VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    const char* swap_extension=VK_KHR_SWAPCHAIN_EXTENSION_NAME;
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.enabledExtensionCount=1,.ppEnabledExtensionNames=&swap_extension};
    VK_CALL(vkCreateDevice(physical,&di,NULL,&device));vkGetDeviceQueue(device,family,0,&queue);
    VkSurfaceCapabilitiesKHR caps;VK_CALL(vkGetPhysicalDeviceSurfaceCapabilitiesKHR(physical,surface,&caps));
    VkExtent2D extent={1280,720};if(caps.currentExtent.width!=UINT32_MAX)extent=caps.currentExtent;
    if(extent.width!=1280||extent.height!=720||!(caps.supportedUsageFlags&VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT)){code=ENOTSUP;goto cleanup;}
    uint32_t nformats=0;VK_CALL(vkGetPhysicalDeviceSurfaceFormatsKHR(physical,surface,&nformats,NULL));if(!nformats||nformats>64){code=EPROTO;goto cleanup;}
    VkSurfaceFormatKHR formats[64];VK_CALL(vkGetPhysicalDeviceSurfaceFormatsKHR(physical,surface,&nformats,formats));
    VkSurfaceFormatKHR format=formats[0];for(uint32_t n=0;n<nformats;n++)if(formats[n].format==VK_FORMAT_R8G8B8A8_SRGB){format=formats[n];break;}
    if(format.format==VK_FORMAT_UNDEFINED)format.format=VK_FORMAT_R8G8B8A8_SRGB;
    uint32_t buffers=caps.minImageCount<2?2:caps.minImageCount;if(caps.maxImageCount&&buffers>caps.maxImageCount)buffers=caps.maxImageCount;
    VkCompositeAlphaFlagBitsKHR alpha=0;const VkCompositeAlphaFlagBitsKHR alphas[]={VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR,VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR,VK_COMPOSITE_ALPHA_PRE_MULTIPLIED_BIT_KHR,VK_COMPOSITE_ALPHA_POST_MULTIPLIED_BIT_KHR};
    for(unsigned n=0;n<4;n++)if(caps.supportedCompositeAlpha&alphas[n]){alpha=alphas[n];break;}if(!alpha){code=ENOTSUP;goto cleanup;}
    VkSwapchainCreateInfoKHR si={.sType=VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,.surface=surface,.minImageCount=buffers,.imageFormat=format.format,.imageColorSpace=format.colorSpace,
        .imageExtent=extent,.imageArrayLayers=1,.imageUsage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT,.imageSharingMode=VK_SHARING_MODE_EXCLUSIVE,.preTransform=caps.currentTransform,
        .compositeAlpha=alpha,.presentMode=VK_PRESENT_MODE_FIFO_KHR,.clipped=VK_TRUE};
    result.stage=3;ps4java_gpu_trace("before-native-swapchain",result.stage,0);VK_CALL(vkCreateSwapchainKHR(device,&si,NULL,&swap));VK_CALL(vkGetSwapchainImagesKHR(device,swap,&image_count,NULL));
    if(image_count<2||image_count>8){code=EPROTO;goto cleanup;}VK_CALL(vkGetSwapchainImagesKHR(device,swap,&image_count,images));
    VkAttachmentDescription attachment={.format=format.format,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,.finalLayout=VK_IMAGE_LAYOUT_PRESENT_SRC_KHR};
    VkAttachmentReference reference={0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};VkSubpassDescription subpass={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&reference};
    VkSubpassDependency dependency={.srcSubpass=VK_SUBPASS_EXTERNAL,.dstSubpass=0,.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,.dstStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,.dstAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT};
    VkRenderPassCreateInfo rp={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,.pAttachments=&attachment,.subpassCount=1,.pSubpasses=&subpass,.dependencyCount=1,.pDependencies=&dependency};VK_CALL(vkCreateRenderPass(device,&rp,NULL,&pass));
    for(uint32_t n=0;n<image_count;n++){
        VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=images[n],.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=format.format,
            .subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};VK_CALL(vkCreateImageView(device,&vi,NULL,&views[n]));
        VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=pass,.attachmentCount=1,.pAttachments=&views[n],.width=1280,.height=720,.layers=1};VK_CALL(vkCreateFramebuffer(device,&fi,NULL,&frames[n]));
    }
    VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,.queueFamilyIndex=family};VK_CALL(vkCreateCommandPool(device,&pi,NULL,&pool));
    VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};VK_CALL(vkAllocateCommandBuffers(device,&ca,&commands));
    VkSemaphoreCreateInfo se={.sType=VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};VK_CALL(vkCreateSemaphore(device,&se,NULL,&acquire));VK_CALL(vkCreateSemaphore(device,&se,NULL,&rendered));
    VkFenceCreateInfo fe={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VK_CALL(vkCreateFence(device,&fe,NULL,&fence));
    uint64_t began=sceKernelGetProcessTime();result.stage=4;ps4java_gpu_trace("before-native-present-loop",result.stage,0);
    do{
        events();uint32_t index=0;VK_CALL(vkAcquireNextImageKHR(device,swap,UINT64_C(2000000000),acquire,VK_NULL_HANDLE,&index));if(index>=image_count){code=EPROTO;goto cleanup;}
        VK_CALL(vkResetCommandBuffer(commands,0));VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};VK_CALL(vkBeginCommandBuffer(commands,&begin));
        unsigned phase=(unsigned)((sceKernelGetProcessTime()-began)/2000000)%4;
        VkClearValue clear={.color={{phase==0?0.8f:0.03f,phase==1?0.8f:0.05f,phase==2?0.8f:0.1f,1}}};
        VkRenderPassBeginInfo bi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=pass,.framebuffer=frames[index],.renderArea={{0,0},{1280,720}},.clearValueCount=1,.pClearValues=&clear};
        vkCmdBeginRenderPass(commands,&bi,VK_SUBPASS_CONTENTS_INLINE);
        VkClearAttachment ac={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.colorAttachment=0,.clearValue={.color={{0.0f,0.8f,0.5f,1.0f}}}};
        VkClearRect rect={.rect={{80+(int)phase*220,240},{200,240}},.baseArrayLayer=0,.layerCount=1};vkCmdClearAttachments(commands,1,&ac,1,&rect);
        float mx=0,my=0;SDL_GetMouseState(&mx,&my);if(mx>=0&&mx<1280&&my>=0&&my<720){
            ac.clearValue.color=(VkClearColorValue){{1,1,1,1}};rect.rect=(VkRect2D){{(int)mx,(int)my},{8,8}};
            if(rect.rect.offset.x>1272)rect.rect.offset.x=1272;if(rect.rect.offset.y>712)rect.rect.offset.y=712;
            vkCmdClearAttachments(commands,1,&ac,1,&rect);
        }
        vkCmdEndRenderPass(commands);VK_CALL(vkEndCommandBuffer(commands));
        VkPipelineStageFlags wait=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;
        VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.waitSemaphoreCount=1,.pWaitSemaphores=&acquire,.pWaitDstStageMask=&wait,.commandBufferCount=1,.pCommandBuffers=&commands,.signalSemaphoreCount=1,.pSignalSemaphores=&rendered};
        VK_CALL(vkQueueSubmit(queue,1,&submit,fence));inflight=1;VK_CALL(vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_C(2000000000)));inflight=0;
        VkPresentInfoKHR present={.sType=VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,.waitSemaphoreCount=1,.pWaitSemaphores=&rendered,.swapchainCount=1,.pSwapchains=&swap,.pImageIndices=&index};
        VK_CALL(vkQueuePresentKHR(queue,&present));++result.presented;code=ps4java_gpu_video_wait((unsigned)result.presented);if(code)goto cleanup;
        VK_CALL(vkResetFences(device,1,&fence));
    }while(sceKernelGetProcessTime()-began<UINT64_C(12000000));
    int ng=0;SDL_JoystickID* gamepads=SDL_GetGamepads(&ng);result.gamepads=ng;
    if(gamepads&&ng){result.gamepad_type=SDL_GetGamepadTypeForID(gamepads[0]);SDL_Gamepad* g=SDL_OpenGamepad(gamepads[0]);if(g){result.gamepad_vendor=SDL_GetGamepadVendor(g);result.gamepad_product=SDL_GetGamepadProduct(g);SDL_CloseGamepad(g);}}SDL_free(gamepads);
    result.stage=5;VK_CALL(vkDeviceWaitIdle(device));
cleanup:
    if(code)ps4java_gpu_trace("SDL-Vulkan-probe-failed",result.stage,code);
    // Never free memory still owned by uncompleted GPU work after a timeout.
    if(inflight)return code?code:EBUSY;
    if(device){if(fence)vkDestroyFence(device,fence,NULL);if(rendered)vkDestroySemaphore(device,rendered,NULL);if(acquire)vkDestroySemaphore(device,acquire,NULL);
        if(pool)vkDestroyCommandPool(device,pool,NULL);for(unsigned n=0;n<8;n++){if(frames[n])vkDestroyFramebuffer(device,frames[n],NULL);if(views[n])vkDestroyImageView(device,views[n],NULL);}
        if(pass)vkDestroyRenderPass(device,pass,NULL);if(swap)vkDestroySwapchainKHR(device,swap,NULL);vkDestroyDevice(device,NULL);}
    if(surface)SDL_Vulkan_DestroySurface(instance,surface,NULL);if(instance)vkDestroyInstance(instance,NULL);
    if(window){SDL_StopTextInput(window);SDL_DestroyWindow(window);}if(initialized)SDL_Quit();
    ps4java_gpu_video_stats(&result.video);result.cleanup=1;return code;
}
static void* worker(void* ignored){
    (void)ignored;pthread_attr_t attr;void* base=NULL;size_t bytes=0;
    int c=pthread_attr_init(&attr);if(!c){c=pthread_attr_get_np(pthread_self(),&attr);if(!c)c=pthread_attr_getstack(&attr,&base,&bytes);pthread_attr_destroy(&attr);}
    result.stack_bytes=bytes;ps4java_gpu_trace("worker-stack",0,c);
    if(!c)ali_sdl_fault_stack_configure(stack_fd,(uintptr_t)base,bytes);
    if(c||bytes<8*1024*1024)result.code=c?c:EOVERFLOW;else result.code=present();
    result.elapsed=sceKernelGetProcessTime()-start;atomic_store_explicit(&done,1,memory_order_release);return NULL;
}
static void summary(void){
    char path[280];snprintf(path,sizeof(path),"%s-summary.json",prefix);FILE* f=fopen(path,"wb");if(!f)return;
    Ps4JavaGpuVideoStats* v=&result.video;
    fprintf(f,"{\"schema\":1,\"appVersion\":\"0.11\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"code\":%d,\"stage\":%d,\"sdlVersion\":%d,\"threadCheck\":%d,\"eventCheck\":%d,\"windowCreated\":%d,\"width\":%d,\"height\":%d,\"vendor\":%d,\"presented\":%d,\"cleanup\":%d,\"elapsedUs\":%llu,\"stackBytes\":%llu,\"input\":{\"key\":%d,\"text\":%d,\"mouse\":%d,\"gamepad\":%d,\"gamepads\":%d,\"type\":%d,\"vendor\":%d,\"product\":%d},\"video\":{\"opened\":%d,\"closed\":%d,\"registered\":%d,\"registrationFailures\":%d,\"width\":%d,\"height\":%d,\"pitch\":%d,\"buffers\":%d,\"submitted\":%d,\"acknowledged\":%d,\"pending\":%d,\"errors\":%d,\"lastCode\":%d,\"lastSubmitted\":%lld,\"lastAcknowledged\":%lld},\"java25Executed\":false,\"minecraftExecuted\":false,\"zinkLinked\":false}\n",
        ALI_SDL_BUILD_ID,(unsigned long long)run,result.code,result.stage,result.sdl_version,result.thread_ok,result.event_ok,result.window_ok,result.width,result.height,result.device_vendor,result.presented,result.cleanup,
        (unsigned long long)result.elapsed,(unsigned long long)result.stack_bytes,result.key_events,result.text_events,result.mouse_events,result.pad_events,result.gamepads,result.gamepad_type,result.gamepad_vendor,result.gamepad_product,
        v->opened,v->closed,v->registered,v->registration_failures,v->width,v->height,v->pitch,v->buffers,v->submitted,v->acknowledged,v->last_pending,v->errors,v->last_code,(long long)v->last_submitted,(long long)v->last_acknowledged);
    fflush(f);fsync(fileno(f));fclose(f);
    if(result.error[0]){snprintf(path,sizeof(path),"%s-error.log",prefix);f=fopen(path,"wb");if(f){fprintf(f,"SDL_ERROR %.500s\n",result.error);fclose(f);}}
}
static void finish(void){ps4java_gpu_trace("shell-exit-request",0,0);int c=sceSystemServiceLoadExec("exit",NULL);ps4java_gpu_trace("shell-exit-returned",0,c);for(;;)sceKernelUsleep(100000);}
int main(void){
    start=sceKernelGetProcessTime();run=sceKernelGetProcessTimeCounter();mkdir("/data/ps4java",0700);mkdir("/data/ps4java/port263",0700);
    snprintf(prefix,sizeof(prefix),"/data/ps4java/port263/sdl-%llu",(unsigned long long)run);char path[280];
    snprintf(path,sizeof(path),"%s-trace.jsonl",prefix);trace=fopen(path,"wb");if(!trace)return 1;
    fprintf(trace,"{\"buildId\":\"%s\",\"runId\":\"%llu\",\"appVersion\":\"0.11\"}\n",ALI_SDL_BUILD_ID,(unsigned long long)run);fflush(trace);
    int c=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE);ps4java_gpu_trace("shell-service",0,c);if(c)return 1;
    snprintf(path,sizeof(path),"%s-driver.log",prefix);driver=fopen(path,"wb");
    snprintf(path,sizeof(path),"%s-fault.json",prefix);int fd=open(path,O_WRONLY|O_CREAT|O_TRUNC,0600);
    snprintf(path,sizeof(path),"%s-stack.jsonl",prefix);stack_fd=open(path,O_WRONLY|O_CREAT|O_TRUNC,0600);
    c=fd<0||stack_fd<0?EIO:ps4java_gpu_fault_install(fd,(uintptr_t)&main,ALI_SDL_BUILD_ID,run);ps4java_gpu_trace("native-fault-observer",0,c);if(c)finish();
    const char *env_names[]={"ORBIS_EGL_MODE","ORBIS_WSI_NO_DEFER","ORBIS_DRM_TRACE","ORBIS_TRACE_SUBMITS","MESA_LOG"};
    const char *env_values[]={"1280x720","1","0","0","null"};
    for(unsigned n=0;n<sizeof(env_names)/sizeof(env_names[0]);n++){
        errno=0;c=setenv(env_names[n],env_values[n],1);if(c)c=errno?errno:EIO;
        const char *actual=c?NULL:getenv(env_names[n]);
        if(!c&&(!actual||strcmp(actual,env_values[n])))c=EPROTO;
        ps4java_gpu_trace("native-environment-set-readback",(int)n,c);
        if(c){result.code=c;summary();finish();}
    }
    c=ps4java_gpu_submission_resolve();ps4java_gpu_trace("GNM-entrypoints",0,c);if(c){result.code=c;summary();finish();}
    pthread_attr_t attr;c=pthread_attr_init(&attr);int attr_ready=!c;pthread_t t;
    if(!c)c=pthread_attr_setstacksize(&attr,8*1024*1024);if(!c)c=pthread_create(&t,&attr,worker,NULL);if(attr_ready)pthread_attr_destroy(&attr);
    ps4java_gpu_trace("worker-create",0,c);if(c){result.code=c;summary();finish();}
    for(int n=0;n<600&&!atomic_load_explicit(&done,memory_order_acquire);n++)sceKernelUsleep(100000);
    if(!atomic_load_explicit(&done,memory_order_acquire)){ps4java_gpu_trace("bounded-SDL-test-timeout",0,ETIMEDOUT);finish();}
    c=pthread_join(t,NULL);ps4java_gpu_trace("worker-join",0,c);if(c&&!result.code)result.code=c;
    summary();finish();return 0;
}
