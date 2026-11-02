/* Offsets derived by the pinned public Mesa target's own compiler options. */
#include <stddef.h>
#include <stdint.h>
#include "vk_device.h"
#include "vk_physical_device.h"
#include "wsi_common_private.h"
const uint32_t ps4java_wsi_layout[]={
    offsetof(struct vk_device,physical),
    offsetof(struct vk_device,alloc),
    offsetof(struct vk_physical_device,wsi_device),
    offsetof(struct wsi_device,force_headless_swapchain),
    offsetof(struct wsi_device,wsi),
    VK_ICD_WSI_PLATFORM_HEADLESS,
    offsetof(struct wsi_interface,create_swapchain),
    offsetof(struct wsi_device,CreateImage),
    offsetof(struct wsi_device,GetImageMemoryRequirements),
    offsetof(struct wsi_device,GetImageSubresourceLayout),
    offsetof(struct wsi_device,AllocateMemory),
    offsetof(struct wsi_device,BindImageMemory),
    offsetof(struct wsi_device,MapMemory),
    offsetof(struct wsi_device,UnmapMemory),
    sizeof(struct wsi_device),
    sizeof(struct wsi_interface),
    offsetof(VkAllocationCallbacks,pfnAllocation),
    sizeof(struct vk_device),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,CreateImage),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,GetImageMemoryRequirements),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,GetImageSubresourceLayout),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,AllocateMemory),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,BindImageMemory),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,MapMemory),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,UnmapMemory),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,GetImageMemoryRequirements2),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,GetImageSubresourceLayout2),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,BindImageMemory2),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,MapMemory2),
    offsetof(struct vk_device,dispatch_table)+offsetof(struct vk_device_dispatch_table,UnmapMemory2)
};
