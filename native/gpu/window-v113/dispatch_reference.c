#include <vulkan/vulkan.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
struct dri_context;struct dri_drawable;
static int failure,traces,calls,checks;
#define CHECK(x) do {++checks;if(!(x))abort();}while(0)
#define HANDLE(t,n) ((t)(uintptr_t)(n))
static VkHeadlessSurfaceCreateInfoEXT head={.sType=VK_STRUCTURE_TYPE_HEADLESS_SURFACE_CREATE_INFO_EXT};
static VkSwapchainCreateInfoKHR swap={.sType=VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR};
static VkAllocationCallbacks allocator;
static VkSurfaceKHR surface;static VkSwapchainKHR chain;static VkBool32 support;
static uint32_t count;static VkPresentModeKHR mode;static VkSurfaceCapabilitiesKHR caps;static VkImage image;
void ps4java_gpu_trace(const char* name,int stage,int code){
    CHECK(stage==0);CHECK(strncmp(name,traces%2?"dispatch-after-":"dispatch-before-",traces%2?15:16)==0);
    CHECK(code==(traces%2?(calls%7==1?(failure?1:0):failure):0));++traces;
}
bool __real_driBindContext(struct dri_context* c,struct dri_drawable* d,struct dri_drawable* r){
    CHECK(c==HANDLE(struct dri_context*,1)&&d==HANDLE(struct dri_drawable*,2)&&r==HANDLE(struct dri_drawable*,3));++calls;return !failure;
}
VkResult __real_wsi_CreateHeadlessSurfaceEXT(VkInstance i,const VkHeadlessSurfaceCreateInfoEXT* c,const VkAllocationCallbacks* a,VkSurfaceKHR* s){
    CHECK(i==HANDLE(VkInstance,4)&&c==&head&&a==&allocator&&s==&surface);++calls;*s=HANDLE(VkSurfaceKHR,41);return failure;
}
VkResult __real_wsi_GetPhysicalDeviceSurfaceSupportKHR(VkPhysicalDevice p,uint32_t q,VkSurfaceKHR s,VkBool32* b){
    CHECK(p==HANDLE(VkPhysicalDevice,5)&&q==9&&s==surface&&b==&support);++calls;*b=VK_TRUE;return failure;
}
VkResult __real_wsi_GetPhysicalDeviceSurfacePresentModesKHR(VkPhysicalDevice p,VkSurfaceKHR s,uint32_t* n,VkPresentModeKHR* m){
    CHECK(p==HANDLE(VkPhysicalDevice,5)&&s==surface&&n==&count&&m==&mode);++calls;*n=1;*m=VK_PRESENT_MODE_FIFO_KHR;return failure;
}
VkResult __real_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR(VkPhysicalDevice p,VkSurfaceKHR s,VkSurfaceCapabilitiesKHR* c){
    CHECK(p==HANDLE(VkPhysicalDevice,5)&&s==surface&&c==&caps);++calls;c->minImageCount=3;return failure;
}
VkResult __real_wsi_CreateSwapchainKHR(VkDevice d,const VkSwapchainCreateInfoKHR* c,const VkAllocationCallbacks* a,VkSwapchainKHR* s){
    CHECK(d==HANDLE(VkDevice,6)&&c==&swap&&a==&allocator&&s==&chain);++calls;*s=HANDLE(VkSwapchainKHR,61);return failure;
}
VkResult __real_wsi_GetSwapchainImagesKHR(VkDevice d,VkSwapchainKHR s,uint32_t* n,VkImage* i){
    CHECK(d==HANDLE(VkDevice,6)&&s==chain&&n==&count&&i==&image);++calls;*n=1;*i=HANDLE(VkImage,71);return failure;
}
bool __wrap_driBindContext(struct dri_context*,struct dri_drawable*,struct dri_drawable*);
VkResult __wrap_wsi_CreateHeadlessSurfaceEXT(VkInstance,const VkHeadlessSurfaceCreateInfoEXT*,const VkAllocationCallbacks*,VkSurfaceKHR*);
VkResult __wrap_wsi_GetPhysicalDeviceSurfaceSupportKHR(VkPhysicalDevice,uint32_t,VkSurfaceKHR,VkBool32*);
VkResult __wrap_wsi_GetPhysicalDeviceSurfacePresentModesKHR(VkPhysicalDevice,VkSurfaceKHR,uint32_t*,VkPresentModeKHR*);
VkResult __wrap_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR(VkPhysicalDevice,VkSurfaceKHR,VkSurfaceCapabilitiesKHR*);
VkResult __wrap_wsi_CreateSwapchainKHR(VkDevice,const VkSwapchainCreateInfoKHR*,const VkAllocationCallbacks*,VkSwapchainKHR*);
VkResult __wrap_wsi_GetSwapchainImagesKHR(VkDevice,VkSwapchainKHR,uint32_t*,VkImage*);
int main(void){
    for(int scenario=0;scenario<2;++scenario){failure=scenario?VK_ERROR_EXTENSION_NOT_PRESENT:0;
        CHECK(__wrap_driBindContext(HANDLE(struct dri_context*,1),HANDLE(struct dri_drawable*,2),HANDLE(struct dri_drawable*,3))==!failure);
        CHECK(__wrap_wsi_CreateHeadlessSurfaceEXT(HANDLE(VkInstance,4),&head,&allocator,&surface)==failure);CHECK(surface==HANDLE(VkSurfaceKHR,41));
        CHECK(__wrap_wsi_GetPhysicalDeviceSurfaceSupportKHR(HANDLE(VkPhysicalDevice,5),9,surface,&support)==failure);CHECK(support==VK_TRUE);
        CHECK(__wrap_wsi_GetPhysicalDeviceSurfacePresentModesKHR(HANDLE(VkPhysicalDevice,5),surface,&count,&mode)==failure);CHECK(count==1&&mode==VK_PRESENT_MODE_FIFO_KHR);
        CHECK(__wrap_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR(HANDLE(VkPhysicalDevice,5),surface,&caps)==failure);CHECK(caps.minImageCount==3);
        CHECK(__wrap_wsi_CreateSwapchainKHR(HANDLE(VkDevice,6),&swap,&allocator,&chain)==failure);CHECK(chain==HANDLE(VkSwapchainKHR,61));
        CHECK(__wrap_wsi_GetSwapchainImagesKHR(HANDLE(VkDevice,6),chain,&count,&image)==failure);CHECK(count==1&&image==HANDLE(VkImage,71));
    }
    CHECK(calls==14&&traces==28);
    printf("{\"status\":\"passed_actual_dispatch_forwarding_reference\",\"checks\":%d,\"calls\":%d,\"traces\":%d,\"consoleTested\":false}\n",checks,calls,traces);return 0;
}
