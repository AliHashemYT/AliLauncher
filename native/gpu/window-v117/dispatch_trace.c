/* Observe the actual native WSI dispatch path, preserving arguments/results. */
#include <stdbool.h>
#include <vulkan/vulkan.h>
extern void ps4java_gpu_trace(const char*,int,int);
extern int ps4java_gpu_wsi_preflight(VkDevice,const VkSwapchainCreateInfoKHR*,const VkAllocationCallbacks*);
struct dri_context;struct dri_drawable;
extern bool __real_driBindContext(struct dri_context*,struct dri_drawable*,struct dri_drawable*);
bool __wrap_driBindContext(struct dri_context* c,struct dri_drawable* d,struct dri_drawable* r){
    ps4java_gpu_trace("dispatch-before-driBindContext",0,0);
    bool result=__real_driBindContext(c,d,r);
    ps4java_gpu_trace("dispatch-after-driBindContext",0,result?0:1);return result;
}
extern VkResult __real_wsi_CreateHeadlessSurfaceEXT(VkInstance,const VkHeadlessSurfaceCreateInfoEXT*,const VkAllocationCallbacks*,VkSurfaceKHR*);
VkResult __wrap_wsi_CreateHeadlessSurfaceEXT(VkInstance i,const VkHeadlessSurfaceCreateInfoEXT* c,const VkAllocationCallbacks* a,VkSurfaceKHR* s){
    ps4java_gpu_trace("dispatch-before-CreateHeadlessSurfaceEXT",0,0);
    VkResult result=__real_wsi_CreateHeadlessSurfaceEXT(i,c,a,s);
    ps4java_gpu_trace("dispatch-after-CreateHeadlessSurfaceEXT",0,result);return result;
}
extern VkResult __real_wsi_GetPhysicalDeviceSurfaceSupportKHR(VkPhysicalDevice,uint32_t,VkSurfaceKHR,VkBool32*);
VkResult __wrap_wsi_GetPhysicalDeviceSurfaceSupportKHR(VkPhysicalDevice p,uint32_t q,VkSurfaceKHR s,VkBool32* b){
    ps4java_gpu_trace("dispatch-before-SurfaceSupportKHR",0,0);
    VkResult result=__real_wsi_GetPhysicalDeviceSurfaceSupportKHR(p,q,s,b);
    ps4java_gpu_trace("dispatch-after-SurfaceSupportKHR",0,result);return result;
}
extern VkResult __real_wsi_GetPhysicalDeviceSurfacePresentModesKHR(VkPhysicalDevice,VkSurfaceKHR,uint32_t*,VkPresentModeKHR*);
VkResult __wrap_wsi_GetPhysicalDeviceSurfacePresentModesKHR(VkPhysicalDevice p,VkSurfaceKHR s,uint32_t* n,VkPresentModeKHR* m){
    ps4java_gpu_trace("dispatch-before-SurfacePresentModesKHR",0,0);
    VkResult result=__real_wsi_GetPhysicalDeviceSurfacePresentModesKHR(p,s,n,m);
    ps4java_gpu_trace("dispatch-after-SurfacePresentModesKHR",0,result);return result;
}
extern VkResult __real_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR(VkPhysicalDevice,VkSurfaceKHR,VkSurfaceCapabilitiesKHR*);
VkResult __wrap_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR(VkPhysicalDevice p,VkSurfaceKHR s,VkSurfaceCapabilitiesKHR* c){
    ps4java_gpu_trace("dispatch-before-SurfaceCapabilitiesKHR",0,0);
    VkResult result=__real_wsi_GetPhysicalDeviceSurfaceCapabilitiesKHR(p,s,c);
    ps4java_gpu_trace("dispatch-after-SurfaceCapabilitiesKHR",0,result);return result;
}
extern VkResult __real_wsi_CreateSwapchainKHR(VkDevice,const VkSwapchainCreateInfoKHR*,const VkAllocationCallbacks*,VkSwapchainKHR*);
VkResult __wrap_wsi_CreateSwapchainKHR(VkDevice d,const VkSwapchainCreateInfoKHR* c,const VkAllocationCallbacks* a,VkSwapchainKHR* s){
    ps4java_gpu_trace("dispatch-before-CreateSwapchainKHR",0,0);
    int guard=ps4java_gpu_wsi_preflight(d,c,a);
    if(guard){ps4java_gpu_trace("dispatch-wsi-preflight-rejected",0,guard);return VK_ERROR_INITIALIZATION_FAILED;}
    VkResult result=__real_wsi_CreateSwapchainKHR(d,c,a,s);
    ps4java_gpu_trace("dispatch-after-CreateSwapchainKHR",0,result);return result;
}
struct wsi_device;struct wsi_swapchain;struct wsi_base_image_params;struct wsi_image_info;struct wsi_image;
extern VkResult __real_wsi_swapchain_init(const struct wsi_device*,struct wsi_swapchain*,VkDevice,const VkSwapchainCreateInfoKHR*,const struct wsi_base_image_params*,const VkAllocationCallbacks*);
VkResult __wrap_wsi_swapchain_init(const struct wsi_device* w,struct wsi_swapchain* s,VkDevice d,const VkSwapchainCreateInfoKHR* c,const struct wsi_base_image_params* i,const VkAllocationCallbacks* a){
    ps4java_gpu_trace("dispatch-before-wsi_swapchain_init",0,0);
    VkResult result=__real_wsi_swapchain_init(w,s,d,c,i,a);
    ps4java_gpu_trace("dispatch-after-wsi_swapchain_init",0,result);return result;
}
extern VkResult __real_wsi_create_image(const struct wsi_swapchain*,const struct wsi_image_info*,struct wsi_image*);
VkResult __wrap_wsi_create_image(const struct wsi_swapchain* s,const struct wsi_image_info* i,struct wsi_image* o){
    ps4java_gpu_trace("dispatch-before-wsi_create_image",0,0);
    VkResult result=__real_wsi_create_image(s,i,o);
    ps4java_gpu_trace("dispatch-after-wsi_create_image",0,result);return result;
}
extern VkResult __real_wsi_GetSwapchainImagesKHR(VkDevice,VkSwapchainKHR,uint32_t*,VkImage*);
VkResult __wrap_wsi_GetSwapchainImagesKHR(VkDevice d,VkSwapchainKHR s,uint32_t* n,VkImage* i){
    ps4java_gpu_trace("dispatch-before-GetSwapchainImagesKHR",0,0);
    VkResult result=__real_wsi_GetSwapchainImagesKHR(d,s,n,i);
    ps4java_gpu_trace("dispatch-after-GetSwapchainImagesKHR",0,result);return result;
}
