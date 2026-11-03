/* AliLauncher by AliHashemYT. Injected ABI/forwarding checks, not a GPU test. */
#include "window_boundaries.c"
#include <assert.h>
#include <stdio.h>
static int checks,stage,side,returned;
#define C(x) do{assert(x);++checks;}while(0)
static SDL_Window* const W=(SDL_Window*)(uintptr_t)0x11;
static VkInstance const I=(VkInstance)(uintptr_t)0x22;
static VkDevice const D=(VkDevice)(uintptr_t)0x33;
static VkPhysicalDevice const P=(VkPhysicalDevice)(uintptr_t)0x44;
static VkSurfaceKHR const S=(VkSurfaceKHR)(uintptr_t)0x55;
static VkAllocationCallbacks callbacks;
void ali242_boundary(int s,int r,int v){C(s==stage);C(r==side++);C(v==(r?returned:0));}
static void begin(int s,int r){stage=s;side=0;returned=r;}
static void end(void){C(side==2);}
bool __real_SDL_SetWindowMinimumSize(SDL_Window*w,int x,int y){C(w==W&&x==27&&y==39);return false;}
const char* __real_SDL_GetCurrentVideoDriver(void){return "fixture";}
bool __real_SDL_GetWindowPosition(SDL_Window*w,int*x,int*y){C(w==W&&x&&y);*x=101;*y=202;return false;}
bool __real_SDL_GetWindowSizeInPixels(SDL_Window*w,int*x,int*y){C(w==W&&x&&y);*x=1280;*y=720;return true;}
bool __real_SDL_Vulkan_CreateSurface(SDL_Window*w,VkInstance i,const VkAllocationCallbacks*a,VkSurfaceKHR*s){C(w==W&&i==I&&a==&callbacks&&s);*s=S;return true;}
bool __real_SDL_SyncWindow(SDL_Window*w){C(w==W);return false;}
bool __real_SDL_ShowWindow(SDL_Window*w){C(w==W);return true;}
bool __real_SDL_SetWindowPosition(SDL_Window*w,int x,int y){C(w==W&&x==-31&&y==47);return false;}
VkResult __real_wsi_GetPhysicalDeviceSurfaceSupportKHR(VkPhysicalDevice p,uint32_t q,VkSurfaceKHR s,VkBool32*b){C(p==P&&q==7&&s==S&&b);*b=VK_FALSE;return VK_ERROR_SURFACE_LOST_KHR;}
VkResult __real_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR(VkPhysicalDevice p,VkSurfaceKHR s,VkSurfaceCapabilitiesKHR*c){C(p==P&&s==S&&c);c->minImageCount=17;return VK_ERROR_SURFACE_LOST_KHR;}
VkResult __real_wsi_GetPhysicalDeviceSurfaceFormatsKHR(VkPhysicalDevice p,VkSurfaceKHR s,uint32_t*n,VkSurfaceFormatKHR*f){C(p==P&&s==S&&n&&f&&*n==3);*n=1;f->format=VK_FORMAT_R8G8B8A8_UNORM;return VK_INCOMPLETE;}
VkResult __real_wsi_GetPhysicalDeviceSurfacePresentModesKHR(VkPhysicalDevice p,VkSurfaceKHR s,uint32_t*n,VkPresentModeKHR*m){C(p==P&&s==S&&n&&m&&*n==3);*n=1;*m=VK_PRESENT_MODE_FIFO_KHR;return VK_INCOMPLETE;}
VkResult __real_wsi_GetPhysicalDeviceSurfaceCapabilities2KHR(VkPhysicalDevice p,const VkPhysicalDeviceSurfaceInfo2KHR*i,VkSurfaceCapabilities2KHR*c){C(p==P&&i&&i->surface==S&&c);c->surfaceCapabilities.minImageCount=19;return VK_ERROR_OUT_OF_DATE_KHR;}
VkResult __real_wsi_CreateSwapchainKHR(VkDevice d,const VkSwapchainCreateInfoKHR*i,const VkAllocationCallbacks*a,VkSwapchainKHR*s){C(d==D&&i&&i->surface==S&&a==&callbacks&&s);*s=(VkSwapchainKHR)(uintptr_t)0x66;return VK_ERROR_INITIALIZATION_FAILED;}
int main(void){
    int x=0,y=0;VkSurfaceKHR surface=VK_NULL_HANDLE;VkBool32 support=VK_TRUE;VkSurfaceCapabilitiesKHR cap={0};uint32_t count=3;VkSurfaceFormatKHR format={0};VkPresentModeKHR mode;
    begin(10,0);C(!__wrap_SDL_SetWindowMinimumSize(W,27,39));end();
    begin(11,1);C(__wrap_SDL_GetCurrentVideoDriver()!=NULL);end();
    begin(12,0);C(!__wrap_SDL_GetWindowPosition(W,&x,&y)&&x==101&&y==202);end();
    begin(13,1);C(__wrap_SDL_GetWindowSizeInPixels(W,&x,&y)&&x==1280&&y==720);end();
    begin(14,1);C(__wrap_SDL_Vulkan_CreateSurface(W,I,&callbacks,&surface)&&surface==S);end();
    begin(15,0);C(!__wrap_SDL_SyncWindow(W));end();
    begin(16,1);C(__wrap_SDL_ShowWindow(W));end();
    begin(17,0);C(!__wrap_SDL_SetWindowPosition(W,-31,47));end();
    begin(18,VK_ERROR_SURFACE_LOST_KHR);C(__wrap_wsi_GetPhysicalDeviceSurfaceSupportKHR(P,7,S,&support)==VK_ERROR_SURFACE_LOST_KHR&&support==VK_FALSE);end();
    begin(19,VK_ERROR_SURFACE_LOST_KHR);C(__wrap_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR(P,S,&cap)==VK_ERROR_SURFACE_LOST_KHR&&cap.minImageCount==17);end();
    begin(20,VK_INCOMPLETE);C(__wrap_wsi_GetPhysicalDeviceSurfaceFormatsKHR(P,S,&count,&format)==VK_INCOMPLETE&&count==1&&format.format==VK_FORMAT_R8G8B8A8_UNORM);end();
    count=3;begin(21,VK_INCOMPLETE);C(__wrap_wsi_GetPhysicalDeviceSurfacePresentModesKHR(P,S,&count,&mode)==VK_INCOMPLETE&&count==1&&mode==VK_PRESENT_MODE_FIFO_KHR);end();
    VkPhysicalDeviceSurfaceInfo2KHR info={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SURFACE_INFO_2_KHR,.surface=S};VkSurfaceCapabilities2KHR caps={.sType=VK_STRUCTURE_TYPE_SURFACE_CAPABILITIES_2_KHR};
    begin(22,VK_ERROR_OUT_OF_DATE_KHR);C(__wrap_wsi_GetPhysicalDeviceSurfaceCapabilities2KHR(P,&info,&caps)==VK_ERROR_OUT_OF_DATE_KHR&&caps.surfaceCapabilities.minImageCount==19);end();
    VkSwapchainCreateInfoKHR create={.sType=VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,.surface=S};VkSwapchainKHR swap=VK_NULL_HANDLE;
    begin(23,VK_ERROR_INITIALIZATION_FAILED);C(__wrap_wsi_CreateSwapchainKHR(D,&create,&callbacks,&swap)==VK_ERROR_INITIALIZATION_FAILED&&swap==(VkSwapchainKHR)(uintptr_t)0x66);end();
    printf("WINDOW244_REFERENCE_PASSED checks=%d typedWrappers=14 boundaryInjected=true\n",checks);return 0;
}
