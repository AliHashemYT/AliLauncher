/* AliLauncher — created and maintained by AliHashemYT.
 * Typed observations only: real SDL/WSI calls, arguments and results unchanged.
 */
#include <SDL3/SDL.h>
#include <SDL3/SDL_vulkan.h>
#include <vulkan/vulkan.h>
extern void ali242_boundary(int,int,int);

#define FORWARD_BOOL(name,stage,decl,args) \
 extern bool __real_##name decl; \
 bool __wrap_##name decl {ali242_boundary(stage,0,0);bool r=__real_##name args;ali242_boundary(stage,1,r?1:0);return r;}
FORWARD_BOOL(SDL_SetWindowMinimumSize,10,(SDL_Window*w,int x,int y),(w,x,y))
extern const char* __real_SDL_GetCurrentVideoDriver(void);
const char* __wrap_SDL_GetCurrentVideoDriver(void){ali242_boundary(11,0,0);const char*r=__real_SDL_GetCurrentVideoDriver();ali242_boundary(11,1,r?1:0);return r;}
FORWARD_BOOL(SDL_GetWindowPosition,12,(SDL_Window*w,int*x,int*y),(w,x,y))
FORWARD_BOOL(SDL_GetWindowSizeInPixels,13,(SDL_Window*w,int*x,int*y),(w,x,y))
FORWARD_BOOL(SDL_Vulkan_CreateSurface,14,(SDL_Window*w,VkInstance i,const VkAllocationCallbacks*a,VkSurfaceKHR*s),(w,i,a,s))
FORWARD_BOOL(SDL_SyncWindow,15,(SDL_Window*w),(w))
FORWARD_BOOL(SDL_ShowWindow,16,(SDL_Window*w),(w))
FORWARD_BOOL(SDL_SetWindowPosition,17,(SDL_Window*w,int x,int y),(w,x,y))

#define FORWARD_VK(name,stage,decl,args) \
 extern VkResult __real_##name decl; \
 VkResult __wrap_##name decl {ali242_boundary(stage,0,0);VkResult r=__real_##name args;ali242_boundary(stage,1,(int)r);return r;}
FORWARD_VK(wsi_GetPhysicalDeviceSurfaceSupportKHR,18,(VkPhysicalDevice p,uint32_t q,VkSurfaceKHR s,VkBool32*b),(p,q,s,b))
FORWARD_VK(wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR,19,(VkPhysicalDevice p,VkSurfaceKHR s,VkSurfaceCapabilitiesKHR*c),(p,s,c))
FORWARD_VK(wsi_GetPhysicalDeviceSurfaceFormatsKHR,20,(VkPhysicalDevice p,VkSurfaceKHR s,uint32_t*n,VkSurfaceFormatKHR*f),(p,s,n,f))
FORWARD_VK(wsi_GetPhysicalDeviceSurfacePresentModesKHR,21,(VkPhysicalDevice p,VkSurfaceKHR s,uint32_t*n,VkPresentModeKHR*m),(p,s,n,m))
FORWARD_VK(wsi_GetPhysicalDeviceSurfaceCapabilities2KHR,22,(VkPhysicalDevice p,const VkPhysicalDeviceSurfaceInfo2KHR*i,VkSurfaceCapabilities2KHR*c),(p,i,c))
FORWARD_VK(wsi_CreateSwapchainKHR,23,(VkDevice d,const VkSwapchainCreateInfoKHR*i,const VkAllocationCallbacks*a,VkSwapchainKHR*s),(d,i,a,s))
